# Клиент

`CHSUSchedule` импортируется из `chsu_schedule`. Все его методы запросов
доступны в синхронном и асинхронном режимах. В справочнике показаны
сигнатуры асинхронной реализации. В синхронном режиме методы сразу возвращают
описанный результат. Примеры обоих способов вызова есть в
[быстром старте](../quickstart.md).

::: chsu_schedule.client.client.CHSUSchedule
    options:
      heading_level: 2

## HTTP-сессия

`Session` импортируется из `chsu_schedule.client`. Это асинхронная
HTTP-сессия для прямых запросов к JSON-эндпоинтам расписания.

::: chsu_schedule.client.session.Session
    options:
      heading_level: 3
