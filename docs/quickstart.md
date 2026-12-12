# Quick start

## Installation

The package requires Python 3.13 or newer. To add `chsu_schedule` from PyPI
to a project managed with uv, run the following command.

```bash
uv add chsu_schedule
```

To install with pip, run this command.

```bash
pip install chsu_schedule
```

To install from a checkout, run `python -m pip install .` in the repository root.

## Synchronous code

Read the group directory and print this week's timetable for the first group.

```python
from chsu_schedule import CHSUSchedule

with CHSUSchedule() as client:
    groups = client.get_groups()
    if groups:
        weeks = client.get_group_schedule_for_week(groups[0].id)
        for week in weeks:
            for day in week.days:
                for lesson in day.lessons:
                    print(day.calendar_date, lesson.time, lesson.subject)
```

## Asynchronous code

In an `asyncio` application, use the same methods with `await`.

```python
import asyncio

from chsu_schedule import CHSUSchedule


async def main() -> None:
    async with CHSUSchedule() as client:
        groups = await client.get_groups()
        if groups:
            print(await client.get_group_schedule_for_week(groups[0].id))


asyncio.run(main())
```

## Manage the HTTP session

The context manager shares one HTTP session and its connection pool for the
duration of the block. A session opened by the context manager closes when the
outermost block exits. For a one-off request, call the method directly and the
client will manage a temporary session.

By default, the client chooses how to run each call based on whether an
`asyncio` event loop is already running. Pass `mode="async"` or `mode="sync"`
to select a mode explicitly and get a precise return type outside a context
manager. For example, `asyncio.run(CHSUSchedule(mode="async").get_groups())`
needs a coroutine before the event loop starts.

To keep a session open across calls, open it with `start()` and release its
connections with `close()`. A session opened manually stays open across
context manager blocks. In async mode, open, use, and close the session in
the same event loop.

```python
from chsu_schedule import CHSUSchedule

client = CHSUSchedule(mode="sync")
client.start()
try:
    groups = client.get_groups()
    teachers = client.get_teachers()
finally:
    client.close()
```

See [Timetables and directories](schedule.md) for lookups, date ranges, and lesson fields.
