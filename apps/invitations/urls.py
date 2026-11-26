from django.urls import path

from .views import invitation_accept, invitation_decline, invitation_preview

app_name = "invitations"

urlpatterns = [
    path("<str:token>/", invitation_preview, name="preview"),
    path("<str:token>/accept/", invitation_accept, name="accept"),
    path("<str:token>/decline/", invitation_decline, name="decline"),
]
