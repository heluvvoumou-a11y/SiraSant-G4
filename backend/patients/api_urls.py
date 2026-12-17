from django.urls import path
from . import api_views

urlpatterns = [
    path("", api_views.api_patients_view, name="api_patients"),
]