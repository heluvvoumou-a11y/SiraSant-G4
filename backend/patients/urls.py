from django.urls import path
from . import views

app_name = "patients"

urlpatterns = [
    path("nouveau/", views.creer_patient_view, name="creer_patient"),
    path("<int:patient_id>/", views.detail_patient_view, name="detail_patient"),
]