from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Administrateur"
        MEDECIN_CHEF = "MEDECIN_CHEF", "Médecin-chef"
        INFIRMIER = "INFIRMIER", "Infirmier"
        SAGE_FEMME = "SAGE_FEMME", "Sage-femme"
        RECEPTIONNISTE = "RECEPTIONNISTE", "Réceptionniste"
        CAISSIER = "CAISSIER", "Caissier"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.RECEPTIONNISTE,
        verbose_name="Rôle"
    )

    def __str__(self):
        return f"{self.username} - {self.get_role_display()}"
