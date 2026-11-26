from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.core.services import record_activity
from apps.core.time import database_now
from apps.invitations.models import CapsuleInvitation
from apps.memories.models import CapsuleAttachment, CapsuleContribution, Prediction
from apps.memories.storage import private_storage
from apps.notifications.services import notify

from .models import Capsule, CapsuleMembership
from .policies import CapsulePhase, RevealEngine


@transaction.atomic
def create_capsule(*, creator, form_data):
    capsule = Capsule.objects.create(creator=creator, **form_data)
    CapsuleMembership.objects.create(
        capsule=capsule, user=creator, role=CapsuleMembership.Role.CREATOR,
        joined_at=capsule.created_at,
    )
    record_activity("capsule_created", capsule=capsule, actor=creator, object_id=capsule.pk, metadata={"kind": capsule.kind})
    return capsule


@transaction.atomic
def publish_capsule(*, capsule_id, actor):
    capsule = Capsule.objects.select_for_update().get(pk=capsule_id)
    membership = CapsuleMembership.objects.filter(capsule=capsule, user=actor, withdrawn_at__isnull=True).first()
    if not membership or membership.role != CapsuleMembership.Role.CREATOR:
        raise PermissionDenied
    now = database_now()
    if capsule.cancelled_at or capsule.published_at:
        raise ValidationError("This capsule can no longer be published.")
    if not now < capsule.contribution_deadline < capsule.unlock_at:
        raise ValidationError("Choose a future contribution deadline before the reveal date.")
    capsule.published_at = now
    capsule.save(update_fields=("published_at",))
    record_activity("capsule_published", capsule=capsule, actor=actor, object_id=capsule.pk)
    return capsule


@transaction.atomic
def update_capsule_metadata(*, capsule_id, actor, cleaned_data):
    capsule = Capsule.objects.select_for_update().get(pk=capsule_id)
    decision = RevealEngine.can_edit_capsule(actor, capsule)
    RevealEngine.require(decision)
    if CapsuleContribution.objects.filter(
        membership__capsule=capsule,
        state=CapsuleContribution.State.SUBMITTED,
    ).exists():
        raise ValidationError("Capsule details cannot be changed after a contribution is submitted.")
    now = database_now()
    deadline = cleaned_data["contribution_deadline"]
    unlock_at = cleaned_data["unlock_at"]
    if deadline <= now or unlock_at <= deadline:
        raise ValidationError("Choose a future contribution deadline before the reveal date.")
    for field in ("title", "description"):
        setattr(capsule, field, cleaned_data[field])
    capsule.contribution_deadline = deadline
    capsule.unlock_at = unlock_at
    capsule.save(update_fields=("title", "description", "contribution_deadline", "unlock_at"))
    if capsule.published_at:
        for invitation in CapsuleInvitation.objects.filter(capsule=capsule, status=CapsuleInvitation.Status.PENDING):
            invitation.expires_at = min(invitation.expires_at, deadline)
            invitation.save(update_fields=("expires_at",))
    return capsule


@transaction.atomic
def cancel_capsule(*, capsule_id, actor):
    capsule = Capsule.objects.select_for_update().get(pk=capsule_id)
    decision = RevealEngine.can_edit_capsule(actor, capsule)
    RevealEngine.require(decision)
    now = database_now()
    if capsule.published_at and now >= capsule.contribution_deadline:
        raise ValidationError("A sealed capsule can no longer be canceled.")
    if capsule.cancelled_at:
        return capsule
    storage_keys = list(CapsuleAttachment.objects.filter(contribution__membership__capsule=capsule).values_list("storage_key", flat=True))
    CapsuleAttachment.objects.filter(contribution__membership__capsule=capsule).delete()
    Prediction.objects.filter(contribution__membership__capsule=capsule).delete()
    CapsuleContribution.objects.filter(membership__capsule=capsule).delete()
    capsule.cancelled_at = now
    capsule.cancellation_reason_code = "creator_cancelled"
    capsule.save(update_fields=("cancelled_at", "cancellation_reason_code"))
    capsule.invitations.filter(status="pending").update(status="revoked", revoked_at=now)
    record_activity("capsule_canceled", capsule=capsule, actor=actor, object_id=capsule.pk, metadata={"reason_code": "creator_cancelled"})
    transaction.on_commit(lambda: [private_storage().delete(key) for key in storage_keys])
    return capsule


@transaction.atomic
def archive_capsule(*, capsule_id, actor, archived=True):
    capsule = Capsule.objects.select_for_update().get(pk=capsule_id)
    membership = CapsuleMembership.objects.select_for_update().filter(capsule=capsule, user=actor, withdrawn_at__isnull=True).first()
    if not membership:
        raise PermissionDenied
    if RevealEngine.phase(capsule) != CapsulePhase.REVEALED:
        raise ValidationError("Only a revealed capsule can be archived.")
    membership.archived_at = database_now() if archived else None
    membership.save(update_fields=("archived_at",))
    return membership


@transaction.atomic
def withdraw_membership(*, capsule_id, actor):
    capsule = Capsule.objects.select_for_update().get(pk=capsule_id)
    membership = CapsuleMembership.objects.select_for_update().filter(capsule=capsule, user=actor, withdrawn_at__isnull=True).first()
    if not membership or membership.role == CapsuleMembership.Role.CREATOR:
        raise PermissionDenied
    membership.withdrawn_at = database_now()
    membership.save(update_fields=("withdrawn_at",))
    record_activity("member_withdrew", capsule=capsule, actor=actor, object_id=membership.pk)
    return membership
