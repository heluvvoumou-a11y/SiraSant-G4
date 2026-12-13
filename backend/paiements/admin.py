from django.contrib import admin
from .models import (
    Paiement,
    Prestation,
    SequenceRecu,
    SequenceTicket,
    SequenceTransactionMobileMoney,
    Ticket,
)


@admin.register(Prestation)
class PrestationAdmin(admin.ModelAdmin):
    list_display = ("code", "libelle", "service", "tarif", "actif")
    list_filter = ("actif", "service")
    search_fields = ("code", "libelle")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("numero_ticket", "patient", "visite", "prestation", "montant", "statut", "date_creation")
    list_filter = ("statut", "prestation")
    search_fields = ("numero_ticket", "patient__numero_dossier", "patient__nom", "patient__prenom")
    readonly_fields = ("numero_ticket", "montant", "date_creation")


@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    list_display = (
        "reference_recu",
        "reference_transaction",
        "ticket",
        "mode_paiement",
        "operateur_mobile_money",
        "statut_transaction",
        "montant_paye",
        "caissier",
        "date_paiement",
    )
    list_filter = ("mode_paiement", "operateur_mobile_money", "statut_transaction", "date_paiement")
    search_fields = (
        "reference_recu",
        "reference_transaction",
        "telephone_payeur",
        "ticket__numero_ticket",
        "ticket__patient__numero_dossier",
    )
    readonly_fields = ("reference_recu", "reference_transaction")


@admin.register(SequenceTicket)
class SequenceTicketAdmin(admin.ModelAdmin):
    list_display = ("prefixe", "annee", "dernier_numero")


@admin.register(SequenceRecu)
class SequenceRecuAdmin(admin.ModelAdmin):
    list_display = ("prefixe", "annee", "dernier_numero")


@admin.register(SequenceTransactionMobileMoney)
class SequenceTransactionMobileMoneyAdmin(admin.ModelAdmin):
    list_display = ("prefixe", "annee", "dernier_numero")