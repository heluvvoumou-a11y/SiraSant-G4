from django.urls import path
from . import views

app_name = "paiements"

urlpatterns = [
    path("tickets/", views.liste_tickets_view, name="liste_tickets"),
    path("tickets/nouveau/", views.creer_ticket_view, name="creer_ticket"),
    path("visites/<int:visite_id>/ticket/", views.creer_ticket_view, name="creer_ticket_visite"),
    path("tickets/<int:ticket_id>/", views.detail_ticket_view, name="detail_ticket"),
    path("tickets/<int:ticket_id>/payer-especes/", views.payer_ticket_especes_view, name="payer_ticket_especes"),
    path(
        "tickets/<int:ticket_id>/payer-mobile-money/",
        views.payer_ticket_mobile_money_view,
        name="payer_ticket_mobile_money",
    ),
    path("recus/<int:paiement_id>/", views.detail_recu_view, name="detail_recu"),
]