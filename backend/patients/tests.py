from .models import Visite
from unittest.mock import patch
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from patients.models import DOSSIER_REGEX, Patient


class PatientModelTest(TestCase):

    def test_generation_automatique_numero_dossier_format_bkd_aaaa_nnnnn(self):
        patient1 = Patient.objects.create(
            nom="Diarra",
            prenom="Aissata",
            sexe=Patient.Sexe.FEMININ,
            telephone="70000001",
            adresse_quartier="Baco Djicoroni",
            age_declare=28,
        )
        patient2 = Patient.objects.create(
            nom="Traore",
            prenom="Moussa",
            sexe=Patient.Sexe.MASCULIN,
            telephone="70000002",
            adresse_quartier="Hamdallaye",
            age_declare=35,
        )

        annee_courante = timezone.localdate().year
        self.assertIsNotNone(patient1.numero_dossier)
        self.assertRegex(patient1.numero_dossier, DOSSIER_REGEX)
        self.assertTrue(patient1.numero_dossier.startswith(f"BKD-{annee_courante}-"))
        self.assertEqual(patient1.numero_dossier, f"BKD-{annee_courante}-00001")
        self.assertEqual(patient2.numero_dossier, f"BKD-{annee_courante}-00002")

    def test_numero_dossier_reste_unique(self):
        p1 = Patient.objects.create(
            nom="Coulibaly",
            prenom="Sekou",
            sexe=Patient.Sexe.MASCULIN,
            age_declare=40,
        )
        p2 = Patient(
            nom="Keita",
            prenom="Mariam",
            sexe=Patient.Sexe.FEMININ,
            age_declare=25,
            numero_dossier=p1.numero_dossier,
        )
        with self.assertRaises(IntegrityError):
            p2.save()

    def test_numero_dossier_ne_change_pas_lors_de_la_mise_a_jour(self):
        patient = Patient.objects.create(
            nom="Sissoko",
            prenom="Fatoumata",
            sexe=Patient.Sexe.FEMININ,
            age_declare=30,
        )
        numero_initial = patient.numero_dossier
        patient.telephone = "76543210"
        patient.save()
        patient.refresh_from_db()
        self.assertEqual(patient.numero_dossier, numero_initial)

    def test_str_patient(self):
        patient = Patient.objects.create(
            nom="Konate",
            prenom="Ibrahim",
            sexe=Patient.Sexe.MASCULIN,
            age_declare=22,
        )
        self.assertIn(patient.numero_dossier, str(patient))
        self.assertIn("KONATE", str(patient))

    def test_changement_annee_remet_compteur_a_00001(self):
        with patch("patients.models.timezone.localdate") as mock_date:
            mock_date.return_value.year = 2027
            p_2027 = Patient.objects.create(
                nom="Camara",
                prenom="Oumar",
                sexe=Patient.Sexe.MASCULIN,
                age_declare=19,
            )
            self.assertEqual(p_2027.numero_dossier, "BKD-2027-00001")


