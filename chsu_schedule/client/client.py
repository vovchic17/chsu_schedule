import base64
import json
from collections.abc import Callable, Iterable
from datetime import date
from types import TracebackType
from typing import Literal, Self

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
from .session import Session

_BASE_URL = "https://www.chsu.ru/raspisanie/cache"

type _ScheduleKind = Literal["student", "tutor", "auditorium"]


def _normalize(value: str) -> str:
    return " ".join(value.casefold().split())


def _search[T](
    items: Iterable[T],
    field: Callable[[T], str],
    query: str,
) -> list[T]:
    normalized = _normalize(query)
    return [item for item in items if normalized in _normalize(field(item))]


def _find_one[T: Group | Teacher | Auditorium](
    items: Iterable[T],
    field: Callable[[T], str],
    value: str,
    kind: str,
) -> T:
    normalized = _normalize(value)
    matches = [item for item in items if _normalize(field(item)) == normalized]
    if not matches:
        msg = f"{kind} {value!r} not found"
        raise EntityNotFoundError(msg)
    if len(matches) > 1:
        raise AmbiguousEntityError(kind, value, matches)
    return matches[0]


class CHSUSchedule:
    """CHSU schedule client."""

    def __init__(
        self,
        *,
        directory_ttl: float = 300.0,
        timeout: float = 30.0,
        retry_count: int = 5,
        retry_delay: float = 0.8,
        base_url: str = _BASE_URL,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._session = Session(
            timeout=timeout,
            retry_count=retry_count,
            retry_delay=retry_delay,
        )
        self._groups = DirectoryCache[Group](directory_ttl)
        self._teachers = DirectoryCache[Teacher](directory_ttl)
        self._buildings = DirectoryCache[Building](directory_ttl)

    async def __aenter__(self) -> Self:
        """Keep one HTTP session for requests within the context."""
        await self._session.__aenter__()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Release the HTTP session at the end of the context."""
        await self._session.__aexit__(exc_type, exc, tb)

    async def start(self) -> None:
        """Keep one HTTP session until close() is called."""
        await self._session.start()

    async def close(self) -> None:
        """Close open HTTP connections. Call after pending requests finish."""
        await self._session.close()

    async def _fetch[T](
        self,
        endpoint: str,
        adapter: TypeAdapter[T],
        *,
        retry_not_found: bool = False,
    ) -> T:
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

    async def get_groups(self, *, refresh: bool = False) -> list[Group]:
        """Get groups."""
        return await self._groups.get(
            lambda: self._fetch("student.json", GroupList),
            refresh=refresh,
        )

    async def get_teachers(self, *, refresh: bool = False) -> list[Teacher]:
        """Get teachers."""
        return await self._teachers.get(
            lambda: self._fetch("tutor.json", TeacherList),
            refresh=refresh,
        )

    async def get_buildings(self, *, refresh: bool = False) -> list[Building]:
        """Get buildings."""
        return await self._buildings.get(
            lambda: self._fetch("auditorium.json", BuildingList),
            refresh=refresh,
        )

    async def get_auditoriums(
        self,
        *,
        building: int | str | None = None,
        refresh: bool = False,
    ) -> list[Auditorium]:
        """Get auditoriums, optionally filtered by building ID or name."""
        buildings = await self.get_buildings(refresh=refresh)
        if isinstance(building, int):
            buildings = [item for item in buildings if item.id == building]
        elif building is not None:
            name = _normalize(building)
            buildings = [
                item for item in buildings if _normalize(item.name) == name
            ]
        return [room for item in buildings for room in item.auditoriums]

    async def search_groups(self, query: str) -> list[Group]:
        """Find groups whose title contains the query."""
        return _search(await self.get_groups(), lambda item: item.title, query)

    async def search_teachers(self, query: str) -> list[Teacher]:
        """Find teachers whose name contains the query."""
        teachers = await self.get_teachers()
        return _search(teachers, lambda item: item.name, query)

    async def search_auditoriums(
        self,
        query: str,
        *,
        building: int | str | None = None,
    ) -> list[Auditorium]:
        """Find auditoriums by title, optionally within a building."""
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

    async def get_group_schedule(
        self,
        group_id: int,
        date_from: DateInput,
        date_to: DateInput,
    ) -> Schedule:
        """Get the schedule for a student group."""
        return await self._get_schedule(
            "student",
            group_id,
            validate_range(date_from, date_to),
        )

    async def get_teacher_schedule(
        self,
        teacher_id: int,
        date_from: DateInput,
        date_to: DateInput,
    ) -> Schedule:
        """Get the schedule for a teacher."""
        return await self._get_schedule(
            "tutor",
            teacher_id,
            validate_range(date_from, date_to),
        )

    async def get_auditorium_schedule(
        self,
        auditorium_id: int,
        date_from: DateInput,
        date_to: DateInput,
    ) -> Schedule:
        """Get the schedule for an auditorium."""
        return await self._get_schedule(
            "auditorium",
            auditorium_id,
            validate_range(date_from, date_to),
        )

    async def get_group_schedule_for_day(
        self,
        group_id: int,
        day: DateInput | None = None,
    ) -> Schedule:
        """Get a group's schedule for one day, defaulting to Moscow today."""
        day = moscow_today() if day is None else day
        return await self.get_group_schedule(group_id, day, day)

    async def get_teacher_schedule_for_day(
        self,
        teacher_id: int,
        day: DateInput | None = None,
    ) -> Schedule:
        """Get a teacher's schedule for one day."""
        day = moscow_today() if day is None else day
        return await self.get_teacher_schedule(teacher_id, day, day)

    async def get_auditorium_schedule_for_day(
        self,
        auditorium_id: int,
        day: DateInput | None = None,
    ) -> Schedule:
        """Get an auditorium's schedule for one day."""
        day = moscow_today() if day is None else day
        return await self.get_auditorium_schedule(auditorium_id, day, day)

    async def get_group_schedule_for_week(
        self,
        group_id: int,
        day: DateInput | None = None,
    ) -> Schedule:
        """Get a group's schedule for the week containing day."""
        return await self.get_group_schedule(group_id, *week_dates(day))

    async def get_teacher_schedule_for_week(
        self,
        teacher_id: int,
        day: DateInput | None = None,
    ) -> Schedule:
        """Get a teacher's schedule for the week containing day."""
        return await self.get_teacher_schedule(teacher_id, *week_dates(day))

    async def get_auditorium_schedule_for_week(
        self,
        auditorium_id: int,
        day: DateInput | None = None,
    ) -> Schedule:
        """Get an auditorium's schedule for the week containing day."""
        return await self.get_auditorium_schedule(
            auditorium_id,
            *week_dates(day),
        )

    async def get_group_schedule_by_title(
        self,
        group_title: str,
        date_from: DateInput,
        date_to: DateInput,
    ) -> Schedule:
        """Get a group's schedule by exact title."""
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

    async def get_teacher_schedule_by_name(
        self,
        teacher_name: str,
        date_from: DateInput,
        date_to: DateInput,
    ) -> Schedule:
        """Get a teacher's schedule by exact full name."""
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

    async def get_auditorium_schedule_by_title(
        self,
        auditorium_title: str,
        date_from: DateInput,
        date_to: DateInput,
        *,
        building: int | str | None = None,
    ) -> Schedule:
        """Get a room's schedule by title and optional building ID or name."""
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
