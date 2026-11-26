import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.capsules.models import CapsuleMembership


class CapsuleContribution(models.Model):
    class State(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    membership = models.OneToOneField(CapsuleMembership, on_delete=models.PROTECT, related_name="contribution")
    letter_text = models.TextField(blank=True)
    group_message = models.TextField(blank=True)
    state = models.CharField(max_length=12, choices=State.choices, default=State.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(Q(state="submitted", submitted_at__isnull=False) | Q(state="draft", submitted_at__isnull=True)),
                name="contribution_state_matches_submission",
            )
        ]

    def __str__(self):
        return f"Contribution by {self.membership.user}"


class CapsuleAttachment(models.Model):
    class ScanState(models.TextChoices):
        CLEAN = "clean", "Clean"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    contribution = models.ForeignKey(CapsuleContribution, on_delete=models.PROTECT, related_name="attachments")
    storage_key = models.CharField(max_length=255, unique=True)
    original_name = models.CharField(max_length=255)
    detected_mime_type = models.CharField(max_length=127)
    byte_size = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    scan_state = models.CharField(max_length=12, choices=ScanState.choices, default=ScanState.CLEAN)
    created_at = models.DateTimeField(auto_now_add=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("created_at",)
        constraints = [models.CheckConstraint(condition=Q(byte_size__gt=0), name="attachment_size_positive")]
        indexes = [models.Index(fields=("contribution", "created_at"), name="attach_contrib_created_idx")]

    def __str__(self):
        return self.original_name


class Prediction(models.Model):
    class Category(models.TextChoices):
        CAREER = "career", "Career"
        EDUCATION = "education", "Education"
        PERSONAL = "personal", "Personal"
        RELATIONSHIP = "relationship", "Relationship"
        WORLD = "world", "World"
        OTHER = "other", "Other"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    contribution = models.ForeignKey(CapsuleContribution, on_delete=models.PROTECT, related_name="predictions")
    statement = models.TextField()
    category = models.CharField(max_length=24, choices=Category.choices, default=Category.OTHER)
    expected_by_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at", "id")
        indexes = [models.Index(fields=("contribution", "category"), name="prediction_contrib_cat_idx")]

    def __str__(self):
        return self.statement[:80]


class Reflection(models.Model):
    class Outcome(models.TextChoices):
        ACHIEVED = "achieved", "Achieved"
        PARTLY = "partly", "Partly achieved"
        NOT_YET = "not_yet", "Not yet"
        CHANGED = "changed", "Changed"
        UNKNOWN = "unknown", "Unknown"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    membership = models.ForeignKey(CapsuleMembership, on_delete=models.PROTECT, related_name="reflections")
    prediction = models.ForeignKey(Prediction, null=True, blank=True, on_delete=models.PROTECT, related_name="reflections")
    outcome = models.CharField(max_length=16, choices=Outcome.choices, blank=True)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(fields=("membership", "prediction"), condition=Q(prediction__isnull=False), name="one_reflection_per_member_prediction"),
            models.CheckConstraint(condition=Q(outcome__in=("", "achieved", "partly", "not_yet", "changed", "unknown")), name="reflection_outcome_allowed"),
        ]

    def __str__(self):
        return f"Reflection by {self.membership.user}"
