# Exceptions

Import these exceptions from `chsu_schedule.exceptions`. Catch
`ChsuScheduleError` to handle the exceptions defined by the library. Inspect
`ChsuHTTPError.status`, `ChsuAPIError.error`, or
`AmbiguousEntityError.matches` for details about a specific failure.

`AmbiguousEntityError` inherits from `EntityNotFoundError`. Catch the more
specific exception first if you handle multiple matches and missing matches
separately.

::: chsu_schedule.exceptions
    options:
      show_root_heading: false
      show_root_toc_entry: false
      heading_level: 2
