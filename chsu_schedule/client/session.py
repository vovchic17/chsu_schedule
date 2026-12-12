from __future__ import annotations

import asyncio
import json
import math
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from http import HTTPStatus
from typing import TYPE_CHECKING, Self

from aiohttp import (
    ClientConnectionError,
    ClientError,
    ClientPayloadError,
    ClientSession,
    ClientSSLError,
    ClientTimeout,
)

from chsu_schedule.__meta__ import __version__
from chsu_schedule.exceptions import (
    ChsuAntiBotError,
    ChsuAPIError,
    ChsuHTTPError,
    ChsuRequestError,
    ChsuResponseError,
)

if TYPE_CHECKING:
    from types import TracebackType

    from aiohttp import ClientResponse

USER_AGENT = f"chsu_schedule/{__version__}"

_RETRYABLE_STATUSES = {
    HTTPStatus.REQUEST_TIMEOUT,
    HTTPStatus.TOO_MANY_REQUESTS,
    HTTPStatus.INTERNAL_SERVER_ERROR,
    HTTPStatus.BAD_GATEWAY,
    HTTPStatus.SERVICE_UNAVAILABLE,
    HTTPStatus.GATEWAY_TIMEOUT,
}


class _RetryChallengeError(ChsuAntiBotError):
    """The current response was a CHSU anti-bot challenge."""


def _retry_after(value: str | None) -> float | None:
    """Convert a Retry-After header to a nonnegative delay in seconds."""
    if not value:
        return None
    value = value.strip()
    if value.isascii() and value.isdigit():
        return float(value)
    try:
        until = parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if until.tzinfo is None:
        until = until.replace(tzinfo=UTC)
    return max(0.0, (until - datetime.now(UTC)).total_seconds())


