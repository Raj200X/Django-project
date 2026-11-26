from django.db import IntegrityError, transaction

from .models import Notification


def notify(user, kind, dedupe_key, message, capsule=None):
    try:
        with transaction.atomic():
            obj, _ = Notification.objects.get_or_create(
                user=user,
                dedupe_key=dedupe_key,
                defaults={"kind": kind, "message": message[:240], "capsule": capsule},
            )
            return obj
    except IntegrityError:
        return Notification.objects.get(user=user, dedupe_key=dedupe_key)
