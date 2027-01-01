from django.urls import path

from . import views


app_name = "paiements"

urlpatterns = [
    path(
        "tickets/",
        views.liste_tickets_view,
        name="liste_tickets",
    ),
    path(
        "tickets/nouveau/",
        views.creer_ticket_view,
        name="creer_ticket",
    ),
    path(
        "visites/<int:visite_id>/ticket/",
        views.creer_ticket_view,
        name="creer_ticket_visite",
    ),
    path(
        "tickets/<int:ticket_id>/",
        views.detail_ticket_view,
        name="detail_ticket",
    ),
    path(
        "tickets/<int:ticket_id>/payer-especes/",
        views.payer_ticket_especes_view,
        name="payer_ticket_especes",
    ),
    path(
        "visites/<int:visite_id>/autoriser-urgence/",
        views.autoriser_paiement_differe_urgence_view,
        name="autoriser_paiement_differe_urgence",
    ),
    path(
        "recus/<int:paiement_id>/",
        views.detail_recu_view,
        name="detail_recu",
    ),
    path(
        "caisse/cloture/",
        views.cloture_journaliere_caisse_view,
        name="cloture_journaliere_caisse",
    ),
    path(
        "caisse/clotures/",
        views.historique_clotures_caisse_view,
        name="historique_clotures_caisse",
    ),
    path(
        "caisse/rapport-mensuel/",
        views.rapport_mensuel_caisse_view,
        name="rapport_mensuel_caisse",
    ),
]