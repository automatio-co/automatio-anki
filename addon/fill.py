"""What goes into a field: no Anki code here, so it can be tested on its own."""

from __future__ import annotations

import html
import re

MODES = ("task", "search", "read")


def plain(value: str) -> str:
    """The text of a field, without its HTML."""
    text = re.sub(r"(?i)<br\s*/?>|</(div|p|li)>", "\n", value or "")
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def to_html(text: str) -> str:
    return html.escape(text.strip(), quote=False).replace("\n", "<br>")


def expand(template: str, fields: dict[str, str]) -> str:
    """Replaces {Field name} by the text of that field. An unknown name is an error, not an empty string."""

    def value(match):
        name = match.group(1)
        if name not in fields:
            raise KeyError(f"This note has no field named {name}.")
        return plain(fields[name])

    return re.sub(r"\{([^{}]+)\}", value, template)


def fill(client, mode: str, template: str, fields: dict[str, str], cancelled=lambda: False) -> str:
    """The HTML for the target field of one note."""
    if mode not in MODES:
        raise ValueError(f"Unknown mode {mode}.")
    text = expand(template, fields).strip()
    if not text:
        raise ValueError("The request is empty for this note.")
    if mode == "read":
        return to_html(client.read_page(text))
    if mode == "search":
        results = client.search(text)[:3]
        if not results:
            raise ValueError("The search found nothing.")
        return "<br>".join(
            f'<a href="{html.escape(r["url"])}">{html.escape(r.get("title") or r["url"])}</a>: '
            f'{html.escape(r.get("description") or "")}'
            for r in results
            if r.get("url", "").startswith(("http://", "https://"))
        )
    goal = text + "\n\nAnswer with the text for one flashcard field only: short, plain text, no heading."
    return to_html(client.run_task(goal, cancelled=cancelled))
