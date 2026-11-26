from django.urls import path
from . import views

app_name = "api"

urlpatterns = [
    # Auth
    path("auth/me/", views.auth_me, name="auth_me"),
    path("auth/register/", views.auth_register, name="auth_register"),
    path("auth/login/", views.auth_login, name="auth_login"),
    path("auth/logout/", views.auth_logout, name="auth_logout"),
    path("auth/profile/", views.auth_profile, name="auth_profile"),
    path("auth/verify-self/", views.auth_verify_self, name="auth_verify_self"),

    # Dashboard
    path("dashboard/", views.dashboard_stats, name="dashboard_stats"),

    # Capsules
    path("capsules/", views.capsules_list, name="capsules_list"),
    path("capsules/create/", views.capsule_create_api, name="capsule_create"),
    path("capsules/<uuid:capsule_id>/", views.capsule_detail_api, name="capsule_detail"),
    path("capsules/<uuid:capsule_id>/update/", views.capsule_update_api, name="capsule_update"),
    path("capsules/<uuid:capsule_id>/publish/", views.capsule_publish_api, name="capsule_publish"),
    path("capsules/<uuid:capsule_id>/cancel/", views.capsule_cancel_api, name="capsule_cancel"),
    path("capsules/<uuid:capsule_id>/archive/", views.capsule_archive_api, name="capsule_archive"),
    path("capsules/<uuid:capsule_id>/leave/", views.capsule_leave_api, name="capsule_leave"),

    # Invitations
    path("capsules/<uuid:capsule_id>/invite/", views.capsule_invite_api, name="capsule_invite"),
    path("invitations/<str:token>/preview/", views.invitation_preview_api, name="invitation_preview"),
    path("invitations/<str:token>/accept/", views.invitation_accept_api, name="invitation_accept"),
    path("invitations/<str:token>/decline/", views.invitation_decline_api, name="invitation_decline"),
    path("invitations/<uuid:invitation_id>/revoke/", views.invitation_revoke_api, name="invitation_revoke"),

    # Contributions & Memories
    path("capsules/<uuid:capsule_id>/contribution/", views.capsule_contribution_api, name="capsule_contribution"),
    path("capsules/<uuid:capsule_id>/attachments/", views.attachment_upload_api, name="attachment_upload"),
    path("attachments/<uuid:attachment_id>/delete/", views.attachment_delete_api, name="attachment_delete"),
    path("attachments/<uuid:attachment_id>/download/", views.attachment_download_api, name="attachment_download"),
    path("capsules/<uuid:capsule_id>/predictions/", views.prediction_create_api, name="prediction_create"),
    path("predictions/<uuid:prediction_id>/delete/", views.prediction_delete_api, name="prediction_delete"),
    path("capsules/<uuid:capsule_id>/reveal/", views.capsule_reveal_api, name="capsule_reveal"),
    path("capsules/<uuid:capsule_id>/reflections/", views.reflection_create_api, name="reflection_create"),

    # Queries
    path("predictions/", views.predictions_list_api, name="predictions_list"),
    path("timeline/", views.timeline_api, name="timeline"),

    # Notifications
    path("notifications/", views.notifications_list_api, name="notifications_list"),
    path("notifications/<uuid:notification_id>/read/", views.notification_read_api, name="notification_read"),
    path("notifications/read-all/", views.notifications_read_all_api, name="notifications_read_all"),
]
