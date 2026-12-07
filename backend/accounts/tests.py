from django.test import TestCase
from accounts.models import User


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
        self.assertEqual(len(User.Role.choices), 6)

    def test_affichage_du_role(self):
        user = User.objects.create_user(
            username="infirmier_test",
            password="TestPassword123!",
            role=User.Role.INFIRMIER
        )

        self.assertEqual(user.get_role_display(), "Infirmier")
# Create your tests here.
