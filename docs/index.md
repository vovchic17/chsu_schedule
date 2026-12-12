---
title: Home
description: A sync and async Python client for the CHSU timetable.
template: home.html
hide:
  - navigation
  - toc
hero:
  description: Fetch CHSU timetables for student groups, teachers, and rooms with typed results in synchronous and asynchronous code.
  quickstart: Quick start
  reference: API reference
  example: Synchronous request
---

<div class="grid cards chsu-guides" role="navigation" aria-label="Documentation" markdown="1">

- **[Quick start](quickstart.md)**

    Install the package and make your first timetable requests.

- **[Timetables and directories](schedule.md)**

    Find groups, choose dates, cache directory data, and read online lesson details.

- **[API reference](reference/client.md)**

    Client methods, timetable models, and exceptions.

</div>

<section class="chsu-home-install" aria-labelledby="home-install" markdown="1">

<div class="chsu-home-install__intro" markdown="1">

## Installation { #home-install }

Requires Python 3.13 or newer.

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

## Request a timetable { #home-requests }

Use an ID from the directory to request a timetable for one day, a week, or a date range.

<div class="chsu-home-methods" markdown="1">

- **Student group** [`get_group_schedule()`](reference/client.md#chsu_schedule.client.client.CHSUSchedule.get_group_schedule)
- **Teacher** [`get_teacher_schedule()`](reference/client.md#chsu_schedule.client.client.CHSUSchedule.get_teacher_schedule)
- **Room** [`get_auditorium_schedule()`](reference/client.md#chsu_schedule.client.client.CHSUSchedule.get_auditorium_schedule)

</div>

[Find IDs and choose dates](schedule.md)

</section>

<section aria-labelledby="home-response" markdown="1">

## Read the response { #home-response }

Each result contains weeks, then days and lessons. If you save it as `schedule`, this snippet prints each subject with its room or online link.

```python
for week in schedule:
    for day in week.days:
        for lesson in day.lessons:
            location = lesson.online_url or lesson.auditorium_name or "—"
            print(lesson.subject, location)
```

[Timetable models and fields](reference/models.md)

</section>

</div>

The client uses the public timetable from [Cherepovets State University](https://www.chsu.ru/raspisanie/).
{: .chsu-source }
