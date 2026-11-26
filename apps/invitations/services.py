import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.urls import reverse

from apps.accounts.models import User
from apps.capsules.models import CapsuleMembership
from apps.capsules.policies import RevealEngine
from apps.core.services import record_activity
from apps.core.time import database_now
from apps.notifications.models import Notification
from apps.notifications.services import notify

from .models import CapsuleInvitation


def _digest(raw_token):
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _deliver(invitation_id, recipient, subject, message):
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [recipient], fail_silently=False)
    except Exception:
        CapsuleInvitation.objects.filter(pk=invitation_id).update(delivery_state="failed")
    else:
        CapsuleInvitation.objects.filter(pk=invitation_id).update(delivery_state="sent")


@transaction.atomic
def create_invitation(*, capsule, actor, email, request):
    capsule = type(capsule).objects.select_for_update().get(pk=capsule.pk)
    decision = RevealEngine.can_invite(actor, capsule)
    RevealEngine.require(decision)
    normalized = User.objects.normalize_email(email).strip().lower()
    if normalized == actor.email.lower():
        raise ValidationError("You are already part of this capsule.")
    now = database_now()
    already_member = CapsuleMembership.objects.filter(capsule=capsule, user__email__iexact=normalized).exists()
    if already_member:
        raise ValidationError("That person is already a member or previously left this capsule.")
    pending = CapsuleInvitation.objects.filter(capsule=capsule, invited_email=normalized, status=CapsuleInvitation.Status.PENDING).first()
    if pending and pending.expires_at > now:
        raise ValidationError("A current invitation has already been sent to that address.")
    if pending:
        pending.status = CapsuleInvitation.Status.REVOKED
        pending.revoked_at = now
        pending.save(update_fields=("status", "revoked_at"))
    raw_token = secrets.token_urlsafe(32)
    expiry = min(now + timedelta(days=settings.INVITATION_TTL_DAYS), capsule.contribution_deadline)
    invitee = User.objects.filter(email__iexact=normalized).first()
    invitation = CapsuleInvitation.objects.create(
        capsule=capsule, inviter=actor, invited_email=normalized,
        invited_user=invitee, token_digest=_digest(raw_token), expires_at=expiry,
    )
    path = reverse("invitations:preview", kwargs={"token": raw_token})
    link = request.build_absolute_uri(path)
    transaction.on_commit(lambda: _deliver(
        invitation.pk, normalized, f"You're invited to {capsule.title}",
        f"{actor.display_name} invited you to a private TimeCapsule. Accept here: {link}\n\nThis invitation expires on {expiry.isoformat()}.",
    ))
    record_activity("invitation_sent", capsule=capsule, actor=actor, object_id=invitation.pk)
    return invitation


@transaction.atomic
def accept_invitation(*, raw_token, user):
    candidate = CapsuleInvitation.objects.filter(token_digest=_digest(raw_token)).only("pk", "capsule_id").first()
    if not candidate:
        raise PermissionDenied
    from apps.capsules.models import Capsule
    capsule = Capsule.objects.select_for_update().get(pk=candidate.capsule_id)
    invitation = CapsuleInvitation.objects.select_for_update().get(pk=candidate.pk)
    now = database_now()
    if invitation.status != CapsuleInvitation.Status.PENDING or now >= invitation.expires_at:
        raise ValidationError("This invitation is no longer available.")
    if user.email.strip().lower() != invitation.invited_email.lower() or not user.email_verified_at:
        raise PermissionDenied("Sign in with the verified email address that received this invitation.")
    if not RevealEngine.can_accept_invitation(capsule, now).allowed:
        raise ValidationError("This capsule is no longer accepting members.")
    if user.pk == capsule.creator_id:
        raise ValidationError("The capsule creator is already a member.")
    membership, created = CapsuleMembership.objects.get_or_create(
        capsule=capsule, user=user,
        defaults={"role": CapsuleMembership.Role.PARTICIPANT, "joined_at": now},
    )
    if not created and membership.withdrawn_at is None:
        raise ValidationError("You are already a member of this capsule.")
    if not created:
        raise ValidationError("A withdrawn membership cannot be reused.")
    invitation.status = CapsuleInvitation.Status.ACCEPTED
    invitation.accepted_at = now
    invitation.invited_user = user
    invitation.save(update_fields=("status", "accepted_at", "invited_user"))
    record_activity("invitation_accepted", capsule=capsule, actor=user, object_id=invitation.pk)
    notify(capsule.creator, Notification.Kind.INVITATION_ACCEPTED, f"invite-accepted:{invitation.pk}", f"{user.display_name} joined {capsule.title}.", capsule)
    return membership


@transaction.atomic
def decline_invitation(*, raw_token, user):
    invitation = CapsuleInvitation.objects.select_for_update().select_related("capsule").filter(token_digest=_digest(raw_token)).first()
    now = database_now()
    if not invitation or invitation.status != CapsuleInvitation.Status.PENDING or now >= invitation.expires_at:
        raise ValidationError("This invitation is no longer available.")
    if user.email.strip().lower() != invitation.invited_email.lower() or not user.email_verified_at:
        raise PermissionDenied
    invitation.status = CapsuleInvitation.Status.DECLINED
    invitation.declined_at = now
    invitation.invited_user = user
    invitation.save(update_fields=("status", "declined_at", "invited_user"))
    record_activity("invitation_declined", capsule=invitation.capsule, actor=user, object_id=invitation.pk)
    return invitation


@transaction.atomic
def revoke_invitation(*, invitation_id, actor):
    candidate = CapsuleInvitation.objects.only("capsule_id").get(pk=invitation_id)
    from apps.capsules.models import Capsule
    capsule = Capsule.objects.select_for_update().get(pk=candidate.capsule_id)
    invitation = CapsuleInvitation.objects.select_for_update().get(pk=invitation_id)
    if capsule.creator_id != actor.pk:
        raise PermissionDenied
    if invitation.status != CapsuleInvitation.Status.PENDING:
        raise ValidationError("Only a pending invitation can be revoked.")
    invitation.status = CapsuleInvitation.Status.REVOKED
    invitation.revoked_at = database_now()
    invitation.save(update_fields=("status", "revoked_at"))
    return invitation


@transaction.atomic
def resend_invitation(*, invitation_id, actor, request):
    candidate = CapsuleInvitation.objects.only("capsule_id").get(pk=invitation_id)
    from apps.capsules.models import Capsule
    capsule = Capsule.objects.select_for_update().get(pk=candidate.capsule_id)
    invitation = CapsuleInvitation.objects.select_for_update().get(pk=invitation_id)
    if capsule.creator_id != actor.pk:
        raise PermissionDenied
    if invitation.status != CapsuleInvitation.Status.PENDING or not RevealEngine.can_invite(actor, capsule).allowed:
        raise ValidationError("This invitation can no longer be resent.")
    now = database_now()
    raw_token = secrets.token_urlsafe(32)
    expiry = min(now + timedelta(days=settings.INVITATION_TTL_DAYS), capsule.contribution_deadline)
    invitation.token_digest = _digest(raw_token)
    invitation.expires_at = expiry
    invitation.delivery_state = "queued"
    invitation.save(update_fields=("token_digest", "expires_at", "delivery_state"))
    link = request.build_absolute_uri(reverse("invitations:preview", kwargs={"token": raw_token}))
    transaction.on_commit(lambda: _deliver(
        invitation.pk, invitation.invited_email, f"You're invited to {capsule.title}",
        f"{actor.display_name} invited you to a private TimeCapsule. Accept here: {link}\n\nThis invitation expires on {expiry.isoformat()}.",
    ))
    return invitation
