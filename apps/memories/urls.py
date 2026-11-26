from django.urls import path

from .views import attachment_download, contribution, general_reflection, prediction_list, prediction_reflection, timeline

app_name = "memories"

urlpatterns = [
    path("capsules/<uuid:capsule_id>/contribution/", contribution, name="contribution"),
    path("capsules/<uuid:capsule_id>/reflections/new/", general_reflection, name="general_reflection"),
    path("attachments/<uuid:attachment_id>/download/", attachment_download, name="attachment_download"),
    path("predictions/", prediction_list, name="predictions"),
    path("predictions/<uuid:prediction_id>/reflection/", prediction_reflection, name="prediction_reflection"),
    path("timeline/", timeline, name="timeline"),
]
