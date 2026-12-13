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
        url = reverse("paiements:creer_ticket_visite", kwargs={"visite_id": self.visite.pk})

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
        url = reverse("paiements:payer_ticket_especes", kwargs={"ticket_id": self.ticket.pk})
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
        self.assertEqual(paiement.mode_paiement, Paiement.ModePaiement.ESPECES)
        self.assertEqual(paiement.caissier, self.caissier)
        self.assertEqual(paiement.montant_paye, Decimal("5000.00"))
        self.assertEqual(paiement.monnaie_rendue, Decimal("2000.00"))

        self.ticket.refresh_from_db()
        self.visite.refresh_from_db()
        self.assertEqual(self.ticket.statut, Ticket.Statut.PAYE)
        self.assertTrue(self.visite.est_payee)

    def test_refus_paiement_montant_inferieur_et_double_paiement(self):
        url = reverse("paiements:payer_ticket_especes", kwargs={"ticket_id": self.ticket.pk})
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
        url = reverse("paiements:payer_ticket_especes", kwargs={"ticket_id": self.ticket.pk})
        self.client.force_login(self.receptionniste)
        reponse = self.client.get(url)
        self.assertEqual(reponse.status_code, 403)


class PaiementMobileMoneyTest(TestCase):
    def setUp(self):
        self.caissier = User.objects.create_user(
            username="caissier_t26",
            password="Password123!",
            role=User.Role.CAISSIER,
        )
        self.receptionniste = User.objects.create_user(
            username="recep_t26",
            password="Password123!",
            role=User.Role.RECEPTIONNISTE,
        )
        self.patient = Patient.objects.create(
            nom="Traore",
            prenom="Issa",
            sexe=Patient.Sexe.MASCULIN,
            age_declare=29,
            cree_par=self.receptionniste,
        )
        self.visite = Visite.objects.create(
            patient=self.patient,
            service=Visite.Service.CONSULTATION,
            agent_accueil=self.receptionniste,
        )
        self.prestation = Prestation.objects.create(
            code="CONS_MM",
            libelle="Consultation Mobile Money",
            service=Visite.Service.CONSULTATION,
            tarif=Decimal("2000.00"),
        )
        self.ticket1 = Ticket.objects.create(
            patient=self.patient,
            visite=self.visite,
            prestation=self.prestation,
            cree_par=self.caissier,
        )
        self.ticket2 = Ticket.objects.create(
            patient=self.patient,
            visite=self.visite,
            prestation=self.prestation,
            cree_par=self.caissier,
        )

    def test_paiement_mobile_money_confirme_genere_reference_transaction_unique(self):
        self.client.force_login(self.caissier)
        date_str = timezone.localtime().strftime("%Y-%m-%dT%H:%M")

        res1 = self.client.post(
            reverse("paiements:payer_ticket_mobile_money", kwargs={"ticket_id": self.ticket1.pk}),
            {
                "operateur_mobile_money": Paiement.OperateurMobileMoney.ORANGE_MONEY,
                "telephone_payeur": "76112233",
                "montant_paye": "2000.00",
                "statut_transaction": Paiement.StatutTransaction.CONFIRME,
                "date_paiement": date_str,
            },
        )
        self.assertEqual(res1.status_code, 302)

        res2 = self.client.post(
            reverse("paiements:payer_ticket_mobile_money", kwargs={"ticket_id": self.ticket2.pk}),
            {
                "operateur_mobile_money": Paiement.OperateurMobileMoney.MOOV_MONEY,
                "telephone_payeur": "66445566",
                "montant_paye": "2000.00",
                "statut_transaction": Paiement.StatutTransaction.CONFIRME,
                "date_paiement": date_str,
            },
        )
        self.assertEqual(res2.status_code, 302)

        p1 = Paiement.objects.get(ticket=self.ticket1)
        p2 = Paiement.objects.get(ticket=self.ticket2)

        self.assertEqual(p1.mode_paiement, Paiement.ModePaiement.MOBILE_MONEY)
        self.assertTrue(p1.reference_transaction.startswith("MM-"))
        self.assertTrue(p2.reference_transaction.startswith("MM-"))
        self.assertNotEqual(p1.reference_transaction, p2.reference_transaction)
        self.assertNotEqual(p1.reference_recu, p2.reference_recu)

        self.ticket1.refresh_from_db()
        self.visite.refresh_from_db()
        self.assertEqual(self.ticket1.statut, Ticket.Statut.PAYE)
        self.assertTrue(self.visite.est_payee)

    def test_simulation_mobile_money_echouee_garde_ticket_en_attente(self):
        self.client.force_login(self.caissier)
        date_str = timezone.localtime().strftime("%Y-%m-%dT%H:%M")

        res = self.client.post(
            reverse("paiements:payer_ticket_mobile_money", kwargs={"ticket_id": self.ticket1.pk}),
            {
                "operateur_mobile_money": Paiement.OperateurMobileMoney.WAVE,
                "telephone_payeur": "70998877",
                "montant_paye": "2000.00",
                "statut_transaction": Paiement.StatutTransaction.ECHOUE,
                "date_paiement": date_str,
            },
        )
        self.assertEqual(res.status_code, 302)

        paiement = Paiement.objects.get(ticket=self.ticket1)
        self.assertEqual(paiement.statut_transaction, Paiement.StatutTransaction.ECHOUE)
        self.assertTrue(paiement.reference_transaction.startswith("MM-"))

        self.ticket1.refresh_from_db()
        self.visite.refresh_from_db()
        self.assertEqual(self.ticket1.statut, Ticket.Statut.EN_ATTENTE)
        self.assertFalse(self.visite.est_payee)