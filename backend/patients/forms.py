from django import forms
from django.utils import timezone
from .models import Patient, Visite
from .models import AvenantConsultation, Consultation, RendezVousCPN

class PatientCreationForm(forms.ModelForm):

    class Meta:
        model = Patient
        fields = [
            "nom",
            "prenom",
            "sexe",
            "date_naissance",
            "age_declare",
            "telephone",
            "adresse_quartier",
            "personne_contact_nom",
            "personne_contact_telephone",
        ]
        widgets = {
            "nom": forms.TextInput(attrs={"placeholder": "Ex. : Diarra"}),
            "prenom": forms.TextInput(attrs={"placeholder": "Ex. : Aissata"}),
            "date_naissance": forms.DateInput(attrs={"type": "date"}),
            "age_declare": forms.NumberInput(attrs={"min": 0, "max": 130}),
            "telephone": forms.TextInput(attrs={"placeholder": "Ex. : 70000000"}),
            "adresse_quartier": forms.TextInput(attrs={"placeholder": "Ex. : Kabala / Baco Djicoroni"}),
            "personne_contact_nom": forms.TextInput(attrs={"placeholder": "Nom du proche"}),
            "personne_contact_telephone": forms.TextInput(attrs={"placeholder": "Téléphone du proche"}),
        }

    def clean_nom(self):
        nom = (self.cleaned_data.get("nom") or "").strip()
        if not nom:
            raise forms.ValidationError("Le nom du patient est obligatoire.")
        return nom

    def clean_prenom(self):
        prenom = (self.cleaned_data.get("prenom") or "").strip()
        if not prenom:
            raise forms.ValidationError("Le prénom du patient est obligatoire.")
        return prenom

    def clean_date_naissance(self):
        date_naissance = self.cleaned_data.get("date_naissance")
        if date_naissance and date_naissance > timezone.localdate():
            raise forms.ValidationError("La date de naissance ne peut pas être dans le futur.")
        return date_naissance

    def clean(self):
        cleaned_data = super().clean()
        date_naissance = cleaned_data.get("date_naissance")
        age_declare = cleaned_data.get("age_declare")

        if date_naissance is None and age_declare is None:
            raise forms.ValidationError(
                "Veuillez renseigner la date de naissance ou l'âge déclaré du patient."
            )
        return cleaned_data


class VisiteCreationForm(forms.ModelForm):

    class Meta:
        model = Visite
        fields = [
            "service",
            "statut",
            "date_heure",
        ]
        widgets = {
            "date_heure": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["date_heure"].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"]
        if not self.is_bound and not self.initial.get("date_heure"):
            now_local = timezone.localtime(timezone.now())
            self.initial["date_heure"] = now_local.strftime("%Y-%m-%dT%H:%M")

    def clean_service(self):
        service = (self.cleaned_data.get("service") or "").strip()
        if not service:
            raise forms.ValidationError("Veuillez sélectionner un service.")
        return service



from django import forms
from .models import RendezVousCPN


class RendezVousCPNForm(forms.ModelForm):
    class Meta:
        model = RendezVousCPN
        fields = [
            "numero_cpn",
            "date_prevue",
            "prochaine_date_proposee",
            "statut",
            "observations",
        ]
        widgets = {
            "date_prevue": forms.DateInput(attrs={"type": "date"}),
            "prochaine_date_proposee": forms.DateInput(attrs={"type": "date"}),
            "observations": forms.Textarea(attrs={"rows": 3}),
        }

class SuiviRendezVousCPNForm(forms.ModelForm):
    class Meta:
        model = RendezVousCPN
        fields = [
            "date_reelle",
            "statut",
            "observations",
        ]
        widgets = {
            "date_reelle": forms.DateInput(attrs={"type": "date"}),
            "observations": forms.Textarea(attrs={"rows": 3}),
        }


class ConsultationForm(forms.ModelForm):
    class Meta:
        model = Consultation
        fields = [
            "motif",
            "diagnostic",
            "traitement",
            "statut",
        ]
        widgets = {
            "diagnostic": forms.Textarea(attrs={"rows": 3}),
            "traitement": forms.Textarea(attrs={"rows": 3}),
        }


class AvenantConsultationForm(forms.ModelForm):
    class Meta:
        model = AvenantConsultation
        fields = [
            "motif_correction",
            "diagnostic_corrige",
            "traitement_corrige",
        ]
        widgets = {
            "diagnostic_corrige": forms.Textarea(attrs={"rows": 3}),
            "traitement_corrige": forms.Textarea(attrs={"rows": 3}),
        }

class DiagnosticPrescriptionForm(forms.ModelForm):
    class Meta:
        model = Consultation
        fields = [
            "diagnostic",
            "traitement",
            "statut",
        ]
        widgets = {
            "diagnostic": forms.Textarea(attrs={"rows": 3}),
            "traitement": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        if "statut" in self.fields:
            est_chef = bool(
                user
                and (
                    getattr(user, "is_superuser", False)
                    or getattr(user, "role", None) == "MEDECIN_CHEF"
                )
            )
            if not est_chef:
                self.fields["statut"].choices = [
                    (val, lbl)
                    for val, lbl in self.fields["statut"].choices
                    if val != Consultation.Statut.VALIDEE
                ]

    def clean(self):
        cleaned_data = super().clean()
        statut = cleaned_data.get("statut")
        diagnostic = (cleaned_data.get("diagnostic") or "").strip()
        if statut == Consultation.Statut.VALIDEE and not diagnostic:
            raise forms.ValidationError(
                "Impossible de valider une consultation sans diagnostic."
            )
        return cleaned_data
