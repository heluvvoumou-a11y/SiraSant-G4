from django.urls import path
from . import views

urlpatterns = [
    path("comptes/nouveau/", views.creer_compte_view, name="creer_compte"),
    path(
        "comptes/<int:user_id>/role/",
        views.modifier_role_view,
        name="modifier_role",
    ),
    path("connexion/", views.connexion_view, name="login"),
    path("deconnexion/", views.deconnexion_view, name="logout"),
    path("journal/", views.journal_consultation_view, name="journal_consultation"),
]