# Исключения

Исключения библиотеки импортируются из `chsu_schedule.exceptions`.
`ChsuScheduleError` позволяет обработать их одним блоком `except`. Для отдельных
случаев у `ChsuHTTPError` есть `status`, у `ChsuAPIError` — `error`,
а у `AmbiguousEntityError` — `matches`.

`AmbiguousEntityError` наследуется от `EntityNotFoundError`. Если отсутствие
совпадений и неоднозначность нужно обработать по-разному, перехватывайте
`AmbiguousEntityError` первым.

::: chsu_schedule.exceptions
    options:
      show_root_heading: false
      show_root_toc_entry: false
      heading_level: 2
