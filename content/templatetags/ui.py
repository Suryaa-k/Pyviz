import re

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def md_lite(value):
    """Tiny, safe markup: blank-line paragraphs, `code`, **bold**, '- ' bullet lines."""
    text = escape(value or "")
    out = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.split("\n")
        if all(l.strip().startswith("- ") for l in lines if l.strip()):
            out.append("<ul>" + "".join(f"<li>{l.strip()[2:]}</li>" for l in lines if l.strip()) + "</ul>")
        else:
            out.append("<p>" + "<br>".join(lines) + "</p>")
    html = "".join(out)
    html = re.sub(r"`([^`]+)`", r"<code>\1</code>", html)
    html = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", html)
    return mark_safe(html)


@register.filter
def highlight(value, query):
    text = escape(value or "")
    q = (query or "").strip()
    if not q:
        return mark_safe(text)
    pattern = re.compile("(" + re.escape(escape(q)) + ")", re.I)
    return mark_safe(pattern.sub(r"<mark>\1</mark>", text))


@register.filter
def pct(done, total):
    try:
        return round(100 * int(done) / int(total)) if int(total) else 0
    except (TypeError, ValueError):
        return 0
