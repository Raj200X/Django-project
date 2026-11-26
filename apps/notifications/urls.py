from django.urls import path

from .views import mark_all_read, mark_read, notification_list

app_name = "notifications"

urlpatterns = [
    path("notifications/", notification_list, name="list"),
    path("notifications/read-all/", mark_all_read, name="read_all"),
    path("notifications/<uuid:notification_id>/read/", mark_read, name="read"),
]
