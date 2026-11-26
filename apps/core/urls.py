from django.urls import path

from .views import about, dashboard, landing, react_app, staff_dashboard

app_name = "core"

urlpatterns = [
    path("", react_app, name="landing"),
    path("app/", react_app, name="react_app"),
    path("classic/", landing, name="classic_landing"),
    path("dashboard/", dashboard, name="dashboard"),
    path("about/", about, name="about"),
    path("staff/", staff_dashboard, name="staff_dashboard"),
]
