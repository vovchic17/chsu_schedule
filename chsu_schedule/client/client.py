import asyncio
import base64
import json
from collections.abc import Callable, Iterable
from datetime import date
from types import TracebackType
from typing import Literal, cast

from pydantic import TypeAdapter, ValidationError

from chsu_schedule._dates import (
    DateInput,
    format_date,
    moscow_today,
    validate_range,
    week_dates,
)
from chsu_schedule.exceptions import (
    AmbiguousEntityError,
    ChsuResponseError,
    EntityNotFoundError,
)
from chsu_schedule.types import (
    Auditorium,
    Building,
    BuildingList,
    Group,
    GroupList,
    Schedule,
    Teacher,
    TeacherList,
    WeekList,
)

from ._cache import DirectoryCache
from ._sync import AsyncResult, ClientMode, client_method
from .session import Session

_BASE_URL = "https://www.chsu.ru/raspisanie/cache"

type _ScheduleKind = Literal["student", "tutor", "auditorium"]
type AsyncClient = CHSUSchedule[Literal["async"]]
type SyncClient = CHSUSchedule[Literal["sync"]]


def _normalize(value: str) -> str:
    """Normalize case and whitespace for directory matching."""
    return " ".join(value.casefold().split())


def _running_loop() -> asyncio.AbstractEventLoop | None:
    """Return the active asyncio loop for this thread, if present."""
    try:
        return asyncio.get_running_loop()
    except RuntimeError:
        return None


def _search[T](
    items: Iterable[T],
    field: Callable[[T], str],
    query: str,
) -> list[T]:
    """Select items whose normalized labels contain the query."""
    normalized = _normalize(query)
    return [item for item in items if normalized in _normalize(field(item))]


def _find_one[T: Group | Teacher | Auditorium](
    items: Iterable[T],
    field: Callable[[T], str],
    value: str,
    kind: str,
) -> T:
    """Resolve one exact match or report missing or ambiguous candidates."""
    normalized = _normalize(value)
    matches = [item for item in items if _normalize(field(item)) == normalized]
    if not matches:
        msg = f"{kind} {value!r} not found"
        raise EntityNotFoundError(msg)
    if len(matches) > 1:
        raise AmbiguousEntityError(kind, value, matches)
    return matches[0]


