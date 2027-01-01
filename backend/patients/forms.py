import re
from django import forms
from django.utils import timezone
from .models import AvenantConsultation, Consultation, Patient, RendezVousCPN, Visite

TENSION_REGEX = re.compile(r"^\d{2,3}/\d{2,3}(\s*mmHg)?$", re.IGNORECASE)


def peut_valider_consultation(user):
    return bool(
        user
        and (
            getattr(user, "is_superuser", False)
            or getattr(user, "role", None) in ("ADMIN", "MEDECIN_CHEF")
        )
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
        self.fields["date_heure"].input_formats = [
            "%Y-%m-%dT%H:%M",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
        ]
        if not self.is_bound and not self.initial.get("date_heure"):
            now_local = timezone.localtime(timezone.now())
            self.initial["date_heure"] = now_local.strftime("%Y-%m-%dT%H:%M")

    def clean_service(self):
        service = (self.cleaned_data.get("service") or "").strip()
        if not service:
            raise forms.ValidationError("Veuillez sélectionner un service.")
        return service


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
            "visite",
            "motif",
            "poids",
            "temperature",
            "tension",
            "diagnostic",
            "traitement",
            "statut",
        ]
        widgets = {
            "motif": forms.TextInput(attrs={
                "placeholder": "Ex. : Fièvre et céphalées depuis 2 jours"
            }),
            "poids": forms.NumberInput(attrs={
                "step": "0.1",
                "min": "0.5",
                "max": "400",
                "placeholder": "Ex. : 68.5"
            }),
            "temperature": forms.NumberInput(attrs={
                "step": "0.1",
                "min": "30.0",
                "max": "45.0",
                "placeholder": "Ex. : 38.4"
            }),
            "tension": forms.TextInput(attrs={
                "placeholder": "Ex. : 120/80"
            }),
            "diagnostic": forms.Textarea(attrs={"rows": 3}),
            "traitement": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, patient=None, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.patient = patient
        self.user = user

        if patient is not None:
            self.fields["visite"].queryset = Visite.objects.filter(
                patient=patient
            ).order_by("-date_heure", "-id")
        else:
            self.fields["visite"].queryset = Visite.objects.none()

        self.fields["visite"].required = True
        self.fields["visite"].empty_label = (
            "-- Sélectionner une visite du patient --"
        )

        if not peut_valider_consultation(user):
            self.fields["statut"].choices = [
                (val, label)
                for val, label in self.fields["statut"].choices
                if val != Consultation.Statut.VALIDEE
            ]

    def clean_motif(self):
        motif = (self.cleaned_data.get("motif") or "").strip()
        if not motif:
            raise forms.ValidationError(
                "Le motif de consultation est obligatoire."
            )
        return motif

    def clean_poids(self):
        poids = self.cleaned_data.get("poids")
        if poids is not None and (poids <= 0 or poids > 400):
            raise forms.ValidationError(
                "Le poids doit être compris entre 0,1 et 400 kg."
            )
        return poids

    def clean_temperature(self):
        temperature = self.cleaned_data.get("temperature")
        if temperature is not None and (
            temperature < 30 or temperature > 45
        ):
            raise forms.ValidationError(
                "La température doit être comprise entre 30,0 °C et 45,0 °C."
            )
        return temperature

    def clean_tension(self):
        tension = (self.cleaned_data.get("tension") or "").strip()
        if tension and not TENSION_REGEX.match(tension):
            raise forms.ValidationError(
                "Format de tension invalide (attendu : ex. 120/80 ou 12/8)."
            )
        return tension

    def clean(self):
        cleaned_data = super().clean()
        visite = cleaned_data.get("visite")
        statut = cleaned_data.get("statut")

        if (
            statut == Consultation.Statut.VALIDEE
            and not peut_valider_consultation(self.user)
        ):
            raise forms.ValidationError(
                "Seul le médecin-chef ou l'administrateur "
                "peut valider une consultation."
            )

        if visite is None:
            raise forms.ValidationError(
                "Veuillez sélectionner une visite du patient."
            )

        if self.patient and visite.patient_id != self.patient.pk:
            raise forms.ValidationError(
                "La visite sélectionnée n'appartient pas à ce patient."
            )

        if not visite.est_autorisee_consultation:
            raise forms.ValidationError(
                "Consultation impossible : cette visite n'est pas payée "
                "et ne dispose pas d'une autorisation valide de paiement "
                "différé en urgence."
            )

        return cleaned_data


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

        if not peut_valider_consultation(user):
            self.fields["statut"].choices = [
                (val, label)
                for val, label in self.fields["statut"].choices
                if val != Consultation.Statut.VALIDEE
            ]

    def clean(self):
        cleaned_data = super().clean()
        statut = cleaned_data.get("statut")
        diagnostic = (cleaned_data.get("diagnostic") or "").strip()

        if (
            statut == Consultation.Statut.VALIDEE
            and not peut_valider_consultation(self.user)
        ):
            raise forms.ValidationError(
                "Seul le médecin-chef ou l'administrateur peut valider une consultation."
            )

        if statut == Consultation.Statut.VALIDEE and not diagnostic:
            raise forms.ValidationError(
                "Impossible de valider une consultation sans diagnostic."
            )

        return cleaned_data