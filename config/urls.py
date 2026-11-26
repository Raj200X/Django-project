from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from django.views.generic.base import RedirectView
from django.views.static import serve

admin.site.site_header = "TimeCapsule operations"
admin.site.site_title = "TimeCapsule admin"
admin.site.index_title = "Operational metadata"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("favicon.svg", serve, {"document_root": settings.BASE_DIR / "static", "path": "favicon.svg"}),
    path("favicon.ico", RedirectView.as_view(url="/favicon.svg", permanent=True)),
    path("api/", include("apps.api.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("capsules/", include("apps.capsules.urls")),
    path("invitations/", include("apps.invitations.urls")),
    path("", include("apps.core.urls")),
    path("", include("apps.memories.urls")),
    path("", include("apps.notifications.urls")),
]

if settings.DEBUG and (settings.BASE_DIR / "frontend" / "dist" / "assets").exists():
    urlpatterns += [
        path("assets/<path:path>", serve, {"document_root": settings.BASE_DIR / "frontend" / "dist" / "assets"}),
    ]
