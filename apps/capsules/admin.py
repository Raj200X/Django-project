from django.contrib import admin

from .models import Capsule, CapsuleMembership


@admin.register(Capsule)
class CapsuleAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "creator", "published_at", "contribution_deadline", "unlock_at", "cancelled_at")
    search_fields = ("title", "creator__email")
    readonly_fields = ("id", "creator", "kind", "title", "description", "cover_key", "display_timezone", "created_at", "published_at", "contribution_deadline", "unlock_at", "cancelled_at", "cancellation_reason_code")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return super().has_view_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CapsuleMembership)
class CapsuleMembershipAdmin(admin.ModelAdmin):
    list_display = ("capsule", "user", "role", "joined_at", "withdrawn_at", "archived_at")
    search_fields = ("capsule__title", "user__email")
    readonly_fields = ("id", "capsule", "user", "role", "joined_at", "withdrawn_at", "archived_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return super().has_view_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return False
