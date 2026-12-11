"""{% asset 'css/tailwind.css' %} -> /static/css/tailwind.css?v=1765481234

The ?v= stamp is the file's modification time, so browsers fetch a fresh copy
as soon as a CSS/JS file changes instead of showing a stale cached one.
"""
import os
from functools import lru_cache

from django import template
from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()


def _mtime(path):
    found = finders.find(path)
    if not found and settings.STATIC_ROOT:
        found = os.path.join(settings.STATIC_ROOT, path)
    try:
        return int(os.path.getmtime(found))
    except (TypeError, OSError):
        return None


_cached_mtime = lru_cache(maxsize=64)(_mtime)


@register.simple_tag
def asset(path):
    version = _mtime(path) if settings.DEBUG else _cached_mtime(path)
    url = static(path)
    return f"{url}?v={version}" if version else url
