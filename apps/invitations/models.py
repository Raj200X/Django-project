import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.capsules.models import Capsule


class CapsuleInvitation(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"
        REVOKED = "revoked", "Revoked"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    capsule = models.ForeignKey(Capsule, on_delete=models.CASCADE, related_name="invitations")
    inviter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sent_capsule_invitations")
    invited_email = models.EmailField()
    invited_user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="received_capsule_invitations")
    token_digest = models.CharField(max_length=64, unique=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    delivery_state = models.CharField(max_length=12, choices=(("queued", "Queued"), ("sent", "Sent"), ("failed", "Failed")), default="queued")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    declined_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(fields=("capsule", "invited_email"), condition=Q(status="pending"), name="one_pending_capsule_email_invite"),
            models.CheckConstraint(condition=Q(expires_at__gt=models.F("created_at")), name="invitation_expiry_after_creation"),
            models.CheckConstraint(condition=Q(status__in=("pending", "accepted", "declined", "revoked")), name="invitation_status_allowed"),
        ]
        indexes = [models.Index(fields=("capsule", "status"), name="invite_capsule_status_idx")]

    @property
    def is_expired(self):
        from apps.core.time import database_now
        return database_now() >= self.expires_at

    def __str__(self):
        return f"Invitation to {self.capsule} for {self.invited_email}"
