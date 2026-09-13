from pydantic import BaseModel, TypeAdapter, model_validator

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
    def _from_list(cls, data: list) -> dict[str, object]:
        if not isinstance(data, (list, tuple)) or len(data) != 7:  # noqa: PLR2004
            msg = f"Expected a 7-item lesson list, got: {data!r}"
            raise ValueError(msg)
        return {
            "time": data[0],
            "lesson_type": data[1],
            "subject": data[2],
            "building": data[3] or None,
            "auditorium": data[4] or None,
            "groups": data[5],
            "tutors": data[6],
        }


class Day[T: str | None](BaseModel):
    """A single day within a study week."""

    date: str
    weekday: int
    lessons: list[Lesson[T]]

    @model_validator(mode="before")
    @classmethod
    def _from_list(cls, data: list) -> dict[str, object]:
        if not isinstance(data, (list, tuple)) or len(data) != 3:  # noqa: PLR2004
            msg = f"Expected a [date, weekday, lessons] triplet, got: {data!r}"
            raise ValueError(msg)
        return {"date": data[0], "weekday": data[1], "lessons": data[2]}


class Week[T: str | None](BaseModel):
    """A study week — the top level of a schedule response."""

    number: int
    days: list[Day[T]]

    @model_validator(mode="before")
    @classmethod
    def _from_list(cls, data: list) -> dict[str, object]:
        if not isinstance(data, (list, tuple)) or len(data) != 2:  # noqa: PLR2004
            msg = f"Expected a [number, days] pair, got: {data!r}"
            raise ValueError(msg)
        return {"number": data[0], "days": data[1]}


WeekList = TypeAdapter(list[Week])
