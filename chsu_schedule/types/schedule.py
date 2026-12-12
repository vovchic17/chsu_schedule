import datetime as dt
import re

from pydantic import BaseModel, TypeAdapter, field_validator, model_validator

from chsu_schedule._dates import parse_date

from ._lesson_auditorium import is_online_label, parse_auditorium
from ._records import unpack_record

_TIME_SEPARATOR = re.compile(r"\s*[-\u2013\u2014\u2212]\s*")
_CLOCK_TIME = re.compile(r"(\d{1,2})[:.](\d{2})(?::(\d{2}))?")
_REEXAMINATION_NAME = "Переэкзаменовка"
_REEXAMINATION_PREFIX = re.compile(
    r"^\s*п/э(?:кз\.|(?:кз)?\b)",
    re.IGNORECASE,
)

LESSON_TYPE_NAMES: dict[str, str] = {
    "л": "Лекция",
    "п": "Практическое занятие",
    "лб": "Лабораторное занятие",
    "икр": "Иная контактная работа",
    "индкр": "Индивидуальная контактная работа",
    "з": "Зачет",
    "зд": "Зачет дифференцированный",
    "э": "Экзамен",
    "кэ": "Комиссионный экзамен",
    "к": "Контроль",
    "кр": "Курсовая работа",
    "кр(ауд)": "Курсовая работа (ауд)",
    "пзп": "Подготовка и защита проекта",
    "п/э": _REEXAMINATION_NAME,
    "п/экз": _REEXAMINATION_NAME,
    "п/экз.": _REEXAMINATION_NAME,
}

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
    """
    A lesson within a scheduled day.

    Attributes:
        time: Time range as returned by the API.
        lesson_type: Original code, including empty and unknown values.
        subject: Subject title, including any retake prefix from the API.
        building: Building label, if provided.
        auditorium: Original room label or online link markup, if provided.
        groups: Group titles associated with the lesson.
        tutors: Teacher names associated with the lesson.

    """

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
        """Convert the API's positional lesson record into named fields."""
        return unpack_record(
            data,
            (
                "time",
                "lesson_type",
                "subject",
                "building",
                "auditorium",
                "groups",
                "tutors",
            ),
        )

    @field_validator("building", "auditorium", mode="before")
    @classmethod
    def _empty_location(cls, value: object) -> object:
        """Normalize an empty building or auditorium string to None."""
        return None if isinstance(value, str) and not value else value

    @property
    def lesson_type_name(self) -> str:
        """
        Return the Russian lesson type name or the original unknown code.

        A retake prefix at the start of the subject takes precedence over the
        raw lesson type when present.
        """
        if _REEXAMINATION_PREFIX.match(self.subject):
            return _REEXAMINATION_NAME
        return LESSON_TYPE_NAMES.get(
            self.lesson_type.strip().casefold(),
            self.lesson_type,
        )

    @property
    def auditorium_name(self) -> str | None:
        """Return the auditorium label as plain text, or None if absent."""
        label, _ = parse_auditorium(self.auditorium)
        return label

    @property
    def is_online(self) -> bool:
        """Return whether the lesson is marked online, even without a link."""
        return is_online_label(self.auditorium_name)

    @property
    def online_url(self) -> str | None:
        """Return the online lesson's absolute HTTP(S) link, if supplied."""
        _, url = parse_auditorium(self.auditorium)
        return url

    @property
    def start_time(self) -> dt.time:
        """
        Return the start time as a naive local time.

        Raises:
            ValueError: The original time field is not a valid range.

        """
        return self._time_range()[0]

    @property
    def end_time(self) -> dt.time:
        """
        Return the end time as a naive local time.

        Raises:
            ValueError: The original time field is not a valid range.

        """
        return self._time_range()[1]

    def _time_range(self) -> tuple[dt.time, dt.time]:
        """Parse both endpoints of the API's time range."""
        try:
            start, end = _TIME_SEPARATOR.split(self.time.strip(), maxsplit=1)
            return _parse_clock_time(start), _parse_clock_time(end)
        except ValueError as exc:
            msg = f"Invalid lesson time range: {self.time!r}"
            raise ValueError(msg) from exc


def _parse_clock_time(value: str) -> dt.time:
    """Parse an hour and minute, with optional seconds."""
    match = _CLOCK_TIME.fullmatch(value)
    if match is None:
        msg = f"Invalid clock time: {value!r}"
        raise ValueError(msg)
    hour, minute, second = match.groups()
    return dt.time(int(hour), int(minute), int(second or "0"))


class Day[T: str | None](BaseModel):
    """
    A single day within a study week.

    Attributes:
        date: Date string returned by CHSU.
        weekday: Numeric weekday returned by CHSU.
        lessons: Classes scheduled for this day.

    """

    date: str
    weekday: int
    lessons: list[Lesson[T]]

    @model_validator(mode="before")
    @classmethod
    def _from_list(cls, data: object) -> object:
        """Convert the API's positional day record into named fields."""
        return unpack_record(data, ("date", "weekday", "lessons"))

    @property
    def calendar_date(self) -> dt.date:
        """Return the schedule day as a calendar date."""
        return parse_date(self.date)

    @property
    def weekday_name(self) -> str:
        """Return the Russian name of the weekday."""
        return (
            WEEKDAY_NAMES.get(self.weekday)
            or WEEKDAY_NAMES[self.calendar_date.isoweekday()]
        )


class Week[T: str | None](BaseModel):
    """
    A study week in a timetable response.

    Attributes:
        number: Study week number reported by the university.
        days: Days included in the requested date range for this week.

    """

    number: int
    days: list[Day[T]]

    @model_validator(mode="before")
    @classmethod
    def _from_list(cls, data: object) -> object:
        """Convert the API's positional week record into named fields."""
        return unpack_record(data, ("number", "days"))


type Schedule = list[Week[str | None]]

WeekList: TypeAdapter[Schedule] = TypeAdapter(list[Week[str | None]])
