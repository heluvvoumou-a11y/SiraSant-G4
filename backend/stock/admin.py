from django.contrib import admin
from .models import Medicament, MouvementStock


@admin.register(Medicament)
class MedicamentAdmin(admin.ModelAdmin):
    list_display = ("code", "nom", "quantite_stock", "unite", "seuil_alerte", "actif")
    list_filter = ("actif",)
    search_fields = ("code", "nom")


@admin.register(MouvementStock)
class MouvementStockAdmin(admin.ModelAdmin):
    list_display = (
        "medicament",
        "type_mouvement",
        "quantite",
        "quantite_avant",
        "quantite_apres",
        "patient",
        "effectue_par",
        "date_mouvement",
    )
    list_filter = ("type_mouvement", "date_mouvement")
    search_fields = ("medicament__code", "medicament__nom", "motif", "patient__numero_dossier")
    readonly_fields = ("quantite_avant", "quantite_apres")