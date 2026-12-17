from django.urls import path

from . import api_views

urlpatterns = [
    path(
        "tickets/",
        api_views.api_tickets_view,
        name="api_tickets",
    ),
    path(
        "options/",
        api_views.api_options_paiement_view,
        name="api_options_paiement",
    ),
    path(
        "tickets/<int:ticket_id>/payer/",
        api_views.api_payer_ticket_view,
        name="api_payer_ticket",
    ),
]