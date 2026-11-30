import hashlib
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from django import template
from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.utils.html import format_html

register = template.Library()


@register.simple_tag
def versioned_static(path):
    """Keep production manifest URLs; invalidate local assets when bytes change."""
    url = static(path)
    if not settings.DEBUG:
        return url
    source = finders.find(path)
    if source is None:
        return url
    version = hashlib.sha256(Path(source).read_bytes()).hexdigest()[:12]
    parts = urlsplit(url)
    query = [*parse_qsl(parts.query, keep_blank_values=True), ("v", version)]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


@register.simple_tag
def icon(name):
    return format_html(
        '<svg class="icon" aria-hidden="true"><use href="{}#{}"></use></svg>',
        versioned_static("icons.svg"),
        name,
    )


@register.simple_tag
def input_field(field):
    attrs = (
        {
            "class": "form-check-input"
            if field.field.widget.input_type == "checkbox"
            else "form-control"
        }
        if hasattr(field.field.widget, "input_type")
        else {"class": "form-control"}
    )
    if field.errors:
        attrs.update({"aria-invalid": "true", "aria-describedby": f"{field.auto_id}_errors"})
    elif field.help_text:
        attrs["aria-describedby"] = f"{field.auto_id}_help"
    return field.as_widget(attrs=attrs)
