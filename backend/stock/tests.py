from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from patients.models import Patient
from datetime import timedelta
from .models import LotMedicament, Medicament, MouvementStock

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
    def test_gerant_pharmacie_a_acces_aux_vues_stock(self):
        gerant = User.objects.create_user(
            username="gerant_stock",
            password="Password123!",
            role=User.Role.GERANT_PHARMACIE,
        )
        self.client.force_login(gerant)
        for route in (
            "stock:tableau_bord",
            "stock:entree_stock",
            "stock:sortie_stock",
            "stock:alertes",
        ):
            response = self.client.get(reverse(route))
            self.assertEqual(response.status_code, 200)

    def test_sortie_consomme_les_lots_en_fefo(self):
        today = timezone.localdate()
        lot_proche = LotMedicament.objects.create(
            medicament=self.medicament,
            numero_lot="LOT-PROCHE",
            quantite=10,
            date_peremption=today + timedelta(days=15),
        )
        lot_lointain = LotMedicament.objects.create(
            medicament=self.medicament,
            numero_lot="LOT-LOINTAIN",
            quantite=10,
            date_peremption=today + timedelta(days=180),
        )

        MouvementStock.objects.create(
            medicament=self.medicament,
            type_mouvement=MouvementStock.TypeMouvement.SORTIE,
            quantite=12,
            effectue_par=self.infirmier,
        )

        lot_proche.refresh_from_db()
        lot_lointain.refresh_from_db()
        self.medicament.refresh_from_db()
        self.assertEqual(lot_proche.quantite, 0)
        self.assertEqual(lot_lointain.quantite, 8)
        self.assertEqual(self.medicament.quantite_stock, 8)

    def test_alertes_peremption_excluent_les_lots_epuises(self):
        today = timezone.localdate()
        LotMedicament.objects.create(
            medicament=self.medicament,
            numero_lot="LOT-VIDE",
            quantite=0,
            date_peremption=today + timedelta(days=10),
        )
        lot_actif = LotMedicament.objects.create(
            medicament=self.medicament,
            numero_lot="LOT-ACTIF",
            quantite=5,
            date_peremption=today + timedelta(days=20),
        )

        gerant = User.objects.create_user(
            username="gerant_alertes",
            password="Password123!",
            role=User.Role.GERANT_PHARMACIE,
        )
        self.client.force_login(gerant)
        response = self.client.get(reverse("stock:alertes"))
        self.assertEqual(response.status_code, 200)
        lots_ctx = list(response.context["lots_alerte_peremption"])
        self.assertEqual(lots_ctx, [lot_actif])
