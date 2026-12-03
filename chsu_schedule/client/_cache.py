from __future__ import annotations

import asyncio
import math
from time import monotonic
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from pydantic import BaseModel


class DirectoryCache[T: BaseModel]:
    """Store a directory and coalesce concurrent refreshes."""

    def __init__(self, ttl: float) -> None:
        if ttl < 0 or not math.isfinite(ttl):
            msg = "directory_ttl must be finite and non-negative"
            raise ValueError(msg)
        self._ttl = ttl
        self._items: list[T] | None = None
        self._expires_at = 0.0
        self._lock = asyncio.Lock()

    async def get(
        self,
        load: Callable[[], Awaitable[list[T]]],
        *,
        refresh: bool,
    ) -> list[T]:
        """Load stale data once and return a copy callers can change."""
        if self._ttl == 0:
            return await load()

        before_refresh = self._items
        async with self._lock:
            if (
                self._items is None
                or monotonic() >= self._expires_at
                or (refresh and self._items is before_refresh)
            ):
                self._items = await load()
                self._expires_at = monotonic() + self._ttl
            items = self._items
        return [item.model_copy(deep=True) for item in items]
