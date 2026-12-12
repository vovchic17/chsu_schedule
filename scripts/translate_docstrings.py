from __future__ import annotations

import tomllib
from pathlib import Path
from typing import TYPE_CHECKING, override

from griffe import Extension

if TYPE_CHECKING:
    from griffe import Object


class RussianDocstrings(Extension):
    """Translate docstrings while retaining signatures and anchors."""

    def __init__(self) -> None:
        """Load the catalog keyed by fully qualified Python names."""
        with Path(__file__).with_name("docstrings.ru.toml").open("rb") as file:
            self._translations: dict[str, str] = tomllib.load(file)

    @override
    def on_instance(self, *, obj: Object, **_kwargs: object) -> None:
        """Replace the docstring when a translation is available."""
        translation = self._translations.get(obj.path)
        if obj.docstring is not None and translation is not None:
            obj.docstring.value = translation.strip()
