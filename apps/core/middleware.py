from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone


class TimezoneMiddleware:
    """Activate a validated per-user IANA zone for form parsing and display."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        zone = "UTC"
        if getattr(request, "user", None) and request.user.is_authenticated:
            try:
                zone = request.user.profile.timezone
            except (AttributeError, ObjectDoesNotExist):
                zone = "UTC"
        try:
            active_zone = ZoneInfo(zone)
        except ZoneInfoNotFoundError:
            active_zone = ZoneInfo("UTC")
        with timezone.override(active_zone):
            return self.get_response(request)
