from unittest.mock import patch
from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone

from patients.models import DOSSIER_REGEX, Patient


class PatientModelTest(TestCase):

    def test_generation_automatique_numero_dossier_format_bkd_aaaa_nnnnn(self):
        patient1 = Patient.objects.create(
            nom="Diarra",
            prenom="Aissata",
            sexe=Patient.Sexe.FEMININ,
            telephone="70000001",
            adresse_quartier="Baco Djicoroni",
        )
        patient2 = Patient.objects.create(
            nom="Traore",
            prenom="Moussa",
            sexe=Patient.Sexe.MASCULIN,
            telephone="70000002",
            adresse_quartier="Hamdallaye",
        )

        annee_courante = timezone.localdate().year
        self.assertIsNotNone(patient1.numero_dossier)
        self.assertRegex(patient1.numero_dossier, DOSSIER_REGEX)
        self.assertTrue(patient1.numero_dossier.startswith(f"BKD-{annee_courante}-"))
        self.assertEqual(patient1.numero_dossier, f"BKD-{annee_courante}-00001")
        self.assertEqual(patient2.numero_dossier, f"BKD-{annee_courante}-00002")

    def test_numero_dossier_reste_unique(self):
        p1 = Patient.objects.create(nom="Coulibaly", prenom="Sekou", sexe=Patient.Sexe.MASCULIN)
        p2 = Patient(
            nom="Keita",
            prenom="Mariam",
            sexe=Patient.Sexe.FEMININ,
            numero_dossier=p1.numero_dossier,
        )
        with self.assertRaises(IntegrityError):
            p2.save()

    def test_numero_dossier_ne_change_pas_lors_de_la_mise_a_jour(self):
        patient = Patient.objects.create(nom="Sissoko", prenom="Fatoumata", sexe=Patient.Sexe.FEMININ)
        numero_initial = patient.numero_dossier
        patient.telephone = "76543210"
        patient.save()
        patient.refresh_from_db()
        self.assertEqual(patient.numero_dossier, numero_initial)

    def test_str_patient(self):
        patient = Patient.objects.create(nom="Konate", prenom="Ibrahim", sexe=Patient.Sexe.MASCULIN)
        self.assertIn(patient.numero_dossier, str(patient))
        self.assertIn("KONATE", str(patient))

    def test_changement_annee_remet_compteur_a_00001(self):
        with patch("patients.models.timezone.localdate") as mock_date:
            mock_date.return_value.year = 2027
            p_2027 = Patient.objects.create(nom="Camara", prenom="Oumar", sexe=Patient.Sexe.MASCULIN)
            self.assertEqual(p_2027.numero_dossier, "BKD-2027-00001")