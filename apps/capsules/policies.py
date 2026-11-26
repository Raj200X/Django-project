from dataclasses import dataclass

from django.core.exceptions import PermissionDenied
from django.db.models import Q

from apps.core.time import database_now


class CapsulePhase:
    DRAFT = "draft"
    ACCEPTING = "accepting"
    SEALED = "sealed"
    REVEALED = "revealed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class AccessDecision:
    allowed: bool
    reason: str


class RevealEngine:
    """Single policy for lifecycle and object-level access decisions."""

    @staticmethod
    def now():
        return database_now()

    @staticmethod
    def phase(capsule, now=None):
        now = now or RevealEngine.now()
        if capsule.cancelled_at is not None:
            return CapsulePhase.CANCELLED
        if capsule.published_at is None:
            return CapsulePhase.DRAFT
        if now < capsule.contribution_deadline:
            return CapsulePhase.ACCEPTING
        if now < capsule.unlock_at:
            return CapsulePhase.SEALED
        return CapsulePhase.REVEALED

    @staticmethod
    def active_membership(user, capsule):
        if not user or not user.is_authenticated:
            return None
        return capsule.memberships.filter(user=user, withdrawn_at__isnull=True).first()

    @staticmethod
    def eligible_contributions(capsule):
        return capsule.memberships.filter(
            joined_at__lte=capsule.contribution_deadline,
            contribution__state="submitted",
            contribution__submitted_at__lte=capsule.contribution_deadline,
        ).filter(
            # A withdrawal after sealing revokes that user's access but does not
            # rewrite the immutable collective record for remaining members.
            Q(withdrawn_at__isnull=True) | Q(withdrawn_at__gt=capsule.contribution_deadline)
        ).select_related("user", "contribution").order_by("contribution__submitted_at", "id")

    @staticmethod
    def can_view_metadata(user, capsule, membership=None):
        membership = membership or RevealEngine.active_membership(user, capsule)
        allowed = bool(membership and membership.user_id == user.pk and membership.withdrawn_at is None)
        return AccessDecision(allowed, "active_membership_required")

    @staticmethod
    def can_edit_capsule(user, capsule, membership=None):
        membership = membership or RevealEngine.active_membership(user, capsule)
        now = RevealEngine.now()
        allowed = bool(
            membership and membership.user_id == user.pk and membership.role == "creator" and capsule.cancelled_at is None
            and (capsule.published_at is None or now < capsule.contribution_deadline)
        )
        return AccessDecision(allowed, "creator_and_editable_phase_required")

    @staticmethod
    def can_invite(user, capsule, membership=None):
        membership = membership or RevealEngine.active_membership(user, capsule)
        now = RevealEngine.now()
        allowed = bool(
            capsule.kind == "collective" and membership and membership.user_id == user.pk and membership.role == "creator"
            and membership.withdrawn_at is None and capsule.cancelled_at is None
            and capsule.published_at is not None and now < capsule.contribution_deadline
        )
        return AccessDecision(allowed, "creator_and_accepting_phase_required")

    @staticmethod
    def can_edit_contribution(user, contribution, now=None):
        membership = getattr(contribution, "membership", contribution)
        capsule = membership.capsule
        now = now or RevealEngine.now()
        allowed = bool(
            user.is_authenticated and membership.user_id == user.pk
            and membership.withdrawn_at is None and capsule.cancelled_at is None
            and capsule.published_at is not None and now < capsule.contribution_deadline
        )
        return AccessDecision(allowed, "own_active_contribution_before_deadline_required")

    @staticmethod
    def can_view_contribution(user, contribution, now=None):
        membership = contribution.membership
        capsule = membership.capsule
        now = now or RevealEngine.now()
        requester = RevealEngine.active_membership(user, capsule)
        if not requester or capsule.cancelled_at is not None:
            return AccessDecision(False, "active_membership_required")
        if membership.user_id == user.pk and membership.withdrawn_at is None:
            return AccessDecision(True, "own_contribution")
        if now < capsule.unlock_at:
            return AccessDecision(False, "sealed_from_other_members")
        allowed = RevealEngine.eligible_contributions(capsule).filter(pk=membership.pk).exists()
        return AccessDecision(allowed, "revealed_eligible_contribution" if allowed else "contribution_not_eligible")

    @staticmethod
    def can_view_reveal(user, capsule, membership=None, now=None):
        membership = membership or RevealEngine.active_membership(user, capsule)
        now = now or RevealEngine.now()
        allowed = bool(
            membership and membership.user_id == user.pk and membership.withdrawn_at is None
            and membership.joined_at <= capsule.contribution_deadline and capsule.cancelled_at is None
            and capsule.published_at is not None and now >= capsule.unlock_at
        )
        return AccessDecision(allowed, "active_member_after_unlock_required")

    @staticmethod
    def can_accept_invitation(capsule, now=None):
        now = now or RevealEngine.now()
        allowed = bool(
            capsule.kind == "collective" and capsule.published_at is not None
            and capsule.cancelled_at is None and now < capsule.contribution_deadline
        )
        return AccessDecision(allowed, "capsule_accepting_invitations_required")

    @staticmethod
    def require(decision):
        if not decision.allowed:
            raise PermissionDenied(decision.reason)
