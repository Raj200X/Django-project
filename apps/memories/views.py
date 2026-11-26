from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import get_valid_filename
from django.views.decorators.http import require_POST

from apps.capsules.models import Capsule, CapsuleMembership
from apps.capsules.policies import CapsulePhase, RevealEngine
from apps.core.models import ActivityLog
from apps.memories.forms import ContributionForm, PredictionFormSet, ReflectionForm
from apps.memories.models import CapsuleAttachment, CapsuleContribution, Prediction, Reflection
from apps.memories.services import can_access_attachment, save_contribution, save_reflection
from apps.memories.storage import private_storage


def _membership_or_404(user, capsule):
    membership = CapsuleMembership.objects.filter(capsule=capsule, user=user, withdrawn_at__isnull=True).select_related("capsule").first()
    if not membership:
        raise Http404
    return membership


@login_required
def contribution(request, capsule_id):
    capsule = get_object_or_404(Capsule, pk=capsule_id)
    membership = _membership_or_404(request.user, capsule)
    if capsule.cancelled_at:
        raise Http404
    try:
        existing = membership.contribution
    except CapsuleContribution.DoesNotExist:
        existing = None
    phase = RevealEngine.phase(capsule)
    if phase == CapsulePhase.REVEALED:
        return redirect("capsules:detail", capsule_id=capsule.pk)
    if phase != CapsulePhase.ACCEPTING:
        if request.method == "POST":
            messages.error(request, "The contribution deadline has passed. Your entry is sealed.")
            return redirect("memories:contribution", capsule_id=capsule.pk)
        return render(request, "memories/locked.html", {"capsule": capsule, "contribution": existing, "phase": phase})

    current_predictions = existing.predictions.all() if existing else Prediction.objects.none()
    form = ContributionForm(request.POST or None, instance=existing)
    prediction_formset = PredictionFormSet(request.POST or None, queryset=current_predictions)
    if request.method == "POST" and form.is_valid() and prediction_formset.is_valid():
        intent = request.POST.get("intent", "draft")
        if intent not in {"draft", "submit"}:
            form.add_error(None, "Choose whether to save a draft or submit this entry.")
        else:
            try:
                save_contribution(
                    membership_id=membership.pk,
                    user=request.user,
                    contribution_form=form,
                    prediction_formset=prediction_formset,
                    uploads=request.FILES.getlist("attachments"),
                    remove_ids=request.POST.getlist("remove_attachments"),
                    intent=intent,
                )
            except PermissionDenied:
                messages.error(request, "The contribution deadline has passed. Your entry is sealed.")
                return redirect("memories:contribution", capsule_id=capsule.pk)
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                messages.success(request, "Your entry is submitted and sealed until the reveal." if intent == "submit" else "Your private draft is saved.")
                return redirect("memories:contribution", capsule_id=capsule.pk)
    attachments = existing.attachments.filter(deleted_at__isnull=True) if existing else []
    return render(request, "memories/contribution_form.html", {
        "capsule": capsule,
        "membership": membership,
        "form": form,
        "prediction_formset": prediction_formset,
        "attachments": attachments,
        "deadline": capsule.contribution_deadline,
    })


@login_required
def attachment_download(request, attachment_id):
    attachment = get_object_or_404(CapsuleAttachment.objects.select_related("contribution__membership__capsule"), pk=attachment_id)
    if not can_access_attachment(request.user, attachment):
        raise Http404
    try:
        file_handle = private_storage().open(attachment.storage_key, "rb")
    except FileNotFoundError:
        raise Http404
    response = FileResponse(
        file_handle,
        as_attachment=True,
        filename=get_valid_filename(attachment.original_name),
        content_type=attachment.detected_mime_type,
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response


@login_required
def prediction_list(request):
    predictions = Prediction.objects.filter(
        contribution__membership__user=request.user,
        contribution__membership__withdrawn_at__isnull=True,
    ).select_related("contribution__membership__capsule").order_by("-created_at")
    category = request.GET.get("category")
    if category in Prediction.Category.values:
        predictions = predictions.filter(category=category)
    return render(request, "memories/predictions.html", {"predictions": predictions, "categories": Prediction.Category.choices, "selected_category": category})


@login_required
def prediction_reflection(request, prediction_id):
    prediction = get_object_or_404(
        Prediction.objects.select_related("contribution__membership__capsule"),
        pk=prediction_id,
        contribution__membership__user=request.user,
        contribution__membership__withdrawn_at__isnull=True,
    )
    membership = prediction.contribution.membership
    capsule = membership.capsule
    if not RevealEngine.can_view_reveal(request.user, capsule, membership).allowed:
        raise Http404
    instance = Reflection.objects.filter(membership=membership, prediction=prediction).first()
    form = ReflectionForm(request.POST or None, instance=instance)
    form.fields["outcome"].required = True
    if request.method == "POST" and form.is_valid():
        try:
            reflection = save_reflection(membership=membership, user=request.user, prediction=prediction, form=form)
        except PermissionDenied:
            raise Http404
        messages.success(request, "Your reflection is saved privately.")
        return redirect("memories:prediction_reflection", prediction_id=prediction.pk)
    return render(request, "memories/reflection.html", {"form": form, "prediction": prediction, "capsule": capsule, "reflection": instance})


@login_required
def general_reflection(request, capsule_id):
    capsule = get_object_or_404(Capsule, pk=capsule_id)
    membership = _membership_or_404(request.user, capsule)
    if not RevealEngine.can_view_reveal(request.user, capsule, membership).allowed:
        raise Http404
    form = ReflectionForm(request.POST or None)
    form.fields["outcome"].required = False
    if request.method == "POST" and form.is_valid():
        try:
            reflection = save_reflection(membership=membership, user=request.user, prediction=None, form=form)
        except PermissionDenied:
            raise Http404
        messages.success(request, "Your reflection is saved privately.")
        return redirect("memories:general_reflection", capsule_id=capsule.pk)
    reflections = membership.reflections.filter(prediction__isnull=True)
    return render(request, "memories/reflection.html", {"form": form, "capsule": capsule, "reflections": reflections})


@login_required
def timeline(request):
    memberships = CapsuleMembership.objects.filter(user=request.user, withdrawn_at__isnull=True).values_list("capsule_id", flat=True)
    visible_events = ActivityLog.objects.filter(capsule_id__in=memberships).filter(
        Q(actor=request.user)
        | Q(event_type__in=("capsule_created", "capsule_published", "capsule_canceled"))
    ).select_related("capsule", "actor")
    own_reflections = Reflection.objects.filter(membership__user=request.user, membership__withdrawn_at__isnull=True).select_related("membership__capsule", "prediction")
    items = [(event.occurred_at, "event", event) for event in visible_events[:100]]
    items += [(reflection.created_at, "reflection", reflection) for reflection in own_reflections[:100]]
    items.sort(key=lambda item: item[0], reverse=True)
    return render(request, "memories/timeline.html", {"items": items[:100]})
