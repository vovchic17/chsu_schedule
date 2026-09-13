# CHSU schedule client

An async Python client for the CHSU (Cherepovets State University)
[schedule web page](https://www.chsu.ru/raspisanie/)
which wraps every endpoint with pydantic models.

## Quick start

```python
import asyncio
 
from chsu_schedule import CHSUSchedule
 
 
async def main() -> None:
    client = CHSUSchedule()
 
    # Directories
    groups = await client.get_groups()
    teachers = await client.get_teachers()
    buildings = await client.get_buildings()
 
    print(groups[0])       # Group(id=..., title='...')
    print(teachers[0])     # Teacher(id=..., name='...')
 
    # Schedule by id
    schedule = await client.get_group_schedule(
        groups[0].id, "10.09.2026", "12.09.2026",
    )
 
    # Schedule by title/name — no need to look up the id yourself
    schedule = await client.get_group_schedule_by_title(
        "1ИСб-01-1оп-22", "10.09.2026", "12.09.2026",
    )
    schedule = await client.get_teacher_schedule_by_name(
        "Иванов Иван Иванович", "10.09.2026", "12.09.2026",
    )
 
    for week in schedule:
        print(f"Week {week.number}")
        for day in week.days:
            print(f"  {day.date} ({day.weekday})")
            for lesson in day.lessons:
                print(
                    f"    {lesson.time} {lesson.lesson_type} "
                    f"{lesson.subject} — {lesson.tutors}"
                )
 
 
if __name__ == "__main__":
    asyncio.run(main())
```