@override_settings(DEBUG=False)
class CreationDossierPatientViewTest(TestCase):

    def setUp(self):
        self.reception = User.objects.create_user(
            username="reception_agent",
            password="Password123!",
            role=User.Role.RECEPTIONNISTE,
        )
        self.caissier = User.objects.create_user(
            username="caissier_agent",
            password="Password123!",
            role=User.Role.CAISSIER,
        )

    def test_reception_peut_creer_dossier_patient_avec_numero_genere(self):
        self.client.login(username="reception_agent", password="Password123!")
        url = reverse("patients:creer_patient")

        response = self.client.post(
            url,
            data={
                "nom": "Sangare",
                "prenom": "Aminata",
                "sexe": Patient.Sexe.FEMININ,
                "age_declare": 29,
                "telephone": "78112233",
                "adresse_quartier": "Kalaban Coura",
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        patient = Patient.objects.get(nom="Sangare", prenom="Aminata")
        self.assertRegex(patient.numero_dossier, DOSSIER_REGEX)
        self.assertEqual(patient.cree_par, self.reception)
        self.assertContains(response, patient.numero_dossier)

    def test_creation_echoue_sans_date_naissance_ni_age(self):
        self.client.login(username="reception_agent", password="Password123!")
        url = reverse("patients:creer_patient")

        response = self.client.post(
            url,
            data={
                "nom": "Maiga",
                "prenom": "Boubacar",
                "sexe": Patient.Sexe.MASCULIN,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Patient.objects.count(), 0)
        self.assertContains(response, "date de naissance ou l&#x27;âge déclaré")

    def test_caissier_refuse_sur_creation_dossier_patient(self):
        self.client.login(username="caissier_agent", password="Password123!")
        url = reverse("patients:creer_patient")

        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)


@override_settings(DEBUG=False)
class RechercheConsultationDossierPatientViewTest(TestCase):

    def setUp(self):
        self.infirmier = User.objects.create_user(
            username="infirmier_soins",
            password="Password123!",
            role=User.Role.INFIRMIER,
        )
        self.caissier = User.objects.create_user(
            username="caissier_test",
            password="Password123!",
            role=User.Role.CAISSIER,
        )
        self.patient_a = Patient.objects.create(
            nom="Diarra",
            prenom="Aissata",
            sexe=Patient.Sexe.FEMININ,
            age_declare=27,
            telephone="70112233",
            adresse_quartier="Baco Djicoroni",
            personne_contact_nom="Mamadou Diarra",
            personne_contact_telephone="76112233",
            cree_par=self.infirmier,
        )
        self.patient_b = Patient.objects.create(
            nom="Traore",
            prenom="Moussa",
            sexe=Patient.Sexe.MASCULIN,
            age_declare=42,
            telephone="79001122",
            adresse_quartier="Kabala",
            cree_par=self.infirmier,
        )

    def test_recherche_par_numero_dossier_nom_ou_telephone(self):
        self.client.login(username="infirmier_soins", password="Password123!")
        url = reverse("patients:liste_patients")

        res_num = self.client.get(url, {"q": self.patient_a.numero_dossier})
        self.assertEqual(res_num.status_code, 200)
        self.assertContains(res_num, self.patient_a.numero_dossier)
        self.assertNotContains(res_num, self.patient_b.numero_dossier)

        res_nom = self.client.get(url, {"q": "Traore"})
        self.assertContains(res_nom, "Traore")
        self.assertNotContains(res_nom, "Diarra")

        res_tel = self.client.get(url, {"q": "70112233"})
        self.assertContains(res_tel, "Aissata")

    def test_recherche_sans_resultat_affiche_message(self):
        self.client.login(username="infirmier_soins", password="Password123!")
        response = self.client.get(reverse("patients:liste_patients"), {"q": "INEXISTANT-999"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aucun dossier patient trouvé.")

    def test_consultation_detail_dossier_patient(self):
        self.client.login(username="infirmier_soins", password="Password123!")
        url = reverse("patients:detail_patient", args=[self.patient_a.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.patient_a.numero_dossier)
        self.assertContains(response, "Baco Djicoroni")
        self.assertContains(response, "Mamadou Diarra")

    def test_caissier_refuse_sur_liste_et_detail_patient(self):
        self.client.login(username="caissier_test", password="Password123!")

        res_liste = self.client.get(reverse("patients:liste_patients"))
        self.assertEqual(res_liste.status_code, 403)

        res_detail = self.client.get(reverse("patients:detail_patient", args=[self.patient_a.pk]))
        self.assertEqual(res_detail.status_code, 403)


@override_settings(DEBUG=False)
class CreationVisiteViewTest(TestCase):

    def setUp(self):
        self.reception = User.objects.create_user(
            username="reception_visite",
            password="Password123!",
            role=User.Role.RECEPTIONNISTE,
        )
        self.caissier = User.objects.create_user(
            username="caissier_visite",
            password="Password123!",
            role=User.Role.CAISSIER,
        )
        self.patient = Patient.objects.create(
            nom="Sidibe",
            prenom="Kadia",
            sexe=Patient.Sexe.FEMININ,
            age_declare=24,
            telephone="75001122",
            adresse_quartier="Kalabancoro",
            cree_par=self.reception,
        )

    def test_reception_peut_creer_visite_pour_patient(self):
        self.client.login(username="reception_visite", password="Password123!")
        url = reverse("patients:creer_visite", args=[self.patient.pk])

        response = self.client.post(
            url,
            data={
                "service": "CONSULTATION",
                "statut": "EN_ATTENTE",
                "date_heure": "2026-12-07T23:30",
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.patient.visites.count(), 1)
        visite = self.patient.visites.first()
        self.assertEqual(visite.service, "CONSULTATION")
        self.assertEqual(visite.statut, "EN_ATTENTE")
        self.assertEqual(visite.agent_accueil, self.reception)
        self.assertContains(response, "Consultation générale")

    def test_caissier_refuse_sur_creation_visite(self):
        self.client.login(username="caissier_visite", password="Password123!")
        url = reverse("patients:creer_visite", args=[self.patient.pk])

        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)

@override_settings(DEBUG=False)
class HistoriqueVisitesEtBaseTemplateTest(TestCase):

    def setUp(self):
        self.infirmier = User.objects.create_user(
            username="infirmier_histo",
            password="Password123!",
            role=User.Role.INFIRMIER,
        )
        self.patient = Patient.objects.create(
            nom="Keita",
            prenom="Sali",
            sexe=Patient.Sexe.FEMININ,
            age_declare=31,
            telephone="74009988",
            adresse_quartier="Kalabancoro",
            cree_par=self.infirmier,
        )

    def test_historique_visites_affiche_sur_fiche_patient_avec_base_template(self):
        self.client.login(username="infirmier_histo", password="Password123!")
        url_visite = reverse("patients:creer_visite", args=[self.patient.pk])
        accueil = User.objects.create_user(username="accueil_histo", password="x", role=User.Role.RECEPTIONNISTE)
        self.client.force_login(accueil)

        self.client.post(
            url_visite,
            data={
                "service": "CPN",
                "statut": "EN_COURS",
                "date_heure": "2026-12-08T00:15",
            },
        )
        self.client.post(
            url_visite,
            data={
                "service": "VACCINATION",
                "statut": "TERMINEE",
                "date_heure": "2026-12-08T00:30",
            },
        )

        self.client.force_login(self.infirmier)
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


class AccueilPermissionsEtDoublonsTest(TestCase):
    def setUp(self):
        self.accueil = User.objects.create_user(username="accueil", password="x", role=User.Role.RECEPTIONNISTE)
        self.infirmier = User.objects.create_user(username="infirmier", password="x", role=User.Role.INFIRMIER)
        self.patient = Patient.objects.create(
            nom="Diarra", prenom="Awa", sexe="F", date_naissance="2000-01-15", telephone="70 00 00 01",
        )
        self.donnees = {"nom": "diarra", "prenom": "AWA", "sexe": "F", "date_naissance": "2000-01-15",
                        "telephone": "+223 70000001"}

    def test_doublon_refuse(self):
        self.client.force_login(self.accueil)
        reponse = self.client.post(reverse("patients:creer_patient"), self.donnees)
        self.assertContains(reponse, "existe d")
        self.assertEqual(Patient.objects.count(), 1)

    def test_autre_profil_consulte_mais_ne_cree_pas(self):
        self.client.force_login(self.infirmier)
        detail = reverse("patients:detail_patient", args=[self.patient.pk])
        self.assertEqual(self.client.get(detail).status_code, 200)
        self.assertNotContains(self.client.get(detail), "Nouvelle visite")
        self.assertEqual(self.client.get(reverse("patients:creer_patient")).status_code, 403)
        self.assertEqual(self.client.post(reverse("patients:creer_visite", args=[self.patient.pk])).status_code, 403)

    def test_recherche_nom_et_prenom(self):
        self.client.force_login(self.accueil)
        reponse = self.client.get(reverse("patients:liste_patients"), {"q": "Diarra Awa"})
        self.assertContains(reponse, self.patient.numero_dossier)

    def test_tous_les_services(self):
        self.client.force_login(self.accueil)
        url = reverse("patients:creer_visite", args=[self.patient.pk])
        for service in Visite.Service.values:
            self.client.post(url, {"service": service, "statut": "EN_ATTENTE", "date_heure": "2026-12-29T10:00"})
        self.assertEqual(self.patient.visites.count(), len(Visite.Service.values))
