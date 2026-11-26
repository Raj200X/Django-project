from django.conf import settings
from django.db import models

from apps.capsules.models import Capsule


class ActivityLog(models.Model):
    capsule = models.ForeignKey(Capsule, null=True, blank=True, on_delete=models.SET_NULL, related_name="activity_events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="activity_events")
    event_type = models.CharField(max_length=40)
    object_id = models.UUIDField(null=True, blank=True)
    occurred_at = models.DateTimeField(auto_now_add=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("-occurred_at",)
        indexes = [
            models.Index(fields=("capsule", "occurred_at"), name="activity_capsule_time_idx"),
            models.Index(fields=("actor", "-occurred_at"), name="activity_actor_time_idx"),
        ]

    def __str__(self):
        return self.event_type
