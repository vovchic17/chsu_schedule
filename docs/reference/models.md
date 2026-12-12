# Models

Import the models from `chsu_schedule.types`. A timetable request returns
`Schedule`, an alias for `list[Week[str | None]]`.
See [Timetables and directories](../schedule.md) for display properties and
online lesson details.

## Timetable

::: chsu_schedule.types.schedule.Week
    options:
      heading_level: 3

::: chsu_schedule.types.schedule.Day
    options:
      heading_level: 3

::: chsu_schedule.types.schedule.Lesson
    options:
      heading_level: 3

`chsu_schedule.types.LESSON_TYPE_NAMES` maps the codes in `Lesson.lesson_type`
to Russian lesson type names.

## Directories

::: chsu_schedule.types.group.Group
    options:
      heading_level: 3

::: chsu_schedule.types.teacher.Teacher
    options:
      heading_level: 3

::: chsu_schedule.types.auditorium.Building
    options:
      heading_level: 3

::: chsu_schedule.types.auditorium.Auditorium
    options:
      heading_level: 3

Use the Pydantic adapters `WeekList`, `GroupList`, `TeacherList`, and
`BuildingList` to validate API responses outside the client.
