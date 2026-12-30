from django.urls import path

from . import api

urlpatterns = [
    path("connexion/", api.connexion),
    path("patients/", api.patients),
    path("patients/<int:patient_id>/", api.detail),
    path("patients/<int:patient_id>/visites/", api.creer_visite),
]
