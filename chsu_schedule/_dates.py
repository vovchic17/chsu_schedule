from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

MOSCOW_ZONE = "Europe/Moscow"

type DateInput = str | date


def parse_date(value: DateInput) -> date:
    """Read a date from a date object or a CHSU or ISO date string."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        msg = "Expected a date object or a date string"
        raise TypeError(msg)
    value = value.strip()
    try:
        if "." in value:
            day, month, year = value.split(".")
            iso_date = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
            return date.fromisoformat(iso_date)
        return date.fromisoformat(value)
    except ValueError as exc:
        msg = f"Invalid date {value!r}: expected DD.MM.YYYY or YYYY-MM-DD"
        raise ValueError(msg) from exc


def format_date(value: date) -> str:
    """Format a date for the CHSU endpoint."""
    return f"{value.day:02}.{value.month:02}.{value.year:04}"


def validate_range(first: DateInput, last: DateInput) -> tuple[date, date]:
    """Parse the endpoints and reject a reversed range."""
    start, end = parse_date(first), parse_date(last)
    if start > end:
        msg = "date_from must be on or before date_to"
        raise ValueError(msg)
    return start, end


def moscow_today() -> date:
    """Return today's date in the time zone used by CHSU."""
    return datetime.now(ZoneInfo(MOSCOW_ZONE)).date()


def week_dates(day: DateInput | None) -> tuple[date, date]:
    """Return the Monday and Sunday of the week containing day."""
    current = moscow_today() if day is None else parse_date(day)
    monday = current - timedelta(days=current.weekday())
    return monday, monday + timedelta(days=6)
