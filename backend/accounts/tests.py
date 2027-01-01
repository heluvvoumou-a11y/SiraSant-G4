from django.contrib.messages.storage.fallback import FallbackStorage
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, TestCase, override_settings
from django.urls import path
from rest_framework.test import APIClient

from accounts.models import User
from accounts.permissions import (
    accueil_et_soins_requis,
    admin_requis,
    caisse_requis,
    medecin_chef_requis,
    roles_requis,
)


@admin_requis
def _vue_admin_test(request):
    return HttpResponse("Admin OK")


@accueil_et_soins_requis
def _vue_soins_test(request):
    return HttpResponse("Soins OK")


@caisse_requis
def _vue_caisse_test(request):
    return HttpResponse("Caisse OK")


@medecin_chef_requis
def _vue_medecin_chef_test(request):
    return HttpResponse("Medecin Chef OK")


urlpatterns = [
    path("test-admin/", _vue_admin_test, name="test_admin"),
    path("test-soins/", _vue_soins_test, name="test_soins"),
    path("test-caisse/", _vue_caisse_test, name="test_caisse"),
    path("test-medecin-chef/", _vue_medecin_chef_test, name="test_medecin_chef"),
]


class UserModelTest(TestCase):

    def test_creation_utilisateur_avec_role_par_defaut(self):
        user = User.objects.create_user(
            username="reception_test",
            password="TestPassword123!"
        )

        self.assertEqual(user.role, User.Role.RECEPTIONNISTE)

    def test_creation_utilisateur_avec_role_medecin_chef(self):
        user = User.objects.create_user(
            username="medecin_test",
            password="TestPassword123!",
            role=User.Role.MEDECIN_CHEF
        )

        self.assertEqual(user.role, User.Role.MEDECIN_CHEF)

    def test_nombre_de_roles_disponibles(self):
        self.assertEqual(len(User.Role.choices), 7)

    def test_affichage_du_role(self):
        user = User.objects.create_user(
            username="infirmier_test",
            password="TestPassword123!",
            role=User.Role.INFIRMIER
        )

        self.assertEqual(user.get_role_display(), "Infirmier")


@override_settings(DEBUG=False, ROOT_URLCONF=__name__)
class ControleDroitsParRoleTest(TestCase):

    def setUp(self):
        self.factory = RequestFactory()
        self.admin = User.objects.create_user(
            username="admin_user",
            password="Password123!",
            role=User.Role.ADMIN,
        )
        self.caissier = User.objects.create_user(
            username="caissier_user",
            password="Password123!",
            role=User.Role.CAISSIER,
        )
        self.infirmier = User.objects.create_user(
            username="infirmier_user",
            password="Password123!",
            role=User.Role.INFIRMIER,
        )
        self.reception = User.objects.create_user(
            username="reception_user",
            password="Password123!",
            role=User.Role.RECEPTIONNISTE,
        )
        self.medecin_chef = User.objects.create_user(
            username="chef_user",
            password="Password123!",
            role=User.Role.MEDECIN_CHEF,
        )

    def _preparer_requete(self, path_url, user):
        req = self.factory.get(path_url)
        req.user = user
        setattr(req, "session", self.client.session)
        setattr(req, "_messages", FallbackStorage(req))
        return req

    def test_admin_accede_route_admin(self):
        self.client.login(username="admin_user", password="Password123!")
        response = self.client.get("/test-admin/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Admin OK")

    def test_non_admin_refuse_route_admin_avec_403(self):
        self.client.login(username="caissier_user", password="Password123!")
        response = self.client.get("/test-admin/")
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "Accès réservé à l'administrateur.", status_code=403)

    def test_caissier_refuse_sur_soins_mais_autorise_sur_caisse(self):
        self.client.login(username="caissier_user", password="Password123!")

        res_soins = self.client.get("/test-soins/")
        self.assertEqual(res_soins.status_code, 403)
        self.assertContains(res_soins, "Accès refusé : votre rôle ne vous autorise pas à accéder aux dossiers patients.", status_code=403)
        res_caisse = self.client.get("/test-caisse/")
        self.assertEqual(res_caisse.status_code, 200)
        self.assertContains(res_caisse, "Caisse OK")

    def test_reception_autorise_sur_soins_mais_refuse_sur_caisse(self):
        self.client.login(username="reception_user", password="Password123!")

        res_soins = self.client.get("/test-soins/")
        self.assertEqual(res_soins.status_code, 200)
        self.assertContains(res_soins, "Soins OK")

        res_caisse = self.client.get("/test-caisse/")
        self.assertEqual(res_caisse.status_code, 403)

    def test_medecin_chef_accede_page_medecin_chef(self):
        self.client.login(username="chef_user", password="Password123!")
        response = self.client.get("/test-medecin-chef/")
        self.assertEqual(response.status_code, 200)

        self.client.logout()
        self.client.login(username="infirmier_user", password="Password123!")
        response_ko = self.client.get("/test-medecin-chef/")
        self.assertEqual(response_ko.status_code, 403)

    def test_decorateur_roles_requis_leve_permission_denied(self):
        @roles_requis(User.Role.SAGE_FEMME)
        def vue_sage_femme(request):
            return HttpResponse("Sage-femme OK")

        req = self._preparer_requete("/sage-femme/", self.infirmier)
        with self.assertRaises(PermissionDenied):
            vue_sage_femme(req)