class Session:
    """
    Manage an aiohttp session for schedule API requests.

    Use an async context to keep a connection pool for a group of requests,
    or call ``start`` and ``close`` to manage it explicitly. Use an open
    session from the event loop that opened it.
    """

    def __init__(
        self,
        user_agent: str = USER_AGENT,
        retry_delay: float = 0.8,
        retry_count: int = 5,
        timeout: float = 30.0,
    ) -> None:
        """
        Set HTTP options and validate the request limits.

        Args:
            user_agent: Identification sent in the User-Agent header.
            retry_delay: Base delay between attempts, in seconds.
            retry_count: Positive limit on attempts, including the first one.
            timeout: Total timeout per attempt, in seconds.

        """
        if not isinstance(retry_count, int) or retry_count < 1:
            msg = "retry_count must be a positive integer"
            raise ValueError(msg)
        if retry_delay < 0 or not math.isfinite(retry_delay):
            msg = "retry_delay must be finite and non-negative"
            raise ValueError(msg)
        if timeout <= 0 or not math.isfinite(timeout):
            msg = "timeout must be finite and positive"
            raise ValueError(msg)
        self._user_agent = user_agent
        self._retry_delay = retry_delay
        self._retry_count = retry_count
        self._timeout = timeout
        self._session: ClientSession | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._contexts = 0
        self._started_manually = False

    @staticmethod
    def _get_jhash(b: int) -> int:
        """Compute the response value for a CHSU challenge."""
        x = 123456789
        k = 0
        for i in range(1677696):
            x = ((x + b) ^ (x + (x % 3) + (x % 17) + b) ^ i) % 16776960
            k += x % 117 == 0
        return k % 1111

    async def __aenter__(self) -> Self:
        """Open or reuse the HTTP session for this async context."""
        self._ensure_started()
        self._contexts += 1
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Close the session after the last context unless opened manually."""
        self._check_loop()
        self._contexts -= 1
        if self._contexts == 0 and not self._started_manually:
            await self.close()

    async def start(self) -> None:
        """Keep the session open until an explicit call to ``close``."""
        self._ensure_started()
        self._started_manually = True

    def _check_loop(self) -> None:
        """Reject use from a loop other than the one that owns the session."""
        if (
            self._loop is not None
            and asyncio.get_running_loop() is not self._loop
        ):
            msg = "Use the HTTP session from the event loop that opened it"
            raise RuntimeError(msg)

    def _ensure_started(self) -> None:
        """Create the underlying connection pool if needed."""
        self._check_loop()
        if not self.is_open:
            self._session = ClientSession(
                headers={"User-Agent": self._user_agent},
                timeout=ClientTimeout(total=self._timeout),
            )
            self._loop = asyncio.get_running_loop()

    @property
    def is_open(self) -> bool:
        """Return whether the client has a live HTTP session."""
        return self._session is not None and not self._session.closed

    @property
    def session(self) -> ClientSession:
        """
        Return the underlying aiohttp session.

        Raises:
            RuntimeError: The session is closed or has never been opened.

        """
        session = self._session
        if session is None or session.closed:
            msg = "Session is not started"
            raise RuntimeError(msg)
        return session

    async def request(
        self,
        url: str,
        *,
        retry_not_found: bool = False,
    ) -> object:
        """
        Fetch JSON within the configured attempt limit.

        Args:
            url: Absolute endpoint URL.
            retry_not_found: Treat a 404 response as temporary. The timetable
                endpoint can return 404 on its first request.

        Returns:
            Decoded JSON payload.

        Raises:
            RuntimeError: The session is closed or belongs to another loop.
            ChsuRequestError: An HTTP or transport error prevents completion.
            ChsuAPIError: The API reports an error, including an exhausted
                retry response.
            ChsuResponseError: A successful response is not valid JSON.
            ChsuAntiBotError: The university's challenge blocks the request.

        """
        self._check_loop()
        session = self.session
        attempt = 1
        while True:
            delay = self._retry_delay
            try:
                return await self._request_once(session, url)
            except (ChsuHTTPError, ChsuAPIError) as exc:
                response_delay = self._response_retry_delay(
                    exc,
                    retry_not_found=retry_not_found,
                )
                if response_delay is None or attempt >= self._retry_count:
                    raise
                delay = response_delay
            except _RetryChallengeError as exc:
                if attempt >= self._retry_count:
                    msg = "CHSU's anti-bot check still blocks the request"
                    raise ChsuAntiBotError(msg) from exc
            except ClientSSLError as exc:
                msg = f"TLS connection to {url} failed"
                raise ChsuRequestError(msg) from exc
            except (
                ClientConnectionError,
                ClientPayloadError,
                TimeoutError,
            ) as exc:
                if attempt >= self._retry_count:
                    msg = f"Request to {url} failed after {attempt} attempt(s)"
                    raise ChsuRequestError(msg) from exc
            except ClientError as exc:
                msg = f"Request to {url} failed"
                raise ChsuRequestError(msg) from exc
            attempt += 1
            await asyncio.sleep(delay)

    def _response_retry_delay(
        self,
        error: ChsuHTTPError | ChsuAPIError,
        *,
        retry_not_found: bool,
    ) -> float | None:
        """Return a retry delay for a transient response, or None to stop."""
        if isinstance(error, ChsuAPIError):
            return self._retry_delay if error.error == "retry" else None

        retryable = error.status in _RETRYABLE_STATUSES or (
            retry_not_found and error.status == HTTPStatus.NOT_FOUND
        )
        retry_after = error.retry_after or 0.0
        if not retryable or retry_after > self._timeout:
            return None
        return max(self._retry_delay, retry_after)

    async def _request_once(self, session: ClientSession, url: str) -> object:
        """Read and classify a single response without retrying it."""
        async with session.get(url, params=str(time.time())) as resp:
            content_type = resp.content_type
            is_json = (
                content_type == "application/json"
                or content_type.endswith("+json")
            )
            if not is_json:
                self._handle_challenge(session, resp)

            if not HTTPStatus.OK <= resp.status < HTTPStatus.MULTIPLE_CHOICES:
                raise ChsuHTTPError(
                    resp.status,
                    url,
                    retry_after=_retry_after(resp.headers.get("Retry-After")),
                )
            if not is_json:
                msg = f"Expected JSON from {url}, received {content_type}"
                raise ChsuResponseError(msg)
            try:
                payload = json.loads(await resp.read())
            except (ValueError, RecursionError) as exc:
                msg = f"Invalid JSON from {url}"
                raise ChsuResponseError(msg) from exc
            if isinstance(payload, dict) and "error" in payload:
                raise ChsuAPIError(payload["error"])
            return payload

    def _handle_challenge(
        self,
        session: ClientSession,
        response: ClientResponse,
    ) -> None:
        """Handle a CHSU challenge response if one is present."""
        challenge = response.cookies.get("__js_p_")
        if challenge is None:
            return
        try:
            code = int(challenge.value.partition(",")[0])
        except ValueError as exc:
            msg = "CHSU returned an invalid anti-bot challenge"
            raise ChsuAntiBotError(msg) from exc
        session.cookie_jar.update_cookies(
            {
                "__jhash_": str(self._get_jhash(code)),
                "__jua_": self._user_agent,
            },
            response_url=response.url,
        )
        msg = "CHSU requested an anti-bot check"
        raise _RetryChallengeError(msg)

    async def close(self) -> None:
        """Close the current session and release its connections."""
        self._check_loop()
        self._started_manually = False
        session, self._session = self._session, None
        if self._contexts == 0:
            self._loop = None
        if session is not None:
            await session.close()
