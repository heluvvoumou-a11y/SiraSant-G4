from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from patients.models import Patient, Visite
from .models import Prestation, Ticket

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