# CHSU schedule client

An async Python client for the [CHSU schedule](https://www.chsu.ru/raspisanie/)
with Pydantic models. Requires Python 3.13 or newer.

## Quick start

```python
import asyncio
from datetime import datetime
from chsu_schedule import CHSUSchedule


async def main() -> None:
    async with CHSUSchedule() as client:
        schedule = await client.get_group_schedule_by_title(
            "1ПИб-02-1оп-26",
            datetime.now(),
            datetime.now(),
        )
        print(schedule)


if __name__ == "__main__":
    asyncio.run(main())
```
