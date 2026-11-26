from django.contrib import admin

from .models import CapsuleInvitation


@admin.register(CapsuleInvitation)
class CapsuleInvitationAdmin(admin.ModelAdmin):
    list_display = ("capsule", "invited_email", "inviter", "status", "delivery_state", "created_at", "expires_at")
    list_filter = ("status",)
    search_fields = ("capsule__title", "invited_email")
    exclude = ("token_digest",)
    readonly_fields = ("capsule", "inviter", "invited_email", "invited_user", "status", "delivery_state", "created_at", "expires_at", "accepted_at", "revoked_at", "declined_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return super().has_view_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return False
