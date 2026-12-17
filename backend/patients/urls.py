from django.urls import path
from . import views

app_name = "patients"

urlpatterns = [
    path("", views.liste_patients_view, name="liste_patients"),
    path("nouveau/", views.creer_patient_view, name="creer_patient"),

    path("<int:patient_id>/", views.detail_patient_view, name="detail_patient"),

    path(
        "<int:patient_id>/visites/nouvelle/",
        views.creer_visite_view,
        name="creer_visite",
    ),

    path(
        "<int:patient_id>/cpn/programmer/",
        views.programmer_cpn_view,
        name="programmer_cpn",
    ),
    path(
        "<int:patient_id>/cpn/<int:cpn_id>/suivi/",
        views.suivi_cpn_view,
        name="suivi_cpn",
    ),

    path(
        "<int:patient_id>/consultations/nouvelle/",
        views.creer_consultation_view,
        name="creer_consultation",
    ),
    path(
        "<int:patient_id>/consultations/<int:consultation_id>/modifier/",
        views.modifier_consultation_view,
        name="modifier_consultation",
    ),
    path(
        "<int:patient_id>/consultations/<int:consultation_id>/valider/",
        views.valider_consultation_view,
        name="valider_consultation",
    ),
    path(
        "<int:patient_id>/consultations/<int:consultation_id>/avenant/",
        views.creer_avenant_consultation_view,
        name="creer_avenant_consultation",
    ),
]