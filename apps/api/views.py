import json
import secrets
from datetime import datetime, timedelta
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from apps.accounts.forms import EmailAuthenticationForm, RegistrationForm
from apps.accounts.models import User, UserProfile
from apps.accounts.views import _send_verification
from apps.capsules.models import Capsule, CapsuleMembership
from apps.capsules.policies import CapsulePhase, RevealEngine
from apps.capsules.services import (
    archive_capsule,
    cancel_capsule,
    create_capsule,
    publish_capsule,
    update_capsule_metadata,
    withdraw_membership,
)
from apps.core.models import ActivityLog
from apps.core.time import database_now
from apps.invitations.models import CapsuleInvitation
from apps.invitations.services import (
    _digest,
    accept_invitation,
    create_invitation,
    decline_invitation,
    resend_invitation,
    revoke_invitation,
)
from apps.memories.models import CapsuleAttachment, CapsuleContribution, Prediction, Reflection
from apps.memories.services import can_access_attachment, save_reflection
from apps.memories.storage import private_storage, save_private_upload, validate_upload
from apps.notifications.models import Notification


def json_ok(data=None, status=200):
    payload = {"success": True}
    if data is not None:
        payload["data"] = data
    return JsonResponse(payload, status=status, encoder=DjangoJSONEncoder)


def json_err(message, status=400, details=None):
    payload = {"success": False, "error": str(message)}
    if details:
        payload["details"] = details
    return JsonResponse(payload, status=status)


def parse_body(request):
    if not request.body:
        return {}
    try:
        return json.loads(request.body.decode("utf-8"))
    except Exception:
        return {}


def format_user_payload(user):
    if not user or not user.is_authenticated:
        return None
    profile = getattr(user, "profile", None)
    return {
        "id": str(user.pk),
        "email": user.email,
        "display_name": user.display_name,
        "email_verified": bool(user.email_verified_at),
        "email_verified_at": user.email_verified_at.isoformat() if user.email_verified_at else None,
        "is_staff": user.is_staff,
        "timezone": profile.timezone if profile else "UTC",
        "email_notifications": profile.email_notifications if profile else True,
    }


def format_capsule_summary(capsule, user=None):
    now = database_now()
    phase = RevealEngine.phase(capsule, now)
    creator = capsule.creator
    membership = None
    if user and user.is_authenticated:
        membership = capsule.memberships.filter(user=user).first()

    countdown_target = None
    if phase in (CapsulePhase.DRAFT, CapsulePhase.ACCEPTING):
        countdown_target = capsule.contribution_deadline.isoformat()
    elif phase == CapsulePhase.SEALED:
        countdown_target = capsule.unlock_at.isoformat()

    has_submitted = False
    if membership:
        has_submitted = CapsuleContribution.objects.filter(
            membership=membership, state=CapsuleContribution.State.SUBMITTED
        ).exists()

    return {
        "id": str(capsule.pk),
        "title": capsule.title,
        "description": capsule.description,
        "kind": capsule.kind,
        "display_timezone": capsule.display_timezone,
        "created_at": capsule.created_at.isoformat(),
        "published_at": capsule.published_at.isoformat() if capsule.published_at else None,
        "contribution_deadline": capsule.contribution_deadline.isoformat(),
        "unlock_at": capsule.unlock_at.isoformat(),
        "cancelled_at": capsule.cancelled_at.isoformat() if capsule.cancelled_at else None,
        "phase": phase,
        "countdown_target": countdown_target,
        "creator": {
            "id": str(creator.pk),
            "display_name": creator.display_name,
            "email": creator.email,
        },
        "members_count": capsule.memberships.filter(withdrawn_at__isnull=True).count(),
        "my_membership": {
            "id": str(membership.pk),
            "role": membership.role,
            "joined_at": membership.joined_at.isoformat(),
            "is_active": membership.is_active,
            "is_archived": bool(membership.archived_at),
            "has_submitted": has_submitted,
        } if membership else None,
    }


# ==========================================
# AUTH ENDPOINTS
# ==========================================

@csrf_exempt
def auth_me(request):
    if not request.user.is_authenticated:
        return json_ok({"user": None, "unread_notifications": 0})
    unread_count = Notification.objects.filter(user=request.user, read_at__isnull=True).count()
    return json_ok({
        "user": format_user_payload(request.user),
        "unread_notifications": unread_count,
    })


