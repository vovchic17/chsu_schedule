from __future__ import annotations

from functools import wraps
from typing import TYPE_CHECKING, Literal, Protocol, Self, cast, overload

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine
    from typing import Concatenate

    from .client import AsyncClient, CHSUSchedule, SyncClient

type ClientMode = Literal["auto", "async", "sync"]
type AsyncResult[T] = Coroutine[object, object, T]


class _ClientMethod[**P, R](Protocol):
    """Describe how a wrapped method binds in each execution mode."""

    @overload
    def __get__(
        self,
        instance: AsyncClient,
        owner: type[object] | None = None,
        /,
    ) -> Callable[P, AsyncResult[R]]: ...

    @overload
    def __get__(
        self,
        instance: SyncClient,
        owner: type[object] | None = None,
        /,
    ) -> Callable[P, R]: ...

    @overload
    def __get__(
        self,
        instance: CHSUSchedule[ClientMode],
        owner: type[object] | None = None,
        /,
    ) -> Callable[P, R | AsyncResult[R]]: ...

    @overload
    def __get__(
        self,
        instance: None,
        owner: type[object] | None = None,
        /,
    ) -> Self: ...

    def __call__(
        self,
        instance: CHSUSchedule[ClientMode],
        /,
        *args: P.args,
        **kwargs: P.kwargs,
    ) -> R | AsyncResult[R]:
        """Call the method with an explicit client instance."""
        ...


def client_method[**P, R](
    method: Callable[Concatenate[AsyncClient, P], AsyncResult[R]],
) -> _ClientMethod[P, R]:
    """Let the client dispatch an async method in either mode."""

    @wraps(method)
    def call(
        instance: CHSUSchedule[ClientMode],
        /,
        *args: P.args,
        **kwargs: P.kwargs,
    ) -> AsyncResult[R] | R:
        """Dispatch the bound call while preserving its original arguments."""
        client = cast("AsyncClient", instance)
        return instance._dispatch(  # noqa: SLF001
            lambda: method(client, *args, **kwargs),
        )

    return cast("_ClientMethod[P, R]", call)
