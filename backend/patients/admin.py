from django.contrib import admin
from .models import Patient, SequenceDossier


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = (
        "numero_dossier",
        "nom",
        "prenom",
        "sexe",
        "telephone",
        "cree_par",
        "date_creation",
    )
    list_filter = ("sexe", "date_creation")
    search_fields = ("numero_dossier", "nom", "prenom", "telephone")
    readonly_fields = ("numero_dossier", "date_creation", "date_mise_a_jour")


@admin.register(SequenceDossier)
class SequenceDossierAdmin(admin.ModelAdmin):
    list_display = ("prefixe", "annee", "dernier_numero")
    list_filter = ("prefixe", "annee")