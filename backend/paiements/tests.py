from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from patients.models import Patient, Visite
from .models import Paiement, Prestation, Ticket
User = get_user_model()
class GenerationTicketTest(TestCase):
    def setUp(self):
        self.caissier = User.objects.create_user(
            username="caissier_t24",
            password="Password123!",
            role=User.Role.CAISSIER,
        )
        self.medecin_chef = User.objects.create_user(
            username="chef_t24",
            password="Password123!",
            role=User.Role.MEDECIN_CHEF,
        )
        self.receptionniste = User.objects.create_user(
            username="recep_t24",
            password="Password123!",
            role=User.Role.RECEPTIONNISTE,
        )
        self.patient = Patient.objects.create(
            nom="Diallo",
            prenom="Amadou",
            sexe=Patient.Sexe.MASCULIN,
            age_declare=30,
            cree_par=self.receptionniste,
        )
        self.autre_patient = Patient.objects.create(
            nom="Bah",
            prenom="Mariam",
            sexe=Patient.Sexe.FEMININ,
            age_declare=25,
            cree_par=self.receptionniste,
        )
        self.visite = Visite.objects.create(
            patient=self.patient,
            service=Visite.Service.CONSULTATION,
            agent_accueil=self.receptionniste,
        )
        self.visite_autre_patient = Visite.objects.create(
            patient=self.autre_patient,
            service=Visite.Service.CONSULTATION,
            agent_accueil=self.receptionniste,
        )
        self.prestation = Prestation.objects.create(
            code="CONS_STD",
            libelle="Consultation médicale",
            service=Visite.Service.CONSULTATION,
            tarif=Decimal("2500.00"),
        )
    def test_creation_ticket_applique_tarif_et_genere_numero_unique(self):
        ticket1 = Ticket.objects.create(
            patient=self.patient,
            visite=self.visite,
            prestation=self.prestation,
            cree_par=self.caissier,
        )
        ticket2 = Ticket.objects.create(
            patient=self.patient,
            visite=self.visite,
            prestation=self.prestation,
            cree_par=self.caissier,
        )
        self.assertTrue(ticket1.numero_ticket.startswith("TCK-"))
        self.assertNotEqual(ticket1.numero_ticket, ticket2.numero_ticket)
        self.assertEqual(ticket1.montant, Decimal("2500.00"))
        self.assertEqual(ticket1.statut, Ticket.Statut.EN_ATTENTE)
    def test_montant_ticket_reste_fige_si_tarif_prestation_change_ensuite(self):
        ticket = Ticket.objects.create(
            patient=self.patient,
            visite=self.visite,
            prestation=self.prestation,
            cree_par=self.caissier,
        )
        self.prestation.tarif = Decimal("5000.00")
        self.prestation.save(update_fields=["tarif"])
        ticket.refresh_from_db()
        self.assertEqual(ticket.montant, Decimal("2500.00"))
    def test_refus_si_visite_appartient_a_un_autre_patient(self):
        ticket = Ticket(
            patient=self.patient,
            visite=self.visite_autre_patient,
            prestation=self.prestation,
            cree_par=self.caissier,
        )
        with self.assertRaises(ValidationError):
            ticket.full_clean()
    def test_vue_creation_ticket_par_caissier_et_refus_receptionniste(self):
        url = reverse(
            "paiements:creer_ticket_visite",
            kwargs={"visite_id": self.visite.pk},
        )
        self.client.force_login(self.receptionniste)
        res_interdit = self.client.get(url)
        self.assertEqual(res_interdit.status_code, 403)
        self.client.force_login(self.caissier)
        res_post = self.client.post(
            url,
            {
                "patient": self.patient.pk,
                "visite": self.visite.pk,
                "prestation": self.prestation.pk,
            },
        )
        self.assertEqual(res_post.status_code, 302)
        self.assertEqual(Ticket.objects.count(), 1)
        ticket = Ticket.objects.first()
        self.assertEqual(ticket.montant, Decimal("2500.00"))


