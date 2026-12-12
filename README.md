<p align="center">
  <img src="https://vovchic17.github.io/chsu-schedule-docs/assets/chsu-schedule-logo.svg" width="200" height="200" alt="chsu_schedule logo">
</p>

<h1 align="center">chsu_schedule</h1>

A sync and async Python client for the [CHSU schedule](https://www.chsu.ru/raspisanie/)
with Pydantic models. Requires Python 3.13 or newer.

## Installation

Add `chsu_schedule` from PyPI as a project dependency with uv.

```bash
uv add chsu_schedule
```

Or install it with pip.

```bash
pip install chsu_schedule
```

## Quick start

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

In a synchronous script, use the same methods without `await`.

```python
from chsu_schedule import CHSUSchedule

with CHSUSchedule() as client:
    print(client.get_groups())
```

Use `mode="async"` to get a coroutine even outside a running event loop, or
`mode="sync"` to require synchronous calls.

The guides cover schedule queries, caching, and the API reference.
[English docs](https://vovchic17.github.io/chsu-schedule-docs/) ·
[Русская документация](https://vovchic17.github.io/chsu-schedule-docs/ru/)

The project is distributed under the
[MIT license](https://github.com/vovchic17/chsu_schedule/blob/main/LICENSE.txt).
