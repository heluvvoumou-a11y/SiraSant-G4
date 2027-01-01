from django.contrib import admin

from .models import (
    ClotureCaisse,
    Paiement,
    Prestation,
    SequenceRecu,
    SequenceTicket,
    Ticket,
)


@admin.register(Prestation)
class PrestationAdmin(admin.ModelAdmin):
    list_display = ("code", "libelle", "service", "tarif", "actif")
    list_filter = ("actif", "service")
    search_fields = ("code", "libelle")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        "numero_ticket",
        "patient",
        "visite",
        "prestation",
        "montant",
        "statut",
        "date_creation",
    )
    list_filter = ("statut", "prestation")
    search_fields = (
        "numero_ticket",
        "patient__numero_dossier",
        "patient__nom",
        "patient__prenom",
    )
    readonly_fields = ("numero_ticket", "montant", "date_creation")


@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    list_display = (
        "reference_recu",
        "ticket",
        "mode_paiement",
        "statut_transaction",
        "montant_paye",
        "caissier",
        "date_paiement",
    )
    list_filter = (
        "mode_paiement",
        "statut_transaction",
        "date_paiement",
    )
    search_fields = (
        "reference_recu",
        "ticket__numero_ticket",
        "ticket__patient__numero_dossier",
    )
    readonly_fields = ("reference_recu",)


@admin.register(SequenceTicket)
class SequenceTicketAdmin(admin.ModelAdmin):
    list_display = ("prefixe", "annee", "dernier_numero")


@admin.register(SequenceRecu)
class SequenceRecuAdmin(admin.ModelAdmin):
    list_display = ("prefixe", "annee", "dernier_numero")

@admin.register(ClotureCaisse)
class ClotureCaisseAdmin(admin.ModelAdmin):
    list_display = (
        "date_cloture",
        "caissier",
        "total_attendu",
        "montant_declare",
        "ecart",
        "date_enregistrement",
    )
    list_filter = ("date_cloture", "caissier")
    search_fields = ("caissier__username", "motif_ecart")
    readonly_fields = (
        "caissier",
        "date_cloture",
        "total_attendu",
        "montant_declare",
        "ecart",
        "motif_ecart",
        "date_enregistrement",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False