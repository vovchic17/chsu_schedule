# CHSU schedule client

An async Python client for the [CHSU schedule](https://www.chsu.ru/raspisanie/)
with Pydantic models. Requires Python 3.13 or newer.

## Quick start

```python
import asyncio

from chsu_schedule import CHSUSchedule


async def main() -> None:
    async with CHSUSchedule() as client:
        groups = await client.get_groups()
        if not groups:
            return

        schedule = await client.get_group_schedule_for_week(groups[0].id)

    for week in schedule:
        for day in week.days:
            print(day.date)
            for lesson in day.lessons:
                print(f"  {lesson.time} {lesson.subject}")


if __name__ == "__main__":
    asyncio.run(main())
```
