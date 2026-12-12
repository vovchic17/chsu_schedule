# Модели

Модели импортируются из `chsu_schedule.types`. Результат запроса расписания
имеет тип `Schedule`, то есть `list[Week[str | None]]`.
Дополнительные свойства для отображения описаны на странице
[«Расписание и справочники»](../schedule.md).

## Расписание

::: chsu_schedule.types.schedule.Week
    options:
      heading_level: 3

::: chsu_schedule.types.schedule.Day
    options:
      heading_level: 3

::: chsu_schedule.types.schedule.Lesson
    options:
      heading_level: 3

Словарь `LESSON_TYPE_NAMES` доступен в `chsu_schedule.types`. Он сопоставляет
коды из `Lesson.lesson_type` с русскими названиями.

## Справочники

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

Для проверки ответов API вне клиента доступны адаптеры Pydantic
`WeekList`, `GroupList`, `TeacherList` и `BuildingList`.
