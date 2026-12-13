from django.contrib import admin
from .models import Prestation, SequenceTicket, Ticket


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


@admin.register(SequenceTicket)
class SequenceTicketAdmin(admin.ModelAdmin):
    list_display = ("prefixe", "annee", "dernier_numero")