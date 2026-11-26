from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render

from apps.accounts.models import User
from apps.capsules.models import Capsule, CapsuleMembership
from apps.capsules.policies import RevealEngine
from apps.core.models import ActivityLog
from apps.invitations.models import CapsuleInvitation
from apps.memories.models import Reflection
from apps.notifications.models import Notification


def react_app(request):
    dist_index = settings.BASE_DIR / "frontend" / "dist" / "index.html"
    if dist_index.exists():
        with open(dist_index, "r", encoding="utf-8") as f:
            return HttpResponse(f.read(), content_type="text/html")
    return landing(request)


def landing(request):
    if request.user.is_authenticated:
        return dashboard(request)
    return render(request, "core/landing.html")


@login_required
def dashboard(request):
    memberships = CapsuleMembership.objects.filter(
        user=request.user, withdrawn_at__isnull=True, archived_at__isnull=True,
    ).select_related("capsule").order_by("capsule__unlock_at")
    capsules = list(memberships[:8])
    next_reveal = next((m.capsule for m in capsules if m.capsule.cancelled_at is None and m.capsule.unlock_at > RevealEngine.now()), None)
    unread = Notification.objects.filter(user=request.user, read_at__isnull=True).count()
    own_events = ActivityLog.objects.filter(actor=request.user).select_related("capsule")[:8]
    recent_reflections = Reflection.objects.filter(membership__user=request.user, membership__withdrawn_at__isnull=True).select_related("membership__capsule")[:4]
    return render(request, "core/dashboard.html", {
        "memberships": capsules,
        "next_reveal": next_reveal,
        "unread_count": unread,
        "recent_events": own_events,
        "recent_reflections": recent_reflections,
        "phase_resolver": RevealEngine.phase,
    })


def about(request):
    return render(request, "core/about.html")


@staff_member_required
def staff_dashboard(request):
    now = RevealEngine.now()
    counts = {"draft": 0, "accepting": 0, "sealed": 0, "revealed": 0, "cancelled": 0}
    for capsule in Capsule.objects.only("published_at", "contribution_deadline", "unlock_at", "cancelled_at").iterator():
        counts[RevealEngine.phase(capsule, now)] += 1
    return render(request, "core/staff_dashboard.html", {
        "user_count": User.objects.count(),
        "pending_invites": CapsuleInvitation.objects.filter(status="pending", expires_at__gt=now).count(),
        "verified_user_count": User.objects.filter(email_verified_at__isnull=False).count(),
        "counts": counts,
    })
