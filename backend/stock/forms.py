from django import forms
from django.utils import timezone

from patients.models import Patient
from .models import Medicament, MouvementStock


class MedicamentForm(forms.ModelForm):
    class Meta:
        model = Medicament
        fields = ["code", "nom", "unite", "quantite_stock", "seuil_alerte", "actif"]


class MouvementStockForm(forms.ModelForm):
    class Meta:
        model = MouvementStock
        fields = [
            "medicament",
            "type_mouvement",
            "quantite",
            "patient",
            "motif",
            "date_mouvement",
        ]
        widgets = {
            "date_mouvement": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }

    def __init__(self, *args, **kwargs):
        type_impose = kwargs.pop("type_mouvement", None)
        super().__init__(*args, **kwargs)

        self.fields["medicament"].queryset = Medicament.objects.filter(actif=True).order_by("nom", "code")
        self.fields["patient"].queryset = Patient.objects.order_by("nom", "prenom")
        self.fields["patient"].required = False

        if not self.initial.get("date_mouvement"):
            self.fields["date_mouvement"].initial = timezone.localtime().strftime("%Y-%m-%dT%H:%M")

        if type_impose in {
            MouvementStock.TypeMouvement.ENTREE,
            MouvementStock.TypeMouvement.SORTIE,
        }:
            self.fields["type_mouvement"].initial = type_impose
            self.fields["type_mouvement"].widget = forms.HiddenInput()

    def clean(self):
        cleaned_data = super().clean()
        medicament = cleaned_data.get("medicament")
        type_mvt = cleaned_data.get("type_mouvement")
        quantite = cleaned_data.get("quantite")

        if quantite is not None and quantite <= 0:
            self.add_error("quantite", "La quantité doit être supérieure à zéro.")

        if medicament and type_mvt == MouvementStock.TypeMouvement.SORTIE and quantite is not None:
            if quantite > medicament.quantite_stock:
                self.add_error(
                    "quantite",
                    f"Stock insuffisant ({medicament.quantite_stock} {medicament.unite} disponible(s)). "
                    "Impossible d'avoir un stock négatif.",
                )

        return cleaned_data