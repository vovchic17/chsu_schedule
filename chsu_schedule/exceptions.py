from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from chsu_schedule.types import Auditorium, Group, Teacher


class ChsuScheduleError(Exception):
    """Base class for exceptions in this module."""


class ChsuRequestError(ChsuScheduleError):
    """Raised when a request fails at the transport level."""


class ChsuHTTPError(ChsuRequestError):
    """Raised when CHSU returns an unsuccessful HTTP status."""

    def __init__(
        self,
        status: int,
        url: str,
        *,
        retry_after: float | None = None,
    ) -> None:
        self.status = status
        self.url = url
        self.retry_after = retry_after
        super().__init__(f"CHSU returned HTTP {status} for {url}")


class ChsuAPIError(ChsuScheduleError):
    """Raised when a JSON response contains an API error."""

    def __init__(self, error: object) -> None:
        self.error = error
        super().__init__(f"CHSU returned an API error: {error!r}")


class ChsuResponseError(ChsuScheduleError):
    """Raised when the response is invalid JSON or has an unexpected shape."""


class ChsuAntiBotError(ChsuScheduleError):
    """Raised when CHSU's anti-bot check blocks a request."""


class EntityNotFoundError(ChsuScheduleError):
    """Raised when an exact lookup cannot resolve an entity."""


class AmbiguousEntityError(EntityNotFoundError):
    """Raised when an exact lookup finds multiple candidates."""

    def __init__(
        self,
        kind: str,
        value: str,
        matches: Sequence[Group | Teacher | Auditorium],
    ) -> None:
        self.matches = tuple(matches)
        super().__init__(
            f"{kind} {value!r} is ambiguous: found {len(matches)} matches",
        )
