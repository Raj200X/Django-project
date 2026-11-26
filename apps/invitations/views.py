import hashlib

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import verified_required
from apps.capsules.models import Capsule, CapsuleMembership
from apps.capsules.policies import RevealEngine

from .forms import InvitationForm
from .models import CapsuleInvitation
from .services import accept_invitation, create_invitation, decline_invitation, resend_invitation, revoke_invitation


def _token_digest(raw_token):
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


@verified_required
def invite(request, capsule_id):
    capsule = get_object_or_404(Capsule, pk=capsule_id)
    membership = CapsuleMembership.objects.filter(capsule=capsule, user=request.user, withdrawn_at__isnull=True).first()
    if not membership or not RevealEngine.can_invite(request.user, capsule, membership).allowed:
        raise PermissionDenied
    form = InvitationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            create_invitation(capsule=capsule, actor=request.user, email=form.cleaned_data["email"], request=request)
        except ValidationError as exc:
            form.add_error(None, exc)
        except PermissionDenied:
            raise PermissionDenied
        else:
            messages.success(request, "Invitation sent.")
            return redirect("capsules:detail", capsule_id=capsule.pk)
    return render(request, "capsules/invite.html", {"capsule": capsule, "form": form})


def invitation_preview(request, token):
    invitation = CapsuleInvitation.objects.select_related("capsule", "inviter").filter(token_digest=_token_digest(token)).first()
    if not invitation:
        return render(request, "invitations/unavailable.html", status=404)
    expired = invitation.is_expired or invitation.status != CapsuleInvitation.Status.PENDING
    accepting = RevealEngine.can_accept_invitation(invitation.capsule).allowed
    if expired or not accepting:
        return render(request, "invitations/unavailable.html", {"capsule_title": invitation.capsule.title}, status=410)
    if request.user.is_authenticated and request.method == "POST":
        return redirect("invitations:accept", token=token)
    return render(request, "invitations/preview.html", {"invitation": invitation, "token": token})


@verified_required
@require_POST
def invitation_accept(request, token):
    try:
        membership = accept_invitation(raw_token=token, user=request.user)
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
        return render(request, "invitations/unavailable.html", status=400)
    except PermissionDenied:
        messages.error(request, "Sign in with the verified email address that received this invitation.")
        return render(request, "invitations/unavailable.html", status=403)
    messages.success(request, "You joined the capsule. Your contribution stays private until the reveal.")
    return redirect("capsules:detail", capsule_id=membership.capsule_id)


@verified_required
@require_POST
def invitation_decline(request, token):
    try:
        decline_invitation(raw_token=token, user=request.user)
    except (ValidationError, PermissionDenied):
        return render(request, "invitations/unavailable.html", status=400)
    messages.info(request, "Invitation declined.")
    return redirect("core:dashboard")


@require_POST
@verified_required
def revoke(request, invitation_id):
    invitation = get_object_or_404(CapsuleInvitation, pk=invitation_id)
    try:
        revoke_invitation(invitation_id=invitation.pk, actor=request.user)
    except (ValidationError, PermissionDenied):
        return render(request, "core/forbidden.html", status=403)
    messages.success(request, "The pending invitation was revoked.")
    return redirect("capsules:detail", capsule_id=invitation.capsule_id)


@require_POST
@verified_required
def resend(request, invitation_id):
    invitation = get_object_or_404(CapsuleInvitation, pk=invitation_id)
    try:
        resend_invitation(invitation_id=invitation.pk, actor=request.user, request=request)
    except (ValidationError, PermissionDenied):
        return render(request, "core/forbidden.html", status=403)
    messages.success(request, "A fresh invitation link has been sent. The previous link no longer works.")
    return redirect("capsules:detail", capsule_id=invitation.capsule_id)
