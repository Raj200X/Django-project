import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q


class Capsule(models.Model):
    class Kind(models.TextChoices):
        PERSONAL = "personal", "Personal"
        COLLECTIVE = "collective", "Collaborative"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_capsules")
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.PERSONAL)
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    cover_key = models.CharField(max_length=255, blank=True)
    display_timezone = models.CharField(max_length=64, default="UTC")
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)
    contribution_deadline = models.DateTimeField()
    unlock_at = models.DateTimeField()
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason_code = models.CharField(max_length=32, blank=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.CheckConstraint(condition=Q(kind__in=("personal", "collective")), name="capsule_kind_allowed"),
            models.CheckConstraint(condition=Q(unlock_at__gt=models.F("contribution_deadline")), name="capsule_unlock_after_deadline"),
            models.CheckConstraint(condition=Q(published_at__isnull=True) | Q(published_at__lt=models.F("contribution_deadline")), name="capsule_publish_before_deadline"),
        ]
        indexes = [
            models.Index(fields=("creator", "-created_at"), name="capsule_creator_created_idx"),
            models.Index(fields=("unlock_at",), name="capsule_unlock_at_idx"),
        ]

    def __str__(self):
        return self.title

    @property
    def phase(self):
        from .policies import RevealEngine
        return RevealEngine.phase(self)


class CapsuleMembership(models.Model):
    class Role(models.TextChoices):
        CREATOR = "creator", "Creator"
        PARTICIPANT = "participant", "Participant"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    capsule = models.ForeignKey(Capsule, on_delete=models.PROTECT, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="capsule_memberships")
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.PARTICIPANT)
    joined_at = models.DateTimeField()
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("joined_at", "id")
        constraints = [
            models.UniqueConstraint(fields=("capsule", "user"), name="unique_capsule_user_membership"),
            models.UniqueConstraint(fields=("capsule",), condition=Q(role="creator"), name="one_creator_membership_per_capsule"),
            models.CheckConstraint(condition=Q(role__in=("creator", "participant")), name="membership_role_allowed"),
        ]
        indexes = [models.Index(fields=("user", "-joined_at"), name="member_user_joined_idx")]

    @property
    def is_active(self):
        return self.withdrawn_at is None

    def __str__(self):
        return f"{self.user} in {self.capsule}"
