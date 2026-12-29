from django.conf import settings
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
        GERANT_PHARMACIE = "GERANT_PHARMACIE", "Gérant de pharmacie"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.RECEPTIONNISTE,
        verbose_name="Rôle",
    )

    def __str__(self):
        return f"{self.username} - {self.get_role_display()}"


class JournalAction(models.Model):

    class TypeAction(models.TextChoices):
        CREATION_COMPTE = "CREATION_COMPTE", "Création de compte"
        MODIFICATION_ROLE = "MODIFICATION_ROLE", "Modification de rôle"
        CONNEXION = "CONNEXION", "Connexion"
        DECONNEXION = "DECONNEXION", "Déconnexion"
        AUTRE = "AUTRE", "Autre action"

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="actions_journal",
        verbose_name="Utilisateur",
    )
    action = models.CharField(
        max_length=50,
        choices=TypeAction.choices,
        verbose_name="Type d'action",
    )
    cible = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="Cible / Objet concerné",
    )
    details = models.TextField(
        blank=True,
        default="",
        verbose_name="Détails",
    )
    adresse_ip = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="Adresse IP",
    )
    date_action = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de l'action",
    )

    class Meta:
        ordering = ["-date_action"]
        verbose_name = "Journal d'action"
        verbose_name_plural = "Journal des actions"

    def __str__(self):
        auteur = self.utilisateur.username if self.utilisateur else "Système / Inconnu"
        return f"[{self.date_action:%Y-%m-%d %H:%M}] {auteur} - {self.get_action_display()}"