# Timetables and directories

## Find a group, teacher, or room

Use the directory methods to find IDs for timetable requests. The `search_*`
methods return all partial matches. They ignore case and extra whitespace.

| Entity | Directory | Search |
| --- | --- | --- |
| Student group | `get_groups()` | `search_groups(query)` |
| Teacher | `get_teachers()` | `search_teachers(query)` |
| Room | `get_auditoriums()` | `search_auditoriums(query)` |
| Building with rooms | `get_buildings()` | |

`get_auditoriums()` and `search_auditoriums()` accept a `building` filter.
Pass a numeric building ID or its full name to narrow the results.

`get_group_schedule_by_title()`, `get_teacher_schedule_by_name()`, and
`get_auditorium_schedule_by_title()` take the corresponding full title or name,
plus the start and end dates. A missing match raises `EntityNotFoundError`.
When several entities match, `AmbiguousEntityError.matches` contains a tuple
of candidates.

### Directory cache

Each client caches the group, teacher, and building directories in memory
for 300 seconds. The room list comes from the building directory. Pass
`refresh=True` to a directory method to reload it immediately, or
`CHSUSchedule(directory_ttl=0)` to disable the directory cache. You can modify
the returned lists and models without affecting the cache. The client fetches
timetable data on each request.

## Choose dates

| Entity | Date range | One day | One week |
| --- | --- | --- | --- |
| Group | `get_group_schedule()` | `get_group_schedule_for_day()` | `get_group_schedule_for_week()` |
| Teacher | `get_teacher_schedule()` | `get_teacher_schedule_for_day()` | `get_teacher_schedule_for_week()` |
| Room | `get_auditorium_schedule()` | `get_auditorium_schedule_for_day()` | `get_auditorium_schedule_for_week()` |

Pass a directory ID as the first argument. The range methods take inclusive
`date_from` and `date_to` values. Use a `datetime.date` or a string in
`DD.MM.YYYY` or `YYYY-MM-DD` format. The `*_for_day()` and `*_for_week()`
methods take one optional date and default to today in `Europe/Moscow`.
A week query covers the Monday through Sunday containing that date.

## Read lessons

A timetable is a list of weeks. Each week has `days`, and each day has
`lessons`. Use `day.calendar_date`, `day.weekday_name`, `lesson.start_time`,
and `lesson.end_time` for display. The time values have no attached time zone.
Reading a parsed date or time property raises `ValueError` if the corresponding
API string is invalid.

| Property | Value |
| --- | --- |
| `lesson.lesson_type_name` | The Russian lesson type in singular form, or the original value for an unknown code. The prefixes `п/э`, `п/экз`, and `п/экз.` at the start of a subject title mark an exam retake. |
| `lesson.auditorium_name` | Plain-text room label or `None`. |
| `lesson.is_online` | `True` when the location is marked online. The API label is `Онлайн`. |
| `lesson.online_url` | Absolute HTTP(S) URL when the API supplies one in an online lesson link. |

An online lesson can have no URL. `lesson.model_dump()` includes the stored
`lesson_type` and `auditorium` fields. Add the computed properties explicitly
if you need them in your own API response.

## Retries

The client retries GET requests after a delay when it encounters a transient
failure, such as a timetable HTTP 404 or a `{"error":"retry"}` response.
`retry_count` sets the total number of attempts, including the first one.
The default is five attempts with a base delay of 0.8 seconds. For a retryable
HTTP response, a valid `Retry-After` header can extend the delay up to `timeout`.
If the server requests a longer wait, the client raises `ChsuHTTPError`.
When attempts run out, the client raises an exception from the
[exceptions reference](reference/exceptions.md).