@csrf_exempt
def auth_register(request):
    if request.method != "POST":
        return json_err("Method not allowed", status=405)
    data = parse_body(request)
    if "password" in data and "password1" not in data:
        data["password1"] = data["password"]
    if "password1" in data and "password2" not in data:
        data["password2"] = data["password1"]

    form = RegistrationForm(data)
    if form.is_valid():
        user = form.save()
        try:
            _send_verification(request, user)
        except Exception:
            pass
        login(request, user)
        return json_ok({"user": format_user_payload(user)})

    first_err = "Registration failed"
    errors_dict = form.errors.get_json_data()
    for field, err_list in errors_dict.items():
        if err_list and isinstance(err_list, list) and "message" in err_list[0]:
            first_err = err_list[0]["message"]
            break
    return json_err(first_err, status=400, details=errors_dict)


@csrf_exempt
def auth_login(request):
    if request.method != "POST":
        return json_err("Method not allowed", status=405)
    data = parse_body(request)
    form = EmailAuthenticationForm(request, data=data)
    if form.is_valid():
        user = form.get_user()
        login(request, user)
        return json_ok({"user": format_user_payload(user)})
    return json_err("Invalid email or password", details=form.errors.get_json_data())


@csrf_exempt
def auth_logout(request):
    logout(request)
    return json_ok({"logged_out": True})


@csrf_exempt
def auth_profile(request):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    if request.method == "POST":
        data = parse_body(request)
        user = request.user
        display_name = data.get("display_name", "").strip()
        if display_name:
            user.display_name = display_name[:80]
            user.save(update_fields=("display_name",))

        profile = user.profile
        if "timezone" in data:
            profile.timezone = str(data["timezone"])[:64]
        if "email_notifications" in data:
            profile.email_notifications = bool(data["email_notifications"])
        profile.save()
        return json_ok({"user": format_user_payload(user)})
    return json_ok({"user": format_user_payload(request.user)})


@csrf_exempt
def auth_verify_self(request):
    """Utility to quickly verify email for development/testing."""
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    user = request.user
    user.email_verified_at = database_now()
    user.save(update_fields=("email_verified_at",))
    return json_ok({"user": format_user_payload(user)})


# ==========================================
# DASHBOARD
# ==========================================

@csrf_exempt
def dashboard_stats(request):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)

    now = database_now()
    memberships = CapsuleMembership.objects.filter(user=request.user, withdrawn_at__isnull=True).select_related("capsule")
    all_capsules = [m.capsule for m in memberships]

    active_capsules = 0
    revealed_capsules = 0
    pending_submissions = 0

    for c in all_capsules:
        ph = RevealEngine.phase(c, now)
        if ph in (CapsulePhase.ACCEPTING, CapsulePhase.DRAFT, CapsulePhase.SEALED):
            active_capsules += 1
            if ph == CapsulePhase.ACCEPTING:
                mem = c.memberships.filter(user=request.user).first()
                if mem and not CapsuleContribution.objects.filter(membership=mem, state="submitted").exists():
                    pending_submissions += 1
        elif ph == CapsulePhase.REVEALED:
            revealed_capsules += 1

    unread_notifications = Notification.objects.filter(user=request.user, read_at__isnull=True).count()

    recent_capsules = [
        format_capsule_summary(c, request.user)
        for c in sorted(all_capsules, key=lambda x: x.created_at, reverse=True)[:5]
    ]

    return json_ok({
        "stats": {
            "total_capsules": len(all_capsules),
            "active_capsules": active_capsules,
            "revealed_capsules": revealed_capsules,
            "pending_submissions": pending_submissions,
            "unread_notifications": unread_notifications,
        },
        "recent_capsules": recent_capsules,
    })


# ==========================================
# CAPSULES ENDPOINTS
# ==========================================

@csrf_exempt
def capsules_list(request):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)

    memberships = CapsuleMembership.objects.filter(user=request.user).select_related("capsule", "capsule__creator")
    capsules = []
    for m in memberships:
        c = m.capsule
        capsules.append(format_capsule_summary(c, request.user))

    # sort by created_at desc
    capsules.sort(key=lambda x: x["created_at"], reverse=True)
    return json_ok({"capsules": capsules})