class PaiementEspecesTest(TestCase):
    def setUp(self):
        self.caissier = User.objects.create_user(
            username="caissier_t25",
            password="Password123!",
            role=User.Role.CAISSIER,
        )
        self.receptionniste = User.objects.create_user(
            username="recep_t25",
            password="Password123!",
            role=User.Role.RECEPTIONNISTE,
        )
        self.patient = Patient.objects.create(
            nom="Kouyate",
            prenom="Sekou",
            sexe=Patient.Sexe.MASCULIN,
            age_declare=35,
            cree_par=self.receptionniste,
        )
        self.visite = Visite.objects.create(
            patient=self.patient,
            service=Visite.Service.CONSULTATION,
            agent_accueil=self.receptionniste,
        )
        self.prestation = Prestation.objects.create(
            code="CONS_ESP",
            libelle="Consultation caisse",
            service=Visite.Service.CONSULTATION,
            tarif=Decimal("3000.00"),
        )
        self.ticket = Ticket.objects.create(
            patient=self.patient,
            visite=self.visite,
            prestation=self.prestation,
            cree_par=self.caissier,
        )
    def test_paiement_especes_genere_recu_et_met_a_jour_ticket_et_visite(self):
        url = reverse(
            "paiements:payer_ticket_especes",
            kwargs={"ticket_id": self.ticket.pk},
        )
        self.client.force_login(self.caissier)
        date_str = timezone.localtime().strftime("%Y-%m-%dT%H:%M")
        reponse = self.client.post(
            url,
            {
                "montant_paye": "5000.00",
                "date_paiement": date_str,
            },
        )
        self.assertEqual(reponse.status_code, 302)
        self.assertEqual(Paiement.objects.count(), 1)
        paiement = Paiement.objects.first()
        self.assertTrue(paiement.reference_recu.startswith("REC-"))
        self.assertEqual(
            paiement.mode_paiement,
            Paiement.ModePaiement.ESPECES,
        )
        self.assertEqual(paiement.caissier, self.caissier)
        self.assertEqual(paiement.montant_paye, Decimal("5000.00"))
        self.assertEqual(paiement.monnaie_rendue, Decimal("2000.00"))
        self.ticket.refresh_from_db()
        self.visite.refresh_from_db()
        self.assertEqual(self.ticket.statut, Ticket.Statut.PAYE)
        self.assertTrue(self.visite.est_payee)
    def test_refus_paiement_montant_inferieur_et_double_paiement(self):
        url = reverse(
            "paiements:payer_ticket_especes",
            kwargs={"ticket_id": self.ticket.pk},
        )
        self.client.force_login(self.caissier)
        date_str = timezone.localtime().strftime("%Y-%m-%dT%H:%M")
        res_insuffisant = self.client.post(
            url,
            {
                "montant_paye": "1000.00",
                "date_paiement": date_str,
            },
        )
        self.assertEqual(res_insuffisant.status_code, 200)
        self.assertEqual(Paiement.objects.count(), 0)
        self.client.post(
            url,
            {
                "montant_paye": "3000.00",
                "date_paiement": date_str,
            },
        )
        self.assertEqual(Paiement.objects.count(), 1)
        res_second = self.client.post(
            url,
            {
                "montant_paye": "3000.00",
                "date_paiement": date_str,
            },
        )
        self.assertEqual(res_second.status_code, 302)
        self.assertEqual(Paiement.objects.count(), 1)
    def test_refus_paiement_par_role_non_autorise(self):
        url = reverse(
            "paiements:payer_ticket_especes",
            kwargs={"ticket_id": self.ticket.pk},
        )
        self.client.force_login(self.receptionniste)
        reponse = self.client.get(url)
        self.assertEqual(reponse.status_code, 403)
        
class AutorisationUrgenceTest(TestCase):
    def setUp(self):
        self.medecin_chef = User.objects.create_user(
            username="chef_urgence_test",
            password="Password123!",
            role=User.Role.MEDECIN_CHEF,
        )

        self.infirmier = User.objects.create_user(
            username="infirmier_urgence_test",
            password="Password123!",
            role=User.Role.INFIRMIER,
        )

        self.receptionniste = User.objects.create_user(
            username="recep_urgence_test",
            password="Password123!",
            role=User.Role.RECEPTIONNISTE,
        )

        self.patient = Patient.objects.create(
            nom="Traore",
            prenom="Moussa",
            sexe=Patient.Sexe.MASCULIN,
            age_declare=28,
            cree_par=self.receptionniste,
        )

        self.visite = Visite.objects.create(
            patient=self.patient,
            service=Visite.Service.URGENCE,
            agent_accueil=self.receptionniste,
        )

        self.url = reverse(
            "paiements:autoriser_paiement_differe_urgence",
            kwargs={"visite_id": self.visite.pk},
        )

    def test_medecin_chef_peut_autoriser_paiement_differe(self):
        self.client.force_login(self.medecin_chef)

        response = self.client.post(
            self.url,
            {"engagement_paiement": "Paiement prévu après prise en charge"},
        )

        self.assertEqual(response.status_code, 302)

        self.visite.refresh_from_db()

        self.assertTrue(self.visite.paiement_differe_autorise)
        self.assertEqual(
            self.visite.engagement_paiement,
            "Paiement prévu après prise en charge",
        )
        self.assertEqual(self.visite.autorise_par, self.medecin_chef)
        self.assertIsNotNone(self.visite.date_autorisation)
        self.assertTrue(self.visite.est_autorisee_consultation)

    def test_infirmier_ne_peut_pas_autoriser_paiement_differe(self):
        self.client.force_login(self.infirmier)

        response = self.client.post(
            self.url,
            {"engagement_paiement": "Engagement de test"},
        )

        self.assertEqual(response.status_code, 403)

        self.visite.refresh_from_db()

        self.assertFalse(self.visite.paiement_differe_autorise)
        self.assertIsNone(self.visite.autorise_par)