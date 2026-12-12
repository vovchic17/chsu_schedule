# Быстрый старт

## Установка

Библиотека требует Python 3.13 или новее.

Пакет в PyPI называется `chsu_schedule`. Если вы используете uv, добавьте его
в зависимости проекта.

```bash
uv add chsu_schedule
```

Для установки через pip выполните команду.

```bash
pip install chsu_schedule
```

Для установки из скачанного репозитория выполните `python -m pip install .` в его корне.

## Синхронный код

Возьмём первую группу из справочника и выведем её занятия на текущую учебную неделю.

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

## Асинхронный код

В приложении на `asyncio` используйте те же методы с `await`.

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

## Управление сессией

Контекстный менеджер переиспользует одну HTTP-сессию и её пул соединений
на время блока. Сессия, которую открыл контекстный менеджер, закрывается
при выходе из внешнего блока. Для одиночного запроса можно вызвать метод
напрямую. Клиент откроет и закроет временную сессию сам.

В режиме по умолчанию клиент выбирает способ вызова по наличию работающего
цикла `asyncio`. Вне контекстного менеджера можно задать `mode="async"` или
`mode="sync"`, чтобы явно указать режим и получить точный тип результата.
Например, для одиночного вызова `asyncio.run(CHSUSchedule(mode="async").get_groups())`
корутина нужна ещё до запуска цикла.

Чтобы использовать сессию для нескольких вызовов, откройте её через
`start()` и освободите соединения через `close()`. Открытая вручную сессия
остаётся доступной после выхода из контекстного менеджера. В асинхронном
режиме открывайте, используйте и закрывайте сессию в одном цикле событий.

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

[Расписание и справочники](schedule.md) описывают поиск, выбор дат и поля занятий.
