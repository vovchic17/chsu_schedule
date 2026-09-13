class ChsuScheduleError(Exception):
    """Base class for exceptions in this module."""


class ChsuAntiBotError(ChsuScheduleError):
    """Raised when the anti-bot protection is triggered."""


class EntityNotFoundError(ChsuScheduleError):
    """Raised when a group/teacher lookup by name finds no match, or too many."""
