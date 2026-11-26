from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import verified_required
from apps.core.time import database_now
from apps.invitations.forms import InvitationForm
from apps.invitations.models import CapsuleInvitation
from apps.memories.models import CapsuleContribution
from apps.notifications.models import Notification
from apps.notifications.services import notify

from .forms import CapsuleCreateForm, CapsuleMetadataForm
from .models import Capsule, CapsuleMembership
from .policies import CapsulePhase, RevealEngine
from .services import archive_capsule, cancel_capsule, create_capsule, publish_capsule, update_capsule_metadata, withdraw_membership


def _active_membership(user, capsule):
    return CapsuleMembership.objects.filter(capsule=capsule, user=user, withdrawn_at__isnull=True).select_related("user").first()


@login_required
def capsule_list(request):
    archived = request.GET.get("archived") == "1"
    memberships = CapsuleMembership.objects.filter(
        user=request.user, withdrawn_at__isnull=True,
    ).select_related("capsule")
    memberships = memberships.filter(archived_at__isnull=(not archived))
    kind = request.GET.get("kind")
    if kind in Capsule.Kind.values:
        memberships = memberships.filter(capsule__kind=kind)
    query = request.GET.get("q", "").strip()
    if query:
        memberships = memberships.filter(Q(capsule__title__icontains=query) | Q(capsule__description__icontains=query))
    return render(request, "capsules/list.html", {"memberships": memberships, "archived": archived, "query": query})


@verified_required
def capsule_create(request):
    form = CapsuleCreateForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        capsule = create_capsule(creator=request.user, form_data=form.cleaned_data)
        messages.success(request, "Your capsule draft is ready.")
        return redirect("capsules:detail", capsule_id=capsule.pk)
    return render(request, "capsules/create.html", {"form": form})


@login_required
def capsule_detail(request, capsule_id):
    capsule = get_object_or_404(Capsule, pk=capsule_id)
    membership = _active_membership(request.user, capsule)
    if not membership:
        raise Http404
    phase = RevealEngine.phase(capsule)
    if phase == CapsulePhase.REVEALED:
        RevealEngine.require(RevealEngine.can_view_reveal(request.user, capsule, membership))
        eligible_members = RevealEngine.eligible_contributions(capsule).prefetch_related("contribution__attachments", "contribution__predictions")
        for eligible in eligible_members:
            if eligible.withdrawn_at is None:
                notify(eligible.user, Notification.Kind.REVEAL_AVAILABLE, f"reveal:{capsule.pk}", f"{capsule.title} is ready to open.", capsule)
        return render(request, "capsules/reveal.html", {
            "capsule": capsule,
            "membership": membership,
            "contributions": eligible_members,
            "phase": phase,
        })

    own_contribution = None
    try:
        own_contribution = membership.contribution
    except CapsuleContribution.DoesNotExist:
        pass
    invitations = capsule.invitations.filter(status=CapsuleInvitation.Status.PENDING) if membership.role == CapsuleMembership.Role.CREATOR else None
    invite_form = InvitationForm() if invitations is not None else None
    return render(request, "capsules/detail.html", {
        "capsule": capsule,
        "membership": membership,
        "phase": phase,
        "own_contribution": own_contribution,
        "memberships": capsule.memberships.filter(withdrawn_at__isnull=True).select_related("user"),
        "invitations": invitations,
        "invite_form": invite_form,
        "now": database_now(),
    })


@verified_required
def capsule_edit(request, capsule_id):
    capsule = get_object_or_404(Capsule, pk=capsule_id)
    membership = _active_membership(request.user, capsule)
    if not membership or membership.role != CapsuleMembership.Role.CREATOR:
        raise Http404
    form = CapsuleMetadataForm(request.POST or None, instance=capsule)
    if request.method == "POST" and form.is_valid():
        try:
            capsule = update_capsule_metadata(capsule_id=capsule.pk, actor=request.user, cleaned_data=form.cleaned_data)
        except ValidationError as exc:
            form.add_error(None, exc)
        except PermissionDenied:
            raise Http404
        else:
            messages.success(request, "Capsule details updated.")
            return redirect("capsules:detail", capsule_id=capsule.pk)
    return render(request, "capsules/edit.html", {"form": form, "capsule": capsule})


@require_POST
@verified_required
def capsule_publish(request, capsule_id):
    capsule = get_object_or_404(Capsule, pk=capsule_id)
    try:
        publish_capsule(capsule_id=capsule.pk, actor=request.user)
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    except PermissionDenied:
        raise Http404
    else:
        messages.success(request, "Your capsule is now accepting contributions.")
    return redirect("capsules:detail", capsule_id=capsule.pk)


@require_POST
@verified_required
def capsule_cancel(request, capsule_id):
    capsule = get_object_or_404(Capsule, pk=capsule_id)
    try:
        cancel_capsule(capsule_id=capsule.pk, actor=request.user)
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    except PermissionDenied:
        raise Http404
    else:
        messages.success(request, "The capsule was canceled and its stored contributions were removed.")
    return redirect("capsules:detail", capsule_id=capsule.pk)


@require_POST
@login_required
def capsule_archive(request, capsule_id):
    capsule = get_object_or_404(Capsule, pk=capsule_id)
    try:
        archive_capsule(capsule_id=capsule.pk, actor=request.user)
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    except PermissionDenied:
        raise Http404
    return redirect("capsules:list")


@require_POST
@login_required
def capsule_unarchive(request, capsule_id):
    capsule = get_object_or_404(Capsule, pk=capsule_id)
    try:
        archive_capsule(capsule_id=capsule.pk, actor=request.user, archived=False)
    except PermissionDenied:
        raise Http404
    return redirect("capsules:list")


@require_POST
@login_required
def capsule_leave(request, capsule_id):
    capsule = get_object_or_404(Capsule, pk=capsule_id)
    try:
        withdraw_membership(capsule_id=capsule.pk, actor=request.user)
    except PermissionDenied:
        raise Http404
    messages.success(request, "You have left the capsule. Its sealed entry remains in the collective memory if it was eligible.")
    return redirect("capsules:list")
