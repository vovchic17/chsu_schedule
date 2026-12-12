from html import unescape
from html.parser import HTMLParser
from typing import override
from urllib.parse import urlsplit


def is_online_label(label: str | None) -> bool:
    """Return whether the label marks an online lesson."""
    return label is not None and label.strip().casefold() == "онлайн"


def _absolute_http_url(href: str | None) -> str | None:
    """Return an absolute HTTP(S) URL with a valid host and port."""
    if href is None:
        return None
    url = href.strip()
    if "\\" in url or any(
        char.isspace() or not char.isprintable() for char in url
    ):
        return None
    try:
        parts = urlsplit(url)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            return None
        _ = parts.port  # Accessing the port validates it when present.
    except ValueError:
        return None
    return url


class _AuditoriumHTMLParser(HTMLParser):
    """Collect visible label text and the link for an online lesson."""

    def __init__(self) -> None:
        """Initialize buffers for label text and the current anchor."""
        super().__init__()
        self.text: list[str] = []
        self.online_url: str | None = None
        self._anchor_href: str | None = None
        self._anchor_start = 0

    @override
    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        """Track the destination and starting position of an anchor."""
        if tag == "a":
            self._anchor_href = next(
                (value for name, value in attrs if name == "href"),
                None,
            )
            self._anchor_start = len(self.text)

    @override
    def handle_data(self, data: str) -> None:
        """Append a text fragment to the room label."""
        self.text.append(data)

    @override
    def handle_endtag(self, tag: str) -> None:
        """Store the first usable URL associated with an online label."""
        if tag != "a":
            return
        href, self._anchor_href = self._anchor_href, None
        label = "".join(self.text[self._anchor_start :])
        if self.online_url is None and is_online_label(label):
            self.online_url = _absolute_http_url(href)


def parse_auditorium(value: str | None) -> tuple[str | None, str | None]:
    """Read the plain label and optional online URL from the API value."""
    if value is None:
        return None, None
    if "<" not in value:
        value = unescape(value)
        if "<" not in value:
            return value.strip() or None, None

    parser = _AuditoriumHTMLParser()
    parser.feed(value)
    parser.close()
    label = "".join(parser.text).strip() or None
    return label, parser.online_url if is_online_label(label) else None
