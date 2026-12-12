---
title: Главная
description: Синхронный и асинхронный Python-клиент для расписания ЧГУ.
template: home.html
hide:
  - navigation
  - toc
hero:
  description: Получайте расписание групп, преподавателей и аудиторий ЧГУ. Синхронный и асинхронный доступ с типизированными моделями.
  quickstart: Быстрый старт
  reference: Справочник API
  example: Синхронный запрос
---

<div class="grid cards chsu-guides" role="navigation" aria-label="Разделы документации" markdown="1">

- **[Быстрый старт](quickstart.md)**

    Установка и первые запросы к расписанию.

- **[Расписание и справочники](schedule.md)**

    Поиск групп, даты, кеш справочников и данные онлайн-занятий.

- **[Справочник API](reference/client.md)**

    Методы клиента, типы расписания и исключения.

</div>

<section class="chsu-home-install" aria-labelledby="home-install" markdown="1">

<div class="chsu-home-install__intro" markdown="1">

## Установка { #home-install }

Требуется Python 3.13 или новее.

</div>

<div class="chsu-home-command" markdown="1">

**uv**

```bash
uv add chsu_schedule
```

</div>

<div class="chsu-home-command" markdown="1">

**pip**

```bash
pip install chsu_schedule
```

</div>

</section>

<div class="chsu-home-details" markdown="1">

<section aria-labelledby="home-requests" markdown="1">

## Получение расписания { #home-requests }

По идентификатору из справочника можно запросить расписание на день, неделю или диапазон дат.

<div class="chsu-home-methods" markdown="1">

- **Группа** [`get_group_schedule()`](reference/client.md#chsu_schedule.client.client.CHSUSchedule.get_group_schedule)
- **Преподаватель** [`get_teacher_schedule()`](reference/client.md#chsu_schedule.client.client.CHSUSchedule.get_teacher_schedule)
- **Аудитория** [`get_auditorium_schedule()`](reference/client.md#chsu_schedule.client.client.CHSUSchedule.get_auditorium_schedule)

</div>

[Поиск в справочниках и форматы дат](schedule.md)

</section>

<section aria-labelledby="home-response" markdown="1">

## Работа с ответом { #home-response }

Расписание состоит из недель, в которых есть дни и занятия. Сохраните ответ в `schedule`, чтобы вывести предмет и аудиторию или ссылку на онлайн-занятие.

```python
for week in schedule:
    for day in week.days:
        for lesson in day.lessons:
            location = lesson.online_url or lesson.auditorium_name or "—"
            print(lesson.subject, location)
```

[Модели и поля расписания](reference/models.md)

</section>

</div>

Источник данных — [публичное расписание Череповецкого государственного университета](https://www.chsu.ru/raspisanie/).
{: .chsu-source }
