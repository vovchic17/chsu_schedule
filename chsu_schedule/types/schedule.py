import datetime as dt
import re

from pydantic import BaseModel, TypeAdapter, field_validator, model_validator

from chsu_schedule._dates import parse_date

_TIME_SEPARATOR = re.compile(r"\s*[-\u2013\u2014\u2212]\s*")
_CLOCK_TIME = re.compile(r"(\d{1,2})[:.](\d{2})(?::(\d{2}))?")

WEEKDAY_NAMES: dict[int, str] = {
    1: "Понедельник",
    2: "Вторник",
    3: "Среда",
    4: "Четверг",
    5: "Пятница",
    6: "Суббота",
    7: "Воскресенье",
}


class Lesson[T: str | None](BaseModel):
    """A single lesson within a day."""

    time: str
    lesson_type: str
    subject: str
    building: T
    auditorium: T
    groups: list[str]
    tutors: list[str]

    @model_validator(mode="before")
    @classmethod
    def _from_list(cls, data: object) -> object:
        if not isinstance(data, (list, tuple)):
            return data
        if len(data) != 7:  # noqa: PLR2004
            msg = f"Expected a 7-item lesson list, got: {data!r}"
            raise ValueError(msg)
        return {
            "time": data[0],
            "lesson_type": data[1],
            "subject": data[2],
            "building": data[3],
            "auditorium": data[4],
            "groups": data[5],
            "tutors": data[6],
        }

    @field_validator("building", "auditorium", mode="before")
    @classmethod
    def _empty_location(cls, value: object) -> object:
        return value or None

    @property
    def start_time(self) -> dt.time:
        """Return the lesson's start time as a local time."""
        return self._time_range()[0]

    @property
    def end_time(self) -> dt.time:
        """Return the lesson's end time as a local time."""
        return self._time_range()[1]

    def _time_range(self) -> tuple[dt.time, dt.time]:
        try:
            start, end = _TIME_SEPARATOR.split(self.time.strip(), maxsplit=1)
            return _parse_clock_time(start), _parse_clock_time(end)
        except ValueError as exc:
            msg = f"Invalid lesson time range: {self.time!r}"
            raise ValueError(msg) from exc


def _parse_clock_time(value: str) -> dt.time:
    match = _CLOCK_TIME.fullmatch(value)
    if match is None:
        msg = f"Invalid clock time: {value!r}"
        raise ValueError(msg)
    hour, minute, second = match.groups()
    return dt.time(int(hour), int(minute), int(second or "0"))


class Day[T: str | None](BaseModel):
    """A single day within a study week."""

    date: str
    weekday: int
    lessons: list[Lesson[T]]

    @model_validator(mode="before")
    @classmethod
    def _from_list(cls, data: object) -> object:
        if not isinstance(data, (list, tuple)):
            return data
        if len(data) != 3:  # noqa: PLR2004
            msg = f"Expected a [date, weekday, lessons] triplet, got: {data!r}"
            raise ValueError(msg)
        return {"date": data[0], "weekday": data[1], "lessons": data[2]}

    @property
    def calendar_date(self) -> dt.date:
        """Return the date as a date object."""
        return parse_date(self.date)

    @property
    def weekday_name(self) -> str:
        """Return the Russian name of the weekday."""
        return (
            WEEKDAY_NAMES.get(self.weekday)
            or WEEKDAY_NAMES[self.calendar_date.isoweekday()]
        )


class Week[T: str | None](BaseModel):
    """A study week — the top level of a schedule response."""

    number: int
    days: list[Day[T]]

    @model_validator(mode="before")
    @classmethod
    def _from_list(cls, data: object) -> object:
        if not isinstance(data, (list, tuple)):
            return data
        if len(data) != 2:  # noqa: PLR2004
            msg = f"Expected a [number, days] pair, got: {data!r}"
            raise ValueError(msg)
        return {"number": data[0], "days": data[1]}


type Schedule = list[Week[str | None]]

WeekList: TypeAdapter[Schedule] = TypeAdapter(list[Week[str | None]])
