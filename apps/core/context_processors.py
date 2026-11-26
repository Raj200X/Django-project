def navigation_context(request):
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {"unread_notification_count": 0}
    from apps.notifications.models import Notification
    return {"unread_notification_count": Notification.objects.filter(user=request.user, read_at__isnull=True).count()}
