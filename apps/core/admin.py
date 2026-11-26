from django.contrib import admin

from .models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("event_type", "capsule", "actor", "occurred_at")
    list_filter = ("event_type",)
    readonly_fields = ("capsule", "actor", "event_type", "object_id", "occurred_at", "metadata")
    search_fields = ("capsule__title", "actor__email")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
