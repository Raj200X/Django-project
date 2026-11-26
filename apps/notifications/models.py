import uuid

from django.conf import settings
from django.db import models

from apps.capsules.models import Capsule


class Notification(models.Model):
    class Kind(models.TextChoices):
        INVITATION = "invitation", "Capsule invitation"
        INVITATION_ACCEPTED = "invitation_accepted", "Invitation accepted"
        CONTRIBUTION_SAVED = "contribution_saved", "Contribution saved"
        REVEAL_AVAILABLE = "reveal_available", "Capsule revealed"
        REMINDER = "reminder", "Capsule reminder"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    capsule = models.ForeignKey(Capsule, null=True, blank=True, on_delete=models.SET_NULL, related_name="notifications")
    kind = models.CharField(max_length=32, choices=Kind.choices)
    dedupe_key = models.CharField(max_length=180)
    message = models.CharField(max_length=240)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    email_state = models.CharField(max_length=12, default="skipped")

    class Meta:
        ordering = ("-created_at",)
        constraints = [models.UniqueConstraint(fields=("user", "dedupe_key"), name="unique_user_notification_dedupe")]
        indexes = [models.Index(fields=("user", "-created_at"), name="notification_user_created_idx")]

    def __str__(self):
        return self.message