class TableauDeBordAPITest(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.admin = User.objects.create_user(
            username="dashboard_admin",
            password="Password123!",
            role=User.Role.ADMIN,
        )

        self.caissier = User.objects.create_user(
            username="dashboard_caissier",
            password="Password123!",
            role=User.Role.CAISSIER,
        )

        self.infirmier = User.objects.create_user(
            username="dashboard_infirmier",
            password="Password123!",
            role=User.Role.INFIRMIER,
        )

        self.reception = User.objects.create_user(
            username="dashboard_reception",
            password="Password123!",
            role=User.Role.RECEPTIONNISTE,
        )

        self.medecin_chef = User.objects.create_user(
            username="dashboard_chef",
            password="Password123!",
            role=User.Role.MEDECIN_CHEF,
        )

    def obtenir_dashboard(self, utilisateur):
        self.client.force_authenticate(user=utilisateur)
        return self.client.get("/api/dashboard/")

    def test_utilisateur_non_connecte_refuse(self):
        response = self.client.get("/api/dashboard/")
        self.assertIn(response.status_code, [401, 403])

    def test_caissier_accede_aux_indicateurs_de_caisse(self):
        response = self.obtenir_dashboard(self.caissier)

        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.data["tickets_en_attente"])
        self.assertIsNotNone(response.data["recettes_jour_fcfa"])
        self.assertIsNone(response.data["medicaments_en_alerte"])
        self.assertIsNone(response.data["mouvements_stock_jour"])

    def test_infirmier_accede_aux_indicateurs_de_stock(self):
        response = self.obtenir_dashboard(self.infirmier)

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["tickets_en_attente"])
        self.assertIsNone(response.data["recettes_jour_fcfa"])
        self.assertIsNotNone(response.data["medicaments_en_alerte"])
        self.assertIsNotNone(response.data["mouvements_stock_jour"])

    def test_receptionniste_accede_aux_tickets_uniquement(self):
        response = self.obtenir_dashboard(self.reception)

        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.data["tickets_en_attente"])
        self.assertIsNone(response.data["recettes_jour_fcfa"])
        self.assertIsNone(response.data["medicaments_en_alerte"])

    def test_medecin_chef_accede_aux_indicateurs_autorises(self):
        response = self.obtenir_dashboard(self.medecin_chef)

        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.data["tickets_en_attente"])
        self.assertIsNotNone(response.data["recettes_jour_fcfa"])
        self.assertIsNotNone(response.data["medicaments_en_alerte"])

    def test_administrateur_accede_a_tous_les_indicateurs(self):
        response = self.obtenir_dashboard(self.admin)

        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.data["tickets_en_attente"])
        self.assertIsNotNone(response.data["recettes_jour_fcfa"])
        self.assertIsNotNone(response.data["medicaments_en_alerte"])
        self.assertIsNotNone(response.data["mouvements_stock_jour"])