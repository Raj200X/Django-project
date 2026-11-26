from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.capsules.models import Capsule, CapsuleMembership
from apps.capsules.policies import RevealEngine
from apps.core.services import record_activity
from apps.core.time import database_now
from apps.notifications.models import Notification
from apps.notifications.services import notify

from .models import CapsuleAttachment, CapsuleContribution, Prediction, Reflection
from .storage import private_storage, save_private_upload, validate_upload


@transaction.atomic
def save_contribution(*, membership_id, user, contribution_form, prediction_formset, uploads, remove_ids, intent):
    membership = CapsuleMembership.objects.select_related("capsule").get(pk=membership_id, user=user)
    capsule = Capsule.objects.select_for_update().get(pk=membership.capsule_id)
    membership = CapsuleMembership.objects.select_for_update().get(pk=membership.pk)
    now = database_now()
    decision = RevealEngine.can_edit_contribution(user, membership, now)
    RevealEngine.require(decision)

    contribution, created = CapsuleContribution.objects.select_for_update().get_or_create(membership=membership)
    contribution.letter_text = contribution_form.cleaned_data["letter_text"]
    contribution.group_message = contribution_form.cleaned_data["group_message"]
    if intent == "submit":
        has_prediction = any(bool(item.get("statement", "").strip()) for item in prediction_formset.cleaned_data if item and not item.get("DELETE")) if prediction_formset else False
        has_upload = bool(uploads)
        if not (contribution.letter_text.strip() or contribution.group_message.strip() or has_prediction or has_upload):
            raise ValidationError("Add a letter, group message, prediction, or attachment before submitting.")
        if not contribution.submitted_at:
            contribution.submitted_at = now
        contribution.state = CapsuleContribution.State.SUBMITTED
    else:
        contribution.state = CapsuleContribution.State.DRAFT
        contribution.submitted_at = None
    contribution.save()

    saved_files = []
    keys_to_delete = []
    try:
        existing = CapsuleAttachment.objects.filter(contribution=contribution)
        for attachment in existing.filter(pk__in=remove_ids):
            keys_to_delete.append(attachment.storage_key)
            attachment.delete()

        for upload in uploads:
            safe_name, extension, mime, digest = validate_upload(upload)
            if CapsuleAttachment.objects.filter(contribution=contribution).count() + len(saved_files) >= settings.MAX_ATTACHMENTS_PER_CONTRIBUTION:
                raise ValidationError("A contribution can contain at most eight attachments.")
            storage_key = save_private_upload(upload, extension)
            saved_files.append(storage_key)
            CapsuleAttachment.objects.create(
                contribution=contribution,
                storage_key=storage_key,
                original_name=safe_name,
                detected_mime_type=mime,
                byte_size=upload.size,
                sha256=digest,
                scan_state=CapsuleAttachment.ScanState.CLEAN,
            )

        if prediction_formset is not None:
            instances = prediction_formset.save(commit=False)
            for deleted in prediction_formset.deleted_objects:
                deleted.delete()
            for prediction in instances:
                prediction.contribution = contribution
                prediction.save()

        record_activity(
            "contribution_submitted" if intent == "submit" else "contribution_saved",
            capsule=capsule, actor=user, object_id=contribution.pk,
            metadata={"count": len(saved_files)},
        )
        if intent == "submit":
            notify(user, Notification.Kind.CONTRIBUTION_SAVED, f"contribution:{contribution.pk}:submitted", f"Your entry for {capsule.title} is sealed until the reveal.", capsule)
    except Exception:
        transaction.set_rollback(True)
        for key in saved_files:
            private_storage().delete(key)
        raise
    transaction.on_commit(lambda: [private_storage().delete(key) for key in keys_to_delete])
    return contribution


def can_access_attachment(user, attachment):
    if attachment.deleted_at or attachment.scan_state != CapsuleAttachment.ScanState.CLEAN:
        return False
    return RevealEngine.can_view_contribution(user, attachment.contribution).allowed


@transaction.atomic
def save_reflection(*, membership, user, prediction, form):
    capsule = Capsule.objects.select_for_update().get(pk=membership.capsule_id)
    membership = CapsuleMembership.objects.select_for_update().get(pk=membership.pk, user=user, withdrawn_at__isnull=True)
    decision = RevealEngine.can_view_reveal(user, capsule, membership)
    RevealEngine.require(decision)
    if prediction and (prediction.contribution.membership_id != membership.pk):
        raise PermissionDenied
    reflection, _ = Reflection.objects.get_or_create(
        membership=membership,
        prediction=prediction,
        defaults={"body": form.cleaned_data["body"], "outcome": form.cleaned_data.get("outcome", "")},
    )
    reflection.body = form.cleaned_data["body"]
    reflection.outcome = form.cleaned_data.get("outcome", "") if prediction else ""
    reflection.save(update_fields=("body", "outcome", "updated_at"))
    record_activity("reflection_added", capsule=capsule, actor=user, object_id=reflection.pk)
    return reflection
