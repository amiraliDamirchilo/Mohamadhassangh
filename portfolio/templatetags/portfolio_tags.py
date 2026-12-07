import re

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()

_ACCENT_RE = re.compile(r"\*(.+?)\*")


@register.filter
def accent(value):
    """Escape text, then turn *words* into a gradient-accent span."""
    escaped = escape(value or "")
    return mark_safe(_ACCENT_RE.sub(r'<span class="accent">\1</span>', escaped))


@register.filter
def plain(value):
    """Strip the *accent* markers (for <title>, alt text, etc.)."""
    return (value or "").replace("*", "")