class CHSUSchedule[Mode: ClientMode = Literal["auto"]]:
    """
    Read the public CHSU timetable and directory data.

    In automatic mode, calls run synchronously in regular Python code and
    return coroutines inside a running asyncio loop. A ``with`` or
    ``async with`` block shares one HTTP session across its requests.
    """

    def __init__(  # noqa: PLR0913
        self,
        *,
        mode: Mode | None = None,
        directory_ttl: float = 300.0,
        timeout: float = 30.0,
        retry_count: int = 5,
        retry_delay: float = 0.8,
        base_url: str = _BASE_URL,
    ) -> None:
        """
        Configure the client and its request limits.

        Args:
            mode: ``auto`` (the default), ``sync`` for blocking calls, or
                ``async`` to return coroutines even before a loop starts.
            directory_ttl: Lifetime of cached directory data, in seconds.
                Use zero to fetch directories on every call.
            timeout: Total HTTP timeout per attempt, in seconds.
            retry_count: Positive limit on attempts, including the first one.
            retry_delay: Base delay between attempts, in seconds.
            base_url: Root URL of the timetable API.

        """
        if mode is not None and mode not in {"auto", "async", "sync"}:
            msg = "mode must be 'auto', 'async', or 'sync'"
            raise ValueError(msg)
        self._mode = "auto" if mode is None else mode
        self._sync_runner: asyncio.Runner | None = None
        self._sync_contexts = 0
        self._base_url = base_url.rstrip("/")
        self._session = Session(
            timeout=timeout,
            retry_count=retry_count,
            retry_delay=retry_delay,
        )
        self._groups = DirectoryCache[Group](directory_ttl)
        self._teachers = DirectoryCache[Teacher](directory_ttl)
        self._buildings = DirectoryCache[Building](directory_ttl)

    def __enter__(self) -> SyncClient:
        """Keep one HTTP session for requests within the sync context."""
        if self._mode == "async":
            msg = "Use async with in async mode"
            raise RuntimeError(msg)
        client = self._run_sync(self.__aenter__)
        self._sync_contexts += 1
        return cast("SyncClient", client)

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Release the sync context's HTTP session."""
        self._sync_contexts -= 1
        self._run_sync(lambda: self.__aexit__(exc_type, exc, tb))

    async def __aenter__(self) -> AsyncClient:
        """Keep one HTTP session for requests within the context."""
        self._check_async_loop(asyncio.get_running_loop())
        await self._session.__aenter__()
        return cast("AsyncClient", self)

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Release the HTTP session at the end of the context."""
        self._check_async_loop(asyncio.get_running_loop())
        await self._session.__aexit__(exc_type, exc, tb)

    def _check_async_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Check whether the current loop can use this client instance."""
        if self._sync_runner is not None:
            if loop is not self._sync_runner.get_loop():
                msg = "Close the sync session before switching event loops"
                raise RuntimeError(msg)
        elif self._mode == "sync":
            msg = "Use auto or async mode inside a running asyncio loop"
            raise RuntimeError(msg)

    def _dispatch[T](
        self,
        call: Callable[[], AsyncResult[T]],
    ) -> AsyncResult[T] | T:
        """Return a coroutine or run it to completion according to the mode."""
        loop = _running_loop()
        if loop is not None:
            self._check_async_loop(loop)
            return call()
        if self._mode == "async":
            return call()
        return self._run_sync(call)

    def _run_sync[T](self, call: Callable[[], AsyncResult[T]]) -> T:
        """Keep the runner while a sync context or a session is active."""
        if _running_loop() is not None:
            msg = "Use async with inside a running asyncio loop"
            raise RuntimeError(msg)
        if self._sync_runner is None:
            if self._session.is_open:
                msg = "Close the async session before using sync mode"
                raise RuntimeError(msg)
            self._sync_runner = asyncio.Runner(
                loop_factory=asyncio.new_event_loop,
            )

        runner = self._sync_runner
        try:
            return runner.run(call())
        finally:
            if self._sync_contexts == 0 and not self._session.is_open:
                self._sync_runner = None
                runner.close()

    @client_method
    async def start(self: AsyncClient) -> None:
        """Open a connection pool that remains available until ``close``."""
        await self._session.start()

    @client_method
    async def close(self: AsyncClient) -> None:
        """
        Close the current HTTP session and release its connections.

        Cached directory data remains available for later requests.
        """
        await self._session.close()

    async def _fetch[T](
        self,
        endpoint: str,
        adapter: TypeAdapter[T],
        *,
        retry_not_found: bool = False,
    ) -> T:
        """Fetch JSON and validate it with the requested response adapter."""
        url = f"{self._base_url}/{endpoint}"
        async with self._session as session:
            response = await session.request(
                url,
                retry_not_found=retry_not_found,
            )
        try:
            return adapter.validate_python(response)
        except ValidationError as exc:
            msg = f"Unexpected JSON structure from {url}"
            raise ChsuResponseError(msg) from exc

    @client_method
    async def get_groups(
        self: AsyncClient,
        *,
        refresh: bool = False,
    ) -> list[Group]:
        """
        Return the student group directory.

        Args:
            refresh: Reload the directory even if the cached data is fresh.

        """
        return await self._groups.get(
            lambda: self._fetch("student.json", GroupList),
            refresh=refresh,
        )

    @client_method
    async def get_teachers(
        self: AsyncClient,
        *,
        refresh: bool = False,
    ) -> list[Teacher]:
        """
        Return the teacher directory.

        Args:
            refresh: Reload the directory even if the cached data is fresh.

        """
        return await self._teachers.get(
            lambda: self._fetch("tutor.json", TeacherList),
            refresh=refresh,
        )

    @client_method
    async def get_buildings(
        self: AsyncClient,
        *,
        refresh: bool = False,
    ) -> list[Building]:
        """
        Return the building directory with rooms nested in each building.

        Args:
            refresh: Reload the directory even if the cached data is fresh.

        """
        return await self._buildings.get(
            lambda: self._fetch("auditorium.json", BuildingList),
            refresh=refresh,
        )

    @client_method
    async def get_auditoriums(
        self: AsyncClient,
        *,
        building: int | str | None = None,
        refresh: bool = False,
    ) -> list[Auditorium]:
        """
        Return a flat list of auditoriums from the building directory.

        Args:
            building: Optional building ID or full building name.
            refresh: Reload the directory even if the cached data is fresh.

        """
        buildings = await self.get_buildings(refresh=refresh)
        if isinstance(building, int):
            buildings = [item for item in buildings if item.id == building]
        elif building is not None:
            name = _normalize(building)
            buildings = [
                item for item in buildings if _normalize(item.name) == name
            ]
        return [room for item in buildings for room in item.auditoriums]

    @client_method
    async def search_groups(self: AsyncClient, query: str) -> list[Group]:
        """
        Find group titles containing the query, ignoring case and spacing.

        Args:
            query: Part of a group title. An empty query returns all groups.

        """
        return _search(await self.get_groups(), lambda item: item.title, query)

    @client_method
    async def search_teachers(self: AsyncClient, query: str) -> list[Teacher]:
        """
        Find teacher names containing the query, ignoring case and spacing.

        Args:
            query: Part of a teacher's name. An empty query returns everyone.

        """
        teachers = await self.get_teachers()
        return _search(teachers, lambda item: item.name, query)

    @client_method
    async def search_auditoriums(
        self: AsyncClient,
        query: str,
        *,
        building: int | str | None = None,
    ) -> list[Auditorium]:
        """
        Find room titles containing the query, ignoring case and spacing.

        Args:
            query: Part of a room title. An empty query returns every match.
            building: Optional building ID or full building name.

        """
        rooms = await self.get_auditoriums(building=building)
        return _search(rooms, lambda item: item.title, query)

    @staticmethod
    def _build_schedule_path(
        kind: _ScheduleKind,
        entity_id: int,
        date_from: str,
        date_to: str,
    ) -> str:
        """Build the base64-encoded path segment."""
        payload = json.dumps(
            [kind, entity_id, date_from, date_to],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        encoded = base64.urlsafe_b64encode(payload.encode()).decode()
        return encoded.rstrip("=")

    async def _get_schedule(
        self,
        kind: _ScheduleKind,
        entity_id: int,
        dates: tuple[date, date],
    ) -> Schedule:
        """Query the schedule endpoint for one entity and date range."""
        first, last = dates
        path = self._build_schedule_path(
            kind,
            entity_id,
            format_date(first),
            format_date(last),
        )
        # A schedule URL can return 404 on first access and work on retry.
        return await self._fetch(
            f"{path}.json",
            WeekList,
            retry_not_found=True,
        )

    @client_method
    async def get_group_schedule(
        self: AsyncClient,
        group_id: int,
        date_from: DateInput,
        date_to: DateInput,
    ) -> Schedule:
        """
        Fetch a student group's schedule for an inclusive date range.

        Args:
            group_id: ID from the group directory.
            date_from: First date as a date object or a date string.
            date_to: Last date as a date object or a date string.

        Returns:
            Study weeks in the requested date range.

        Raises:
            ValueError: A date is invalid or the date range is reversed.

        """
        return await self._get_schedule(
            "student",
            group_id,
            validate_range(date_from, date_to),
        )

    @client_method
    async def get_teacher_schedule(
        self: AsyncClient,
        teacher_id: int,
        date_from: DateInput,
        date_to: DateInput,
    ) -> Schedule:
        """
        Fetch a teacher's schedule for an inclusive date range.

        Args:
            teacher_id: ID from the teacher directory.
            date_from: First date as a date object or a date string.
            date_to: Last date as a date object or a date string.

        Returns:
            Study weeks in the requested date range.

        Raises:
            ValueError: A date is invalid or the date range is reversed.

        """
        return await self._get_schedule(
            "tutor",
            teacher_id,
            validate_range(date_from, date_to),
        )

    @client_method
    async def get_auditorium_schedule(
        self: AsyncClient,
        auditorium_id: int,
        date_from: DateInput,
        date_to: DateInput,
    ) -> Schedule:
        """
        Fetch an auditorium's schedule for an inclusive date range.

        Args:
            auditorium_id: ID from the auditorium directory.
            date_from: First date as a date object or a date string.
            date_to: Last date as a date object or a date string.

        Returns:
            Study weeks in the requested date range.

        Raises:
            ValueError: A date is invalid or the date range is reversed.

        """
        return await self._get_schedule(
            "auditorium",
            auditorium_id,
            validate_range(date_from, date_to),
        )

    @client_method
    async def get_group_schedule_for_day(
        self: AsyncClient,
        group_id: int,
        day: DateInput | None = None,
    ) -> Schedule:
        """
        Fetch a group's schedule for a single day.

        Args:
            group_id: ID from the group directory.
            day: Date to query. Defaults to today in Europe/Moscow.

        """
        day = moscow_today() if day is None else day
        return await self.get_group_schedule(group_id, day, day)

    @client_method
    async def get_teacher_schedule_for_day(
        self: AsyncClient,
        teacher_id: int,
        day: DateInput | None = None,
    ) -> Schedule:
        """
        Fetch a teacher's schedule for a single day.

        Args:
            teacher_id: ID from the teacher directory.
            day: Date to query. Defaults to today in Europe/Moscow.

        """
        day = moscow_today() if day is None else day
        return await self.get_teacher_schedule(teacher_id, day, day)

    @client_method
    async def get_auditorium_schedule_for_day(
        self: AsyncClient,
        auditorium_id: int,
        day: DateInput | None = None,
    ) -> Schedule:
        """
        Fetch an auditorium's schedule for a single day.

        Args:
            auditorium_id: ID from the auditorium directory.
            day: Date to query. Defaults to today in Europe/Moscow.

        """
        day = moscow_today() if day is None else day
        return await self.get_auditorium_schedule(auditorium_id, day, day)

    @client_method
    async def get_group_schedule_for_week(
        self: AsyncClient,
        group_id: int,
        day: DateInput | None = None,
    ) -> Schedule:
        """
        Fetch a group's schedule from Monday through Sunday.

        Args:
            group_id: ID from the group directory.
            day: Date within the week. Defaults to today in Europe/Moscow.

        """
        return await self.get_group_schedule(group_id, *week_dates(day))

    @client_method
    async def get_teacher_schedule_for_week(
        self: AsyncClient,
        teacher_id: int,
        day: DateInput | None = None,
    ) -> Schedule:
        """
        Fetch a teacher's schedule from Monday through Sunday.

        Args:
            teacher_id: ID from the teacher directory.
            day: Date within the week. Defaults to today in Europe/Moscow.

        """
        return await self.get_teacher_schedule(teacher_id, *week_dates(day))

    @client_method
    async def get_auditorium_schedule_for_week(
        self: AsyncClient,
        auditorium_id: int,
        day: DateInput | None = None,
    ) -> Schedule:
        """
        Fetch an auditorium's schedule from Monday through Sunday.

        Args:
            auditorium_id: ID from the auditorium directory.
            day: Date within the week. Defaults to today in Europe/Moscow.

        """
        return await self.get_auditorium_schedule(
            auditorium_id,
            *week_dates(day),
        )

    @client_method
    async def get_group_schedule_by_title(
        self: AsyncClient,
        group_title: str,
        date_from: DateInput,
        date_to: DateInput,
    ) -> Schedule:
        """
        Resolve a group by title and fetch its schedule.

        Args:
            group_title: Full title, compared without case or extra spaces.
            date_from: First date of the inclusive range.
            date_to: Last date of the inclusive range.

        Raises:
            EntityNotFoundError: No group matches the title.
            AmbiguousEntityError: Several groups match the title.
            ValueError: A date is invalid or the date range is reversed.

        """
        dates = validate_range(date_from, date_to)
        async with self:
            groups = await self.get_groups()
            group = _find_one(
                groups,
                lambda item: item.title,
                group_title,
                "Group",
            )
            return await self.get_group_schedule(group.id, *dates)

    @client_method
    async def get_teacher_schedule_by_name(
        self: AsyncClient,
        teacher_name: str,
        date_from: DateInput,
        date_to: DateInput,
    ) -> Schedule:
        """
        Resolve a teacher by full name and fetch their schedule.

        Args:
            teacher_name: Full name, compared without case or extra spaces.
            date_from: First date of the inclusive range.
            date_to: Last date of the inclusive range.

        Raises:
            EntityNotFoundError: No teacher matches the name.
            AmbiguousEntityError: Several teachers match the name.
            ValueError: A date is invalid or the date range is reversed.

        """
        dates = validate_range(date_from, date_to)
        async with self:
            teachers = await self.get_teachers()
            teacher = _find_one(
                teachers,
                lambda item: item.name,
                teacher_name,
                "Teacher",
            )
            return await self.get_teacher_schedule(teacher.id, *dates)

    @client_method
    async def get_auditorium_schedule_by_title(
        self: AsyncClient,
        auditorium_title: str,
        date_from: DateInput,
        date_to: DateInput,
        *,
        building: int | str | None = None,
    ) -> Schedule:
        """
        Resolve an auditorium by title and fetch its schedule.

        Args:
            auditorium_title: Room title, compared without case or spacing.
            date_from: First date of the inclusive range.
            date_to: Last date of the inclusive range.
            building: Optional building ID or full name to narrow the lookup.

        Raises:
            EntityNotFoundError: No auditorium matches the lookup.
            AmbiguousEntityError: Several auditoriums match the lookup.
            ValueError: A date is invalid or the date range is reversed.

        """
        dates = validate_range(date_from, date_to)
        async with self:
            rooms = await self.get_auditoriums(building=building)
            room = _find_one(
                rooms,
                lambda item: item.title,
                auditorium_title,
                "Auditorium",
            )
            return await self.get_auditorium_schedule(room.id, *dates)
