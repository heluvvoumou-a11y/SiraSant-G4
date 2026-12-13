from django.urls import path
from . import views

app_name = "paiements"

urlpatterns = [
    path("tickets/", views.liste_tickets_view, name="liste_tickets"),
    path("tickets/nouveau/", views.creer_ticket_view, name="creer_ticket"),
    path("visites/<int:visite_id>/ticket/", views.creer_ticket_view, name="creer_ticket_visite"),
    path("tickets/<int:ticket_id>/", views.detail_ticket_view, name="detail_ticket"),
]