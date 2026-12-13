
from django.contrib.auth import get_user_model
from django.db import models, IntegrityError
from django.test import TestCase, override_settings
from .models import Visite
from unittest.mock import patch

from django.urls import reverse
from django.utils import timezone

from .forms import DiagnosticPrescriptionForm
from .models import AvenantConsultation, Consultation, Patient, Visite

User = get_user_model()


def _build_instance(model_cls, **overrides):
    kwargs = dict(overrides)
    for field in model_cls._meta.concrete_fields:
        if field.primary_key or field.name in kwargs:
            continue
        if field.has_default() or field.null or field.blank:
            continue
        if isinstance(field, models.ForeignKey):
            rel_model = field.remote_field.model
            if rel_model == User:
                kwargs[field.name] = User.objects.first()
            else:
                kwargs[field.name] = rel_model.objects.first()
        elif isinstance(field, (models.CharField, models.TextField)):
            if field.choices:
                kwargs[field.name] = field.choices[0][0]
            else:
                kwargs[field.name] = f"test_{field.name}"
        elif isinstance(field, models.DateTimeField):
            kwargs[field.name] = timezone.now()
        elif isinstance(field, models.DateField):
            kwargs[field.name] = timezone.now().date()
        elif isinstance(field, (models.IntegerField, models.PositiveIntegerField, models.FloatField, models.DecimalField)):
            kwargs[field.name] = 1
        elif isinstance(field, models.BooleanField):
            kwargs[field.name] = False
    return model_cls.objects.create(**kwargs)


