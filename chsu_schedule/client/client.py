import base64
import json
from datetime import date
from typing import ClassVar, Literal

from chsu_schedule.exceptions import EntityNotFoundError
from chsu_schedule.types import (
    Auditorium,
    Building,
    BuildingList,
    Group,
    GroupList,
    Teacher,
    TeacherList,
    Week,
    WeekList,
)

from .session import Session


class CHSUSchedule:
    """CHSU schedule client."""

    __base_url: ClassVar[str] = "https://www.chsu.ru/raspisanie/cache"

    def __init__(self) -> None:
        self._session = Session()

    async def get_groups(self) -> list[Group]:
        """Get groups."""
        async with self._session as session:
            resp = await session.request(
                f"{self.__base_url}/student.json",
            )
            return GroupList.validate_python(resp)

    async def get_teachers(self) -> list[Teacher]:
        """Get teachers."""
        async with self._session as session:
            resp = await session.request(
                f"{self.__base_url}/tutor.json",
            )
            return TeacherList.validate_python(resp)

    async def get_buildings(self) -> list[Building]:
        """Get buildings."""
        async with self._session as session:
            resp = await session.request(
                f"{self.__base_url}/auditorium.json",
            )
            return BuildingList.validate_python(resp)

    async def get_auditoriums(self) -> list[Auditorium]:
        """Get auditoriums."""
        return [
            auditorium
            for building in await self.get_buildings()
            for auditorium in building.auditoriums
        ]

    @staticmethod
    def _format_date(value: str | date) -> str:
        """Format a date as dd.mm.yyyy."""
        if isinstance(value, date):
            return value.strftime("%d.%m.%Y")
        return value

    @staticmethod
    def _build_schedule_path(
        kind: Literal["student", "tutor", "auditorium"],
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

    @staticmethod
    def _find_one[T](
        items: list[T],
        field: str,
        value: str,
        kind: str,
    ) -> T:
        normalized = value.strip().lower()
        matches = [
            item
            for item in items
            if getattr(item, field).strip().lower() == normalized
        ]
        if not matches:
            msg = f"{kind} {value!r} not found"
            raise EntityNotFoundError(msg)
        if len(matches) > 1:
            msg = (
                f"{kind} {value!r} is ambiguous: found {len(matches)} matches"
            )
            raise EntityNotFoundError(msg)
        return matches[0]

    async def get_group_schedule(
        self,
        group_id: int,
        date_from: str | date,
        date_to: str | date,
    ) -> list[Week[str]]:
        """Get the schedule for a student group."""
        path = self._build_schedule_path(
            "student",
            group_id,
            self._format_date(date_from),
            self._format_date(date_to),
        )
        async with self._session as session:
            resp = await session.request(f"{self.__base_url}/{path}.json")
            return WeekList.validate_python(resp)

    async def get_teacher_schedule(
        self,
        teacher_id: int,
        date_from: str | date,
        date_to: str | date,
    ) -> list[Week[str]]:
        """Get the schedule for a teacher."""
        path = self._build_schedule_path(
            "tutor",
            teacher_id,
            self._format_date(date_from),
            self._format_date(date_to),
        )
        async with self._session as session:
            resp = await session.request(f"{self.__base_url}/{path}.json")
            return WeekList.validate_python(resp)

    async def get_auditorium_schedule(
        self,
        auditorium_id: int,
        date_from: str | date,
        date_to: str | date,
    ) -> list[Week[None]]:
        """Get the schedule for an auditorium."""
        path = self._build_schedule_path(
            "auditorium",
            auditorium_id,
            self._format_date(date_from),
            self._format_date(date_to),
        )
        async with self._session as session:
            resp = await session.request(f"{self.__base_url}/{path}.json")
            return WeekList.validate_python(resp)

    async def get_group_schedule_by_title(
        self,
        group_title: str,
        date_from: str | date,
        date_to: str | date,
    ) -> list[Week[str]]:
        """
        Get the schedule for a student group.

        Looks up the group by exact title match (e.g. "1ИСб-01-1оп-22").
        """  # noqa: RUF002
        groups = await self.get_groups()
        group = self._find_one(groups, "title", group_title, "Group")
        return await self.get_group_schedule(group.id, date_from, date_to)

    async def get_teacher_schedule_by_name(
        self,
        teacher_name: str,
        date_from: str | date,
        date_to: str | date,
    ) -> list[Week[str]]:
        """
        Get the schedule for a teacher.

        Looks up the teacher by exact full name match, case- and
        whitespace-insensitive.
        """
        teachers = await self.get_teachers()
        teacher = self._find_one(teachers, "name", teacher_name, "Teacher")
        return await self.get_teacher_schedule(teacher.id, date_from, date_to)