@csrf_exempt
def capsule_create_api(request):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    if request.method != "POST":
        return json_err("Method not allowed", status=405)

    data = parse_body(request)
    title = (data.get("title") or "").strip()
    if not title:
        return json_err("Title is required")

    description = (data.get("description") or "").strip()
    kind = data.get("kind") or "personal"
    if kind not in ("personal", "collective"):
        return json_err("Invalid capsule kind")

    now = database_now()
    deadline_str = data.get("contribution_deadline")
    unlock_str = data.get("unlock_at")

    if not deadline_str or not unlock_str:
        return json_err("Contribution deadline and unlock date are required")

    try:
        deadline = datetime.fromisoformat(deadline_str.replace("Z", "+00:00"))
        unlock_at = datetime.fromisoformat(unlock_str.replace("Z", "+00:00"))
    except Exception as e:
        return json_err("Invalid datetime format", details=str(e))

    if timezone.is_naive(deadline):
        deadline = timezone.make_aware(deadline)
    if timezone.is_naive(unlock_at):
        unlock_at = timezone.make_aware(unlock_at)

    if deadline <= now or unlock_at <= deadline:
        return json_err("Contribution deadline must be in the future, and unlock date must be after deadline.")

    try:
        capsule = create_capsule(
            creator=request.user,
            form_data={
                "title": title[:120],
                "description": description,
                "kind": kind,
                "display_timezone": data.get("display_timezone") or "UTC",
                "contribution_deadline": deadline,
                "unlock_at": unlock_at,
            },
        )
        # Auto-publish if requested
        if data.get("publish_now"):
            try:
                publish_capsule(capsule_id=capsule.pk, actor=request.user)
                capsule.refresh_from_db()
            except Exception:
                pass

        return json_ok({"capsule": format_capsule_summary(capsule, request.user)}, status=201)
    except Exception as exc:
        return json_err(str(exc))


@csrf_exempt
def capsule_detail_api(request, capsule_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)

    try:
        capsule = Capsule.objects.select_related("creator").get(pk=capsule_id)
    except (Capsule.DoesNotExist, ValueError):
        return json_err("Capsule not found", status=404)

    membership = CapsuleMembership.objects.filter(capsule=capsule, user=request.user).first()
    decision = RevealEngine.can_view_metadata(request.user, capsule, membership)
    if not decision.allowed:
        return json_err("Access denied to capsule metadata", status=403)

    summary = format_capsule_summary(capsule, request.user)

    # Permissions
    permissions = {
        "can_edit": RevealEngine.can_edit_capsule(request.user, capsule, membership).allowed,
        "can_invite": RevealEngine.can_invite(request.user, capsule, membership).allowed,
        "can_contribute": RevealEngine.can_edit_contribution(request.user, membership).allowed if membership else False,
        "can_view_reveal": RevealEngine.can_view_reveal(request.user, capsule, membership).allowed,
        "can_cancel": RevealEngine.can_edit_capsule(request.user, capsule, membership).allowed,
        "can_archive": summary["phase"] == CapsulePhase.REVEALED and membership and membership.is_active,
        "can_leave": membership and membership.role == "participant" and membership.is_active,
    }

    # Members list
    members_data = []
    for m in capsule.memberships.select_related("user"):
        has_sub = CapsuleContribution.objects.filter(membership=m, state="submitted").exists()
        members_data.append({
            "id": str(m.pk),
            "user_id": str(m.user.pk),
            "display_name": m.user.display_name,
            "email": m.user.email if request.user.is_staff or request.user.pk == capsule.creator_id else "",
            "role": m.role,
            "joined_at": m.joined_at.isoformat(),
            "is_active": m.is_active,
            "has_submitted": has_sub,
        })

    # Invitations list for creator
    invitations_data = []
    if request.user.pk == capsule.creator_id:
        for inv in capsule.invitations.all():
            invitations_data.append({
                "id": str(inv.pk),
                "invited_email": inv.invited_email,
                "status": inv.status,
                "delivery_state": inv.delivery_state,
                "created_at": inv.created_at.isoformat(),
                "expires_at": inv.expires_at.isoformat(),
                "is_expired": inv.is_expired,
            })

    return json_ok({
        "capsule": summary,
        "permissions": permissions,
        "members": members_data,
        "invitations": invitations_data,
    })


