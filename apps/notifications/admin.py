from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "kind", "capsule", "created_at", "read_at", "email_state")
    search_fields = ("user__email", "capsule__title")
    readonly_fields = ("user", "kind", "capsule", "dedupe_key", "message", "created_at", "read_at", "email_state")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return super().has_view_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return False
