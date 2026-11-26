from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django import template
from django.utils import timezone

register = template.Library()


@register.filter
def in_zone(value, zone_name):
    if not value:
        return value
    try:
        return timezone.localtime(value, ZoneInfo(zone_name or "UTC"))
    except (ZoneInfoNotFoundError, ValueError, TypeError):
        return timezone.localtime(value, ZoneInfo("UTC"))