@csrf_exempt
def capsule_update_api(request, capsule_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    if request.method != "PATCH" and request.method != "POST":
        return json_err("Method not allowed", status=405)

    data = parse_body(request)
    try:
        capsule = Capsule.objects.get(pk=capsule_id)
        cleaned_data = {
            "title": data.get("title", capsule.title).strip(),
            "description": data.get("description", capsule.description).strip(),
            "contribution_deadline": datetime.fromisoformat(data["contribution_deadline"].replace("Z", "+00:00")) if "contribution_deadline" in data else capsule.contribution_deadline,
            "unlock_at": datetime.fromisoformat(data["unlock_at"].replace("Z", "+00:00")) if "unlock_at" in data else capsule.unlock_at,
        }
        if timezone.is_naive(cleaned_data["contribution_deadline"]):
            cleaned_data["contribution_deadline"] = timezone.make_aware(cleaned_data["contribution_deadline"])
        if timezone.is_naive(cleaned_data["unlock_at"]):
            cleaned_data["unlock_at"] = timezone.make_aware(cleaned_data["unlock_at"])

        updated = update_capsule_metadata(
            capsule_id=capsule_id,
            actor=request.user,
            cleaned_data=cleaned_data,
        )
        return json_ok({"capsule": format_capsule_summary(updated, request.user)})
    except Exception as e:
        return json_err(str(e))


@csrf_exempt
def capsule_publish_api(request, capsule_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    if request.method != "POST":
        return json_err("Method not allowed", status=405)
    try:
        updated = publish_capsule(capsule_id=capsule_id, actor=request.user)
        return json_ok({"capsule": format_capsule_summary(updated, request.user)})
    except Exception as e:
        return json_err(str(e))


@csrf_exempt
def capsule_cancel_api(request, capsule_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    if request.method != "POST":
        return json_err("Method not allowed", status=405)
    try:
        updated = cancel_capsule(capsule_id=capsule_id, actor=request.user)
        return json_ok({"capsule": format_capsule_summary(updated, request.user)})
    except Exception as e:
        return json_err(str(e))


@csrf_exempt
def capsule_archive_api(request, capsule_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    data = parse_body(request)
    archived = data.get("archived", True)
    try:
        membership = archive_capsule(capsule_id=capsule_id, actor=request.user, archived=archived)
        return json_ok({"is_archived": bool(membership.archived_at)})
    except Exception as e:
        return json_err(str(e))


@csrf_exempt
def capsule_leave_api(request, capsule_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    if request.method != "POST":
        return json_err("Method not allowed", status=405)
    try:
        withdraw_membership(capsule_id=capsule_id, actor=request.user)
        return json_ok({"left": True})
    except Exception as e:
        return json_err(str(e))


# ==========================================
# INVITATIONS ENDPOINTS
# ==========================================

@csrf_exempt
def capsule_invite_api(request, capsule_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    if request.method != "POST":
        return json_err("Method not allowed", status=405)

    data = parse_body(request)
    email = (data.get("email") or "").strip()
    if not email:
        return json_err("Recipient email is required")

    try:
        capsule = Capsule.objects.get(pk=capsule_id)
        invitation = create_invitation(capsule=capsule, actor=request.user, email=email, request=request)
        return json_ok({
            "invitation": {
                "id": str(invitation.pk),
                "invited_email": invitation.invited_email,
                "status": invitation.status,
                "expires_at": invitation.expires_at.isoformat(),
            }
        })
    except Exception as e:
        return json_err(str(e))


@csrf_exempt
def invitation_preview_api(request, token):
    invitation = CapsuleInvitation.objects.select_related("capsule", "inviter").filter(token_digest=_digest(token)).first()
    if not invitation:
        return json_err("Invitation not found or invalid", status=404)

    now = database_now()
    is_valid = invitation.status == CapsuleInvitation.Status.PENDING and now < invitation.expires_at

    return json_ok({
        "invitation": {
            "capsule_id": str(invitation.capsule_id),
            "capsule_title": invitation.capsule.title,
            "capsule_description": invitation.capsule.description,
            "inviter_name": invitation.inviter.display_name,
            "invited_email": invitation.invited_email,
            "status": invitation.status,
            "expires_at": invitation.expires_at.isoformat(),
            "contribution_deadline": invitation.capsule.contribution_deadline.isoformat(),
            "unlock_at": invitation.capsule.unlock_at.isoformat(),
            "is_valid": is_valid,
        }
    })


@csrf_exempt
def invitation_accept_api(request, token):
    if not request.user.is_authenticated:
        return json_err("Please sign in or create an account with the invited email first", status=401)
    try:
        membership = accept_invitation(raw_token=token, user=request.user)
        return json_ok({
            "accepted": True,
            "capsule_id": str(membership.capsule_id),
        })
    except Exception as e:
        return json_err(str(e))


@csrf_exempt
def invitation_decline_api(request, token):
    if not request.user.is_authenticated:
        return json_err("Sign in required", status=401)
    try:
        decline_invitation(raw_token=token, user=request.user)
        return json_ok({"declined": True})
    except Exception as e:
        return json_err(str(e))


@csrf_exempt
def invitation_revoke_api(request, invitation_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    try:
        revoke_invitation(invitation_id=invitation_id, actor=request.user)
        return json_ok({"revoked": True})
    except Exception as e:
        return json_err(str(e))


# ==========================================
# CONTRIBUTIONS & MEMORIES ENDPOINTS
# ==========================================

@csrf_exempt
def capsule_contribution_api(request, capsule_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)

    try:
        capsule = Capsule.objects.get(pk=capsule_id)
        membership = CapsuleMembership.objects.filter(capsule=capsule, user=request.user, withdrawn_at__isnull=True).first()
        if not membership:
            return json_err("You are not an active member of this capsule", status=403)
    except Exception:
        return json_err("Capsule not found", status=404)

    contribution, _ = CapsuleContribution.objects.get_or_create(membership=membership)

    if request.method == "GET":
        attachments = [
            {
                "id": str(a.pk),
                "original_name": a.original_name,
                "detected_mime_type": a.detected_mime_type,
                "byte_size": a.byte_size,
                "created_at": a.created_at.isoformat(),
                "download_url": f"/api/attachments/{a.pk}/download/",
            }
            for a in contribution.attachments.filter(deleted_at__isnull=True)
        ]
        predictions = [
            {
                "id": str(p.pk),
                "statement": p.statement,
                "category": p.category,
                "expected_by_date": p.expected_by_date.isoformat() if p.expected_by_date else None,
                "created_at": p.created_at.isoformat(),
            }
            for p in contribution.predictions.all()
        ]

        now = database_now()
        can_edit = RevealEngine.can_edit_contribution(request.user, membership, now).allowed

        return json_ok({
            "contribution": {
                "id": str(contribution.pk),
                "letter_text": contribution.letter_text,
                "group_message": contribution.group_message,
                "state": contribution.state,
                "submitted_at": contribution.submitted_at.isoformat() if contribution.submitted_at else None,
                "can_edit": can_edit,
                "attachments": attachments,
                "predictions": predictions,
            }
        })

    elif request.method == "POST":
        now = database_now()
        decision = RevealEngine.can_edit_contribution(request.user, membership, now)
        if not decision.allowed:
            return json_err("Contributions are sealed and cannot be modified", status=403)

        data = parse_body(request)
        letter_text = data.get("letter_text", "").strip()
        group_message = data.get("group_message", "").strip()
        intent = data.get("intent", "draft")  # "draft" or "submit"

        contribution.letter_text = letter_text
        contribution.group_message = group_message

        if intent == "submit":
            has_preds = contribution.predictions.exists()
            has_attach = contribution.attachments.filter(deleted_at__isnull=True).exists()
            if not (letter_text or group_message or has_preds or has_attach):
                return json_err("Please add a personal letter, group message, prediction, or attachment before sealing.")
            contribution.state = CapsuleContribution.State.SUBMITTED
            if not contribution.submitted_at:
                contribution.submitted_at = now
        else:
            contribution.state = CapsuleContribution.State.DRAFT
            contribution.submitted_at = None

        contribution.save()
        return json_ok({
            "contribution": {
                "id": str(contribution.pk),
                "letter_text": contribution.letter_text,
                "group_message": contribution.group_message,
                "state": contribution.state,
                "submitted_at": contribution.submitted_at.isoformat() if contribution.submitted_at else None,
            }
        })


@csrf_exempt
def attachment_upload_api(request, capsule_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    if request.method != "POST":
        return json_err("Method not allowed", status=405)

    try:
        capsule = Capsule.objects.get(pk=capsule_id)
        membership = CapsuleMembership.objects.filter(capsule=capsule, user=request.user, withdrawn_at__isnull=True).first()
        if not membership:
            return json_err("Access denied", status=403)
    except Exception:
        return json_err("Capsule not found", status=404)

    now = database_now()
    if not RevealEngine.can_edit_contribution(request.user, membership, now).allowed:
        return json_err("Capsule contributions are sealed", status=403)

    upload = request.FILES.get("file")
    if not upload:
        return json_err("No file uploaded")

    contribution, _ = CapsuleContribution.objects.get_or_create(membership=membership)
    if contribution.attachments.filter(deleted_at__isnull=True).count() >= settings.MAX_ATTACHMENTS_PER_CONTRIBUTION:
        return json_err("Maximum 8 attachments allowed per contribution")

    try:
        safe_name, ext, mime, digest = validate_upload(upload)
        storage_key = save_private_upload(upload, ext)
        attachment = CapsuleAttachment.objects.create(
            contribution=contribution,
            storage_key=storage_key,
            original_name=safe_name,
            detected_mime_type=mime,
            byte_size=upload.size,
            sha256=digest,
            scan_state=CapsuleAttachment.ScanState.CLEAN,
        )
        return json_ok({
            "attachment": {
                "id": str(attachment.pk),
                "original_name": attachment.original_name,
                "detected_mime_type": attachment.detected_mime_type,
                "byte_size": attachment.byte_size,
                "created_at": attachment.created_at.isoformat(),
                "download_url": f"/api/attachments/{attachment.pk}/download/",
            }
        }, status=201)
    except Exception as e:
        return json_err(str(e))


@csrf_exempt
def attachment_delete_api(request, attachment_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    if request.method != "DELETE" and request.method != "POST":
        return json_err("Method not allowed", status=405)

    try:
        attachment = CapsuleAttachment.objects.select_related("contribution__membership").get(pk=attachment_id)
        membership = attachment.contribution.membership
        if membership.user_id != request.user.pk:
            return json_err("Access denied", status=403)
        now = database_now()
        if not RevealEngine.can_edit_contribution(request.user, membership, now).allowed:
            return json_err("Attachments cannot be removed after sealing", status=403)
        
        storage_key = attachment.storage_key
        attachment.delete()
        try:
            private_storage().delete(storage_key)
        except Exception:
            pass
        return json_ok({"deleted": True})
    except Exception as e:
        return json_err(str(e))


def attachment_download_api(request, attachment_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    try:
        attachment = CapsuleAttachment.objects.select_related("contribution__membership__capsule").get(pk=attachment_id)
    except Exception:
        return json_err("Attachment not found", status=404)

    if not can_access_attachment(request.user, attachment):
        return json_err("File access denied (sealed or not authorized)", status=403)

    storage = private_storage()
    if not storage.exists(attachment.storage_key):
        return json_err("File missing from storage", status=404)

    fh = storage.open(attachment.storage_key, "rb")
    response = FileResponse(fh, content_type=attachment.detected_mime_type)
    response["Content-Disposition"] = f'inline; filename="{attachment.original_name}"'
    return response


@csrf_exempt
def prediction_create_api(request, capsule_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    if request.method != "POST":
        return json_err("Method not allowed", status=405)

    try:
        capsule = Capsule.objects.get(pk=capsule_id)
        membership = CapsuleMembership.objects.filter(capsule=capsule, user=request.user, withdrawn_at__isnull=True).first()
        if not membership:
            return json_err("Access denied", status=403)
    except Exception:
        return json_err("Capsule not found", status=404)

    now = database_now()
    if not RevealEngine.can_edit_contribution(request.user, membership, now).allowed:
        return json_err("Predictions cannot be added to sealed capsules", status=403)

    contribution, _ = CapsuleContribution.objects.get_or_create(membership=membership)
    if contribution.predictions.count() >= settings.MAX_PREDICTIONS_PER_CONTRIBUTION:
        return json_err("Maximum 12 predictions allowed")

    data = parse_body(request)
    statement = (data.get("statement") or "").strip()
    if not statement:
        return json_err("Prediction statement is required")

    category = data.get("category") or "other"
    expected_by_date = data.get("expected_by_date") or None

    prediction = Prediction.objects.create(
        contribution=contribution,
        statement=statement,
        category=category,
        expected_by_date=expected_by_date,
    )
    return json_ok({
        "prediction": {
            "id": str(prediction.pk),
            "statement": prediction.statement,
            "category": prediction.category,
            "expected_by_date": prediction.expected_by_date.isoformat() if prediction.expected_by_date else None,
            "created_at": prediction.created_at.isoformat(),
        }
    }, status=201)


@csrf_exempt
def prediction_delete_api(request, prediction_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    if request.method != "DELETE" and request.method != "POST":
        return json_err("Method not allowed", status=405)

    try:
        prediction = Prediction.objects.select_related("contribution__membership").get(pk=prediction_id)
        membership = prediction.contribution.membership
        if membership.user_id != request.user.pk:
            return json_err("Access denied", status=403)
        now = database_now()
        if not RevealEngine.can_edit_contribution(request.user, membership, now).allowed:
            return json_err("Predictions cannot be deleted after sealing", status=403)
        prediction.delete()
        return json_ok({"deleted": True})
    except Exception as e:
        return json_err(str(e))


@csrf_exempt
def capsule_reveal_api(request, capsule_id):
    """Returns revealed vault content for all participants once unlocked."""
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)

    try:
        capsule = Capsule.objects.select_related("creator").get(pk=capsule_id)
    except Exception:
        return json_err("Capsule not found", status=404)

    membership = CapsuleMembership.objects.filter(capsule=capsule, user=request.user).first()
    decision = RevealEngine.can_view_reveal(request.user, capsule, membership)
    if not decision.allowed:
        return json_err("This capsule has not yet unlocked, or you are not a member.", status=403)

    # Get all eligible contributions
    eligible_memberships = RevealEngine.eligible_contributions(capsule)

    contributions_data = []
    for mem in eligible_memberships:
        contrib = getattr(mem, "contribution", None)
        if not contrib:
            continue

        attachments = [
            {
                "id": str(a.pk),
                "original_name": a.original_name,
                "detected_mime_type": a.detected_mime_type,
                "byte_size": a.byte_size,
                "download_url": f"/api/attachments/{a.pk}/download/",
            }
            for a in contrib.attachments.filter(deleted_at__isnull=True, scan_state="clean")
        ]

        predictions = []
        for p in contrib.predictions.all():
            reflections = [
                {
                    "id": str(r.pk),
                    "author": r.membership.user.display_name,
                    "outcome": r.outcome,
                    "body": r.body,
                    "created_at": r.created_at.isoformat(),
                }
                for r in p.reflections.all()
            ]
            predictions.append({
                "id": str(p.pk),
                "statement": p.statement,
                "category": p.category,
                "expected_by_date": p.expected_by_date.isoformat() if p.expected_by_date else None,
                "reflections": reflections,
            })

        contributions_data.append({
            "author": {
                "id": str(mem.user.pk),
                "display_name": mem.user.display_name,
                "role": mem.role,
            },
            "letter_text": contrib.letter_text,
            "group_message": contrib.group_message,
            "submitted_at": contrib.submitted_at.isoformat() if contrib.submitted_at else None,
            "attachments": attachments,
            "predictions": predictions,
        })

    # General reflections on capsule
    capsule_reflections = [
        {
            "id": str(r.pk),
            "author": r.membership.user.display_name,
            "body": r.body,
            "created_at": r.created_at.isoformat(),
        }
        for r in Reflection.objects.filter(membership__capsule=capsule, prediction__isnull=True).select_related("membership__user")
    ]

    return json_ok({
        "revealed": True,
        "capsule": format_capsule_summary(capsule, request.user),
        "contributions": contributions_data,
        "reflections": capsule_reflections,
    })


@csrf_exempt
def reflection_create_api(request, capsule_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    if request.method != "POST":
        return json_err("Method not allowed", status=405)

    try:
        capsule = Capsule.objects.get(pk=capsule_id)
        membership = CapsuleMembership.objects.filter(capsule=capsule, user=request.user, withdrawn_at__isnull=True).first()
        if not membership:
            return json_err("Access denied", status=403)
    except Exception:
        return json_err("Capsule not found", status=404)

    decision = RevealEngine.can_view_reveal(request.user, capsule, membership)
    if not decision.allowed:
        return json_err("Reflections can only be written after the reveal date.", status=403)

    data = parse_body(request)
    body = (data.get("body") or "").strip()
    if not body:
        return json_err("Reflection text is required")

    prediction_id = data.get("prediction_id")
    prediction = None
    if prediction_id:
        try:
            prediction = Prediction.objects.get(pk=prediction_id, contribution__membership=membership)
        except Prediction.DoesNotExist:
            return json_err("Prediction not found or does not belong to you", status=404)

    outcome = data.get("outcome", "")
    reflection, _ = Reflection.objects.get_or_create(
        membership=membership,
        prediction=prediction,
        defaults={"body": body, "outcome": outcome},
    )
    reflection.body = body
    if prediction:
        reflection.outcome = outcome
    reflection.save()

    return json_ok({
        "reflection": {
            "id": str(reflection.pk),
            "body": reflection.body,
            "outcome": reflection.outcome,
            "created_at": reflection.created_at.isoformat(),
        }
    }, status=201)


# ==========================================
# PREDICTIONS & TIMELINE
# ==========================================

@csrf_exempt
def predictions_list_api(request):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)

    preds = Prediction.objects.filter(
        contribution__membership__user=request.user
    ).select_related("contribution__membership__capsule").prefetch_related("reflections")

    results = []
    for p in preds:
        cap = p.contribution.membership.capsule
        reflections = [
            {"id": str(r.pk), "outcome": r.outcome, "body": r.body, "created_at": r.created_at.isoformat()}
            for r in p.reflections.all()
        ]
        results.append({
            "id": str(p.pk),
            "statement": p.statement,
            "category": p.category,
            "expected_by_date": p.expected_by_date.isoformat() if p.expected_by_date else None,
            "capsule_id": str(cap.pk),
            "capsule_title": cap.title,
            "capsule_phase": RevealEngine.phase(cap),
            "reflections": reflections,
        })

    return json_ok({"predictions": results})


@csrf_exempt
def timeline_api(request):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)

    now = database_now()
    memberships = CapsuleMembership.objects.filter(
        user=request.user,
        withdrawn_at__isnull=True,
    ).select_related("capsule")

    items = []
    for m in memberships:
        c = m.capsule
        phase = RevealEngine.phase(c, now)
        items.append({
            "type": "capsule_event",
            "capsule_id": str(c.pk),
            "title": c.title,
            "kind": c.kind,
            "date": c.created_at.isoformat(),
            "event": "Joined Capsule",
            "phase": phase,
        })
        if phase == CapsulePhase.REVEALED:
            items.append({
                "type": "capsule_revealed",
                "capsule_id": str(c.pk),
                "title": c.title,
                "kind": c.kind,
                "date": c.unlock_at.isoformat(),
                "event": "Capsule Revealed",
                "phase": phase,
            })

    items.sort(key=lambda x: x["date"], reverse=True)
    return json_ok({"timeline": items})


# ==========================================
# NOTIFICATIONS
# ==========================================

@csrf_exempt
def notifications_list_api(request):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)

    notifications = Notification.objects.filter(user=request.user).select_related("capsule")[:50]
    data = [
        {
            "id": str(n.pk),
            "kind": n.kind,
            "message": n.message,
            "capsule_id": str(n.capsule_id) if n.capsule_id else None,
            "created_at": n.created_at.isoformat(),
            "read": n.read_at is not None,
        }
        for n in notifications
    ]
    return json_ok({"notifications": data})


@csrf_exempt
def notification_read_api(request, notification_id):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    Notification.objects.filter(pk=notification_id, user=request.user).update(read_at=database_now())
    return json_ok({"read": True})


@csrf_exempt
def notifications_read_all_api(request):
    if not request.user.is_authenticated:
        return json_err("Authentication required", status=401)
    Notification.objects.filter(user=request.user, read_at__isnull=True).update(read_at=database_now())
    return json_ok({"all_read": True})
