from django.urls import path

from apps.invitations.views import invite, resend, revoke

from .views import (
    capsule_archive, capsule_cancel, capsule_create, capsule_detail, capsule_edit,
    capsule_leave, capsule_list, capsule_publish, capsule_unarchive,
)

app_name = "capsules"

urlpatterns = [
    path("", capsule_list, name="list"),
    path("new/", capsule_create, name="create"),
    path("<uuid:capsule_id>/", capsule_detail, name="detail"),
    path("<uuid:capsule_id>/edit/", capsule_edit, name="edit"),
    path("<uuid:capsule_id>/publish/", capsule_publish, name="publish"),
    path("<uuid:capsule_id>/cancel/", capsule_cancel, name="cancel"),
    path("<uuid:capsule_id>/archive/", capsule_archive, name="archive"),
    path("<uuid:capsule_id>/unarchive/", capsule_unarchive, name="unarchive"),
    path("<uuid:capsule_id>/leave/", capsule_leave, name="leave"),
    path("<uuid:capsule_id>/invitations/", invite, name="invite"),
    path("invitations/<uuid:invitation_id>/revoke/", revoke, name="revoke_invitation"),
    path("invitations/<uuid:invitation_id>/resend/", resend, name="resend_invitation"),
]
