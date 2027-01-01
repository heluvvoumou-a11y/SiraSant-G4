from django import forms
from .models import (
    AvenantConsultation,
    Consultation,
    Patient,
    RendezVousCPN,
    Visite,
)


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


class VisiteCreationForm(forms.ModelForm):
    class Meta:
        model = Visite
        fields = [
            "service",
            "est_payee",
        ]


class RendezVousCPNForm(forms.ModelForm):
    class Meta:
        model = RendezVousCPN
        fields = [
            "visite_origine",
            "numero_cpn",
            "date_prevue",
            "prochaine_date_proposee",
            "observations",
        ]
        widgets = {
            "date_prevue": forms.DateInput(attrs={"type": "date"}),
            "prochaine_date_proposee": forms.DateInput(attrs={"type": "date"}),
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
        }


class ConsultationForm(forms.ModelForm):
    class Meta:
        model = Consultation
        fields = [
            "visite",
            "motif",
            "poids",
            "temperature",
            "tension",
            "exception_urgence",
            "engagement_paiement_differe",
            "diagnostic",
            "traitement",
            "statut",
        ]
        widgets = {
            "engagement_paiement_differe": forms.Textarea(attrs={"rows": 2}),
            "diagnostic": forms.Textarea(attrs={"rows": 3}),
            "traitement": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["visite"].required = False
        self.fields["diagnostic"].required = False
        self.fields["traitement"].required = False
        self.fields["engagement_paiement_differe"].required = False
        self.fields["statut"].required = False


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