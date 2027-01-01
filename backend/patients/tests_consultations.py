from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import JournalAction
from .models import AvenantConsultation, Consultation, Patient, RendezVousCPN, Visite

User = get_user_model()


class ModuleConsultationsTests(TestCase):
    def setUp(self):
        self.pwd = "Passer123!"
        self.receptionniste = User.objects.create_user(
            username="recep", password=self.pwd, role=User.Role.RECEPTIONNISTE
        )
        self.caissier = User.objects.create_user(
            username="caissier", password=self.pwd, role=User.Role.CAISSIER
        )
        self.infirmier = User.objects.create_user(
            username="infirmier", password=self.pwd, role=User.Role.INFIRMIER
        )
        self.sage_femme = User.objects.create_user(
            username="sf", password=self.pwd, role=User.Role.SAGE_FEMME
        )
        self.medecin_chef = User.objects.create_user(
            username="chef", password=self.pwd, role=User.Role.MEDECIN_CHEF
        )

        self.patient = Patient.objects.create(
            nom="Diallo",
            prenom="Aminata",
            sexe=Patient.Sexe.FEMININ,
            cree_par=self.receptionniste,
        )
        self.visite = Visite.objects.create(
            patient=self.patient,
            service=Visite.Service.CONSULTATION,
            est_payee=True,
            agent_accueil=self.receptionniste,
        )
        self.visite_urgence = Visite.objects.create(
            patient=self.patient,
            service=Visite.Service.URGENCE,
            est_payee=False,
            agent_accueil=self.receptionniste,
        )

    def test_tache1_roles_soins_peuvent_creer_et_receptionniste_refuse(self):
        url = reverse("patients:creer_consultation", args=[self.patient.pk])

        self.client.force_login(self.receptionniste)
        resp_recep = self.client.post(url, {"motif": "Fièvre", "visite": self.visite.pk})
        self.assertEqual(resp_recep.status_code, 403)

        self.client.force_login(self.caissier)
        resp_caissier = self.client.post(url, {"motif": "Fièvre", "visite": self.visite.pk})
        self.assertEqual(resp_caissier.status_code, 403)

        self.client.force_login(self.infirmier)
        resp_inf = self.client.post(
            url,
            {
                "visite": self.visite.pk,
                "motif": "Fièvre et céphalées",
                "poids": "62.5",
                "temperature": "38.6",
                "tension": "120/80",
                "diagnostic": "",
                "traitement": "",
                "statut": Consultation.Statut.VALIDEE,
            },
        )
        if resp_inf.status_code != 302 and resp_inf.context and "form" in resp_inf.context:
            self.fail(f"Erreurs formulaire test_tache1 : {resp_inf.context['form'].errors}")
        self.assertEqual(resp_inf.status_code, 302)

        consult = Consultation.objects.get(patient=self.patient, visite=self.visite)
        self.assertEqual(consult.statut, Consultation.Statut.BROUILLON)
        self.assertIsNone(consult.valide_par)
        self.visite.refresh_from_db()
        self.assertEqual(self.visite.statut, Visite.Statut.EN_COURS)

    def test_tache2_validation_constantes_et_diagnostic_requis_pour_valider(self):
        consult = Consultation(
            patient=self.patient,
            visite=self.visite,
            motif="   ",
            poids=-2,
            temperature=50.0,
            statut=Consultation.Statut.BROUILLON,
        )
        with self.assertRaises(ValidationError):
            consult.full_clean()

        consult_valide_sans_diag = Consultation(
            patient=self.patient,
            visite=self.visite,
            motif="Toux",
            poids=55.0,
            temperature=37.2,
            statut=Consultation.Statut.VALIDEE,
            diagnostic="",
        )
        with self.assertRaises(ValidationError):
            consult_valide_sans_diag.full_clean()

    def test_tache4_5_6_validation_verrouillage_et_avenant(self):
        consult = Consultation.objects.create(
            patient=self.patient,
            visite=self.visite,
            motif="Douleur thoracique",
            diagnostic="Diagnostic initial",
            traitement="Traitement initial",
            medecin=self.sage_femme,
            statut=Consultation.Statut.BROUILLON,
        )

        url_valider = reverse("patients:valider_consultation", args=[self.patient.pk, consult.pk])
        self.client.force_login(self.infirmier)
        self.assertEqual(self.client.post(url_valider).status_code, 403)

        self.client.force_login(self.medecin_chef)
        resp = self.client.post(url_valider)
        self.assertEqual(resp.status_code, 302)
        consult.refresh_from_db()
        self.visite.refresh_from_db()
        self.assertEqual(consult.statut, Consultation.Statut.VALIDEE)
        self.assertEqual(consult.valide_par, self.medecin_chef)
        self.assertEqual(self.visite.statut, Visite.Statut.TERMINEE)

        consult.diagnostic = "Écrasement direct"
        with self.assertRaises(ValidationError):
            consult.save()

        url_avenant = reverse(
            "patients:creer_avenant_consultation",
            args=[self.patient.pk, consult.pk],
        )
        resp_av = self.client.post(
            url_avenant,
            {
                "motif_correction": "Résultat laboratoire reçu",
                "diagnostic_corrige": "Diagnostic affiné",
                "traitement_corrige": "Traitement ajusté",
            },
        )
        self.assertEqual(resp_av.status_code, 302)
        consult.refresh_from_db()
        self.assertEqual(consult.diagnostic, "Diagnostic initial")
        self.assertEqual(AvenantConsultation.objects.filter(consultation_originale=consult).count(), 1)

    def test_tache7_urgence_engagement_paiement_differe(self):
        url = reverse("patients:creer_consultation", args=[self.patient.pk])
        self.client.force_login(self.medecin_chef)

        resp_sans = self.client.post(
            url,
            {
                "visite": self.visite_urgence.pk,
                "motif": "Hémorragie",
                "exception_urgence": "on",
                "engagement_paiement_differe": "",
            },
        )
        self.assertEqual(resp_sans.status_code, 200)
        self.assertEqual(Consultation.objects.filter(visite=self.visite_urgence).count(), 0)

        resp_avec = self.client.post(
            url,
            {
                "visite": self.visite_urgence.pk,
                "motif": "Hémorragie",
                "exception_urgence": "on",
                "engagement_paiement_differe": "Engagement signé par famille - 48h",
            },
        )
        if resp_avec.status_code != 302 and resp_avec.context and "form" in resp_avec.context:
            self.fail(f"Erreurs formulaire test_tache7 : {resp_avec.context['form'].errors}")
        self.assertEqual(resp_avec.status_code, 302)

        consult = Consultation.objects.get(visite=self.visite_urgence)
        self.assertEqual(consult.autorise_differe_par, self.medecin_chef)
        self.assertIsNotNone(consult.date_autorisation_differe)
        self.assertTrue(
            JournalAction.objects.filter(cible=self.patient.numero_dossier).exists()
        )

    def test_tache8_cpn_date_reelle_passe_statut_honore(self):
        date_prevue = timezone.localdate() + timedelta(days=5)
        cpn = RendezVousCPN.objects.create(
            patient=self.patient,
            visite_origine=self.visite,
            numero_cpn=1,
            date_prevue=date_prevue,
            cree_par=self.sage_femme,
        )
        url_suivi = reverse("patients:suivi_cpn", args=[self.patient.pk, cpn.pk])
        self.client.force_login(self.sage_femme)
        resp = self.client.post(
            url_suivi,
            {
                "date_reelle": date.today().isoformat(),
                "statut": RendezVousCPN.Statut.PLANIFIE,
                "observations": "RAS",
            },
        )
        self.assertEqual(resp.status_code, 302)
        cpn.refresh_from_db()
        self.assertEqual(cpn.statut, RendezVousCPN.Statut.HONORE)