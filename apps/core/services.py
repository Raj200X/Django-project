from apps.core.models import ActivityLog


ALLOWED_ACTIVITY_TYPES = {
    "capsule_created", "capsule_published", "capsule_canceled", "invitation_sent",
    "invitation_accepted", "invitation_declined", "contribution_saved",
    "contribution_submitted", "member_withdrew", "reflection_added", "reveal_available",
}


def record_activity(event_type, *, capsule=None, actor=None, object_id=None, metadata=None):
    if event_type not in ALLOWED_ACTIVITY_TYPES:
        raise ValueError("Unsupported activity event")
    safe_metadata = {}
    for key, value in (metadata or {}).items():
        if key in {"role", "kind", "count", "status", "reason_code"} and isinstance(value, (str, int, bool)):
            safe_metadata[key] = value
    return ActivityLog.objects.create(
        capsule=capsule, actor=actor, event_type=event_type,
        object_id=object_id, metadata=safe_metadata,
    )
