from django import forms
from patients.models import Patient, Visite
from .models import Prestation, Ticket


class TicketCreationForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["patient", "visite", "prestation"]

    def __init__(self, *args, **kwargs):
        patient_fixe = kwargs.pop("patient", None)
        visite_fixe = kwargs.pop("visite", None)
        super().__init__(*args, **kwargs)

        Prestation.assurer_prestations_par_defaut()

        self.fields["patient"].queryset = Patient.objects.order_by("nom", "prenom")
        self.fields["prestation"].queryset = Prestation.objects.filter(actif=True).order_by("code")

        if visite_fixe is not None:
            self.fields["visite"].queryset = Visite.objects.filter(pk=visite_fixe.pk)
            self.fields["patient"].queryset = Patient.objects.filter(pk=visite_fixe.patient_id)
            self.fields["patient"].initial = visite_fixe.patient_id
            self.fields["visite"].initial = visite_fixe.pk
            prestation_service = Prestation.objects.filter(
                actif=True,
                service=visite_fixe.service,
            ).first()
            if prestation_service:
                self.fields["prestation"].initial = prestation_service.pk
        elif patient_fixe is not None:
            self.fields["patient"].queryset = Patient.objects.filter(pk=patient_fixe.pk)
            self.fields["patient"].initial = patient_fixe.pk
            self.fields["visite"].queryset = Visite.objects.filter(patient=patient_fixe).order_by("-date_heure", "-id")
        else:
            self.fields["visite"].queryset = Visite.objects.select_related("patient").order_by("-date_heure", "-id")

    def clean(self):
        cleaned_data = super().clean()
        patient = cleaned_data.get("patient")
        visite = cleaned_data.get("visite")

        if patient and visite and visite.patient_id != patient.id:
            self.add_error(
                "visite",
                "La visite sélectionnée ne correspond pas à ce patient.",
            )
        return cleaned_data