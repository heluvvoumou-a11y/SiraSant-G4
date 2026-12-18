from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from patients.models import Patient
from .models import Medicament, MouvementStock

User = get_user_model()


class StockMedicamentsTest(TestCase):
    def setUp(self):
        self.infirmier = User.objects.create_user(
            username="infirmier_us12",
            password="Password123!",
            role=User.Role.INFIRMIER,
        )
        self.medecin_chef = User.objects.create_user(
            username="chef_us12",
            password="Password123!",
            role=User.Role.MEDECIN_CHEF,
        )
        self.receptionniste = User.objects.create_user(
            username="recep_us12",
            password="Password123!", 
            role=User.Role.RECEPTIONNISTE,
        )
        self.caissier = User.objects.create_user(
            username="caissier_us12",
            password="Password123!",
            role=User.Role.CAISSIER,
        )

        self.patient = Patient.objects.create(
            nom="Kamara",
            prenom="Awa",
            sexe=Patient.Sexe.FEMININ,
            age_declare=27,
            cree_par=self.receptionniste,
        )

        self.medicament = Medicament.objects.create(
            code="PARA500",
            nom="Paracétamol 500 mg",
            unite="comprimé",
            quantite_stock=20,
            seuil_alerte=5,
        )

    def test_entree_et_sortie_mettent_a_jour_automatiquement_le_stock(self):
        entree = MouvementStock.objects.create(
            medicament=self.medicament,
            type_mouvement=MouvementStock.TypeMouvement.ENTREE,
            quantite=30,
            motif="Approvisionnement dépôt",
            effectue_par=self.infirmier,
        )
        self.medicament.refresh_from_db()
        self.assertEqual(entree.quantite_avant, 20)
        self.assertEqual(entree.quantite_apres, 50)
        self.assertEqual(self.medicament.quantite_stock, 50)

        sortie = MouvementStock.objects.create(
            medicament=self.medicament,
            type_mouvement=MouvementStock.TypeMouvement.SORTIE,
            quantite=15,
            patient=self.patient,
            motif="Ordonnance consultation",
            effectue_par=self.medecin_chef,
        )
        self.medicament.refresh_from_db()
        self.assertEqual(sortie.quantite_avant, 50)
        self.assertEqual(sortie.quantite_apres, 35)
        self.assertEqual(self.medicament.quantite_stock, 35)

    def test_empeche_stock_negatif_modele_et_vue(self):
        with self.assertRaises(ValidationError):
            MouvementStock.objects.create(
                medicament=self.medicament,
                type_mouvement=MouvementStock.TypeMouvement.SORTIE,
                quantite=50,
                effectue_par=self.infirmier,
            )

        self.medicament.refresh_from_db()
        self.assertEqual(self.medicament.quantite_stock, 20)

        self.client.force_login(self.infirmier)
        date_str = timezone.localtime().strftime("%Y-%m-%dT%H:%M")
        reponse = self.client.post(
            reverse("stock:sortie_stock"),
            {
                "medicament": self.medicament.pk,
                "type_mouvement": MouvementStock.TypeMouvement.SORTIE,
                "quantite": "25",
                "patient": self.patient.pk,
                "motif": "Tentative dépassement",
                "date_mouvement": date_str,
            },
        )
        self.assertEqual(reponse.status_code, 200)
        self.medicament.refresh_from_db()
        self.assertEqual(self.medicament.quantite_stock, 20)
        self.assertEqual(MouvementStock.objects.count(), 0)

    def test_empeche_delivrance_et_mouvements_par_roles_non_autorises(self):
        urls = [
            reverse("stock:tableau_bord"),
            reverse("stock:entree_stock"),
            reverse("stock:sortie_stock"),
        ]

        for utilisateur in [self.receptionniste, self.caissier]:
            self.client.force_login(utilisateur)
            for url in urls:
                reponse = self.client.get(url)
                self.assertEqual(reponse.status_code, 403)

            date_str = timezone.localtime().strftime("%Y-%m-%dT%H:%M")
            res_post = self.client.post(
                reverse("stock:sortie_stock"),
                {
                    "medicament": self.medicament.pk,
                    "type_mouvement": MouvementStock.TypeMouvement.SORTIE,
                    "quantite": "2",
                    "date_mouvement": date_str,
                },
            )
            self.assertEqual(res_post.status_code, 403)

        self.medicament.refresh_from_db()
        self.assertEqual(self.medicament.quantite_stock, 20)
        self.assertEqual(MouvementStock.objects.count(), 0)