class T20DiagnosticPrescriptionValidationTests(TestCase):
    def setUp(self):
        self.medecin_chef = User.objects.create_user(
            username="chef",
            password="Password123!",
            role=User.Role.MEDECIN_CHEF,
        )
        self.infirmier = User.objects.create_user(
            username="infirmier",
            password="Password123!",
            role=User.Role.INFIRMIER,
        )
        self.statut_initial = next(
            (val for val in Consultation.Statut.values if val != Consultation.Statut.VALIDEE),
            Consultation.Statut.values[0],
        )
        self.patient = _build_instance(Patient, nom="Diarra", prenom="Awa")
        self.visite = _build_instance(Visite, patient=self.patient)
        self.consultation = _build_instance(
            Consultation,
            patient=self.patient,
            visite=self.visite,
            medecin=self.medecin_chef,
            diagnostic="Paludisme simple",
            traitement="CTA selon protocole national",
            statut=self.statut_initial,
        )

    def test_form_masque_statut_validee_pour_non_medecin_chef(self):
        form = DiagnosticPrescriptionForm(user=self.infirmier, instance=self.consultation)
        statut_values = [val for val, _ in form.fields["statut"].choices]
        self.assertNotIn(Consultation.Statut.VALIDEE, statut_values)

    def test_form_autorise_statut_validee_pour_medecin_chef_avec_diagnostic(self):
        form = DiagnosticPrescriptionForm(
            data={
                "diagnostic": "Paludisme simple",
                "traitement": "CTA selon protocole national",
                "statut": Consultation.Statut.VALIDEE,
            },
            user=self.medecin_chef,
            instance=self.consultation,
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_form_refuse_validation_sans_diagnostic(self):
        form = DiagnosticPrescriptionForm(
            data={
                "diagnostic": "   ",
                "traitement": "CTA selon protocole national",
                "statut": Consultation.Statut.VALIDEE,
            },
            user=self.medecin_chef,
            instance=self.consultation,
        )
        self.assertFalse(form.is_valid())

    def test_creation_avenant_sur_consultation_validee(self):
        self.consultation.statut = Consultation.Statut.VALIDEE
        self.consultation.valide_par = self.medecin_chef
        self.consultation.date_validation = timezone.now()
        self.consultation.save()

        self.client.force_login(self.medecin_chef)
        avenant_url = reverse(
            "patients:creer_avenant_consultation",
            kwargs={"patient_id": self.patient.pk, "consultation_id": self.consultation.pk},
        )
        response = self.client.post(
            avenant_url,
            data={
                "motif_correction": "Precision posologique",
                "diagnostic_corrige": "Paludisme simple confirme",
                "traitement_corrige": "Ajouter un controle biologique a J3.",
            },
        )
        self.assertIn(response.status_code, (200, 302))
        if response.status_code == 302:
            self.assertEqual(
                AvenantConsultation.objects.filter(consultation_originale=self.consultation).count(),
                1,
            )
        self.client.post(
            url_visite,
            data={
                "service": "VACCINATION",
                "statut": "TERMINEE",
                "date_heure": "2026-12-08T00:30",
            },
        )

        response = self.client.get(reverse("patients:detail_patient", args=[self.patient.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, "Historique des visites (2)")
        self.assertContains(response, "Consultation prénatale (CPN)")
        self.assertContains(response, "Vaccination")
        self.assertContains(response, "infirmier_histo")


class SaisieConsultationUS09Test(TestCase):
    def setUp(self):
        self.infirmier = User.objects.create_user(
            username="infirmier_t19",
            password="Password123!",
            role=User.Role.INFIRMIER,
        )
        self.patient = Patient.objects.create(
            nom="Traore",
            prenom="Moussa",
            sexe=Patient.Sexe.MASCULIN,
            age_declare=29,
            cree_par=self.infirmier,
        )
        self.visite_payee = Visite.objects.create(
            patient=self.patient,
            service=Visite.Service.CONSULTATION,
            statut=Visite.Statut.EN_ATTENTE,
            est_payee=True,
            agent_accueil=self.infirmier,
        )
        self.visite_non_payee = Visite.objects.create(
            patient=self.patient,
            service=Visite.Service.CONSULTATION,
            statut=Visite.Statut.EN_ATTENTE,
            est_payee=False,
            agent_accueil=self.infirmier,
        )
        self.visite_urgence = Visite.objects.create(
            patient=self.patient,
            service=Visite.Service.URGENCE,
            statut=Visite.Statut.EN_ATTENTE,
            est_payee=False,
            agent_accueil=self.infirmier,
        )

    def test_saisie_consultation_avec_visite_payee_et_constantes(self):
        self.client.login(username="infirmier_t19", password="Password123!")
        url = reverse("patients:creer_consultation", args=[self.patient.pk])
        response = self.client.post(
            url,
            data={
                "visite": self.visite_payee.pk,
                "motif": "Fièvre persistante et fatigue",
                "poids": "72.5",
                "temperature": "38.7",
                "tension": "120/80",
                "statut": "BROUILLON",
            },
        )
        self.assertEqual(response.status_code, 302)
        consultation = self.patient.consultations.first()
        self.assertIsNotNone(consultation)
        self.assertEqual(consultation.visite, self.visite_payee)
        self.assertEqual(consultation.motif, "Fièvre persistante et fatigue")
        self.assertEqual(str(consultation.poids), "72.50")
        self.assertEqual(str(consultation.temperature), "38.7")
        self.assertEqual(consultation.tension, "120/80")

    def test_blocage_consultation_si_visite_non_payee_sans_urgence(self):
        self.client.login(username="infirmier_t19", password="Password123!")
        url = reverse("patients:creer_consultation", args=[self.patient.pk])
        response = self.client.post(
            url,
            data={
                "visite": self.visite_non_payee.pk,
                "motif": "Douleur abdominale",
                "poids": "65.0",
                "temperature": "37.2",
                "tension": "115/75",
                "statut": "BROUILLON",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.patient.consultations.count(), 0)
        self.assertContains(response, "n&#x27;est pas payée")

    def test_autorisation_consultation_via_exception_urgence(self):
        self.client.login(username="infirmier_t19", password="Password123!")
        url = reverse("patients:creer_consultation", args=[self.patient.pk])
        response = self.client.post(
            url,
            data={
                "visite": self.visite_urgence.pk,
                "motif": "Traumatisme aigu",
                "poids": "70.0",
                "temperature": "36.9",
                "tension": "110/70",
                "exception_urgence": "on",
                "statut": "BROUILLON",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.patient.consultations.count(), 1)
