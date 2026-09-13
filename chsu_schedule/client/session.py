import asyncio
import time
from types import TracebackType
from typing import Any, Self

from aiohttp import ClientSession, ClientTimeout

from chsu_schedule.__meta__ import __version__
from chsu_schedule.exceptions import ChsuAntiBotError

USER_AGENT = f"chsu_schedule/{__version__}"


class Session:
    """HTTP session."""

    def __init__(
        self,
        user_agent: str = USER_AGENT,
        retry_delay: float = 0.8,
        retry_count: int = 5,
        timeout: float = 30.0,
    ) -> None:
        self._user_agent = user_agent
        self._retry_delay = retry_delay
        self._retry_count = retry_count
        self._timeout = timeout
        self._session: ClientSession | None = None

    @staticmethod
    def _get_jhash(b: int) -> int:
        x = 123456789
        k = 0
        for i in range(1677696):
            x = ((x + b) ^ (x + (x % 3) + (x % 17) + b) ^ i) % 16776960
            k += x % 117 == 0
        return k % 1111

    async def __aenter__(self) -> Self:
        """Enter the context manager."""
        await self.start()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Exit the context manager."""
        await self.close()

    async def start(self) -> None:
        """Start the session."""
        self._session = ClientSession(
            headers={"User-Agent": self._user_agent},
            timeout=ClientTimeout(total=self._timeout),
        )

    @property
    def session(self) -> ClientSession:
        """Get the session."""
        if self._session is None:
            msg = "Session is not started"
            raise RuntimeError(msg)
        return self._session

    def _get_cookie(self, name: str) -> str | None:
        for cookie in self.session.cookie_jar:
            if cookie.key == name:
                return cookie.value
        return None

    async def request(self, url: str) -> dict[str, Any]:
        """Make http request."""
        for _ in range(self._retry_count):
            async with self.session.get(f"{url}?{time.time()}") as resp:
                content_type = resp.headers.get("content-type", "")
                if "application/json" in content_type:
                    resp_json = await resp.json(content_type=None)
                    if isinstance(resp_json, dict) and "error" in resp_json:
                        await asyncio.sleep(self._retry_delay)
                        continue
                    return resp_json
            js_p = self._get_cookie("__js_p_")
            if js_p is None:
                msg = "__js_p_ cookie not found"
                raise ChsuAntiBotError(msg)
            parts = js_p.split(",")
            code = int(parts[0])
            jhash = str(self._get_jhash(code))
            self.session.cookie_jar.update_cookies(
                {"__jhash_": jhash, "__jua_": self._user_agent},
            )
            await asyncio.sleep(self._retry_delay)
        msg = "Failed to bypass anti-bot protection"
        raise ChsuAntiBotError(msg)

    async def close(self) -> None:
        """Close the session."""
        if self._session is not None and not self._session.closed:
            await self._session.close()
