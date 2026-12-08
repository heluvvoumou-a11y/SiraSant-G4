import re
from django.conf import settings
from django.db import IntegrityError, models, transaction
from django.utils import timezone


DOSSIER_REGEX = re.compile(r"^BKD-\d{4}-\d{5,}$")


class SequenceDossier(models.Model):
    prefixe = models.CharField(max_length=10, default="BKD")
    annee = models.PositiveIntegerField()
    dernier_numero = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = [("prefixe", "annee")]
        verbose_name = "Séquence de dossier"
        verbose_name_plural = "Séquences de dossiers"

    def __str__(self):
        return f"{self.prefixe}-{self.annee} ({self.dernier_numero})"


class Patient(models.Model):

    class Sexe(models.TextChoices):
        MASCULIN = "M", "Masculin"
        FEMININ = "F", "Féminin"

    numero_dossier = models.CharField(
        max_length=25,
        unique=True,
        editable=False,
        db_index=True,
        verbose_name="Numéro de dossier",
    )
    nom = models.CharField(max_length=100, verbose_name="Nom")
    prenom = models.CharField(max_length=100, verbose_name="Prénom")
    sexe = models.CharField(
        max_length=1,
        choices=Sexe.choices,
        verbose_name="Sexe",
    )
    date_naissance = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de naissance",
    )
    age_declare = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="Âge déclaré (si date inconnue)",
    )
    telephone = models.CharField(
        max_length=30,
        blank=True,
        default="",
        verbose_name="Téléphone",
    )
    adresse_quartier = models.CharField(
        max_length=200,
        blank=True,
        default="",
        verbose_name="Adresse / Quartier",
    )
    personne_contact_nom = models.CharField(
        max_length=120,
        blank=True,
        default="",
        verbose_name="Personne à contacter (nom)",
    )
    personne_contact_telephone = models.CharField(
        max_length=30,
        blank=True,
        default="",
        verbose_name="Personne à contacter (téléphone)",
    )
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="patients_crees",
        verbose_name="Créé par",
    )
    date_creation = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création",
    )
    date_mise_a_jour = models.DateTimeField(
        auto_now=True,
        verbose_name="Dernière mise à jour",
    )

    class Meta:
        ordering = ["-date_creation"]
        verbose_name = "Patient"
        verbose_name_plural = "Patients"

    def __str__(self):
        return f"{self.numero_dossier} - {self.nom.upper()} {self.prenom}"

    @classmethod
    def generer_numero_dossier(cls, annee=None, prefixe="BKD"):
        annee_cible = annee or timezone.localdate().year
        with transaction.atomic():
            seq, _ = SequenceDossier.objects.select_for_update().get_or_create(
                prefixe=prefixe,
                annee=annee_cible,
                defaults={"dernier_numero": 0},
            )
            seq.dernier_numero += 1
            seq.save(update_fields=["dernier_numero"])
            return f"{prefixe}-{annee_cible:04d}-{seq.dernier_numero:05d}"

    def save(self, *args, **kwargs):
        if not self.numero_dossier:
            for _ in range(5):
                self.numero_dossier = self.generer_numero_dossier()
                try:
                    with transaction.atomic():
                        return super().save(*args, **kwargs)
                except IntegrityError:
                    self.numero_dossier = ""
            raise IntegrityError("Impossible de générer un numéro de dossier unique.")
        return super().save(*args, **kwargs)


class Visite(models.Model):

    class Service(models.TextChoices):
        CONSULTATION = "CONSULTATION", "Consultation générale"
        CPN = "CPN", "Consultation prénatale (CPN)"
        VACCINATION = "VACCINATION", "Vaccination"
        SOINS = "SOINS", "Soins infirmiers"
        URGENCE = "URGENCE", "Urgence"

    class Statut(models.TextChoices):
        EN_ATTENTE = "EN_ATTENTE", "En attente"
        EN_COURS = "EN_COURS", "En cours"
        TERMINEE = "TERMINEE", "Terminée"
        ANNULEE = "ANNULEE", "Annulée"

    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name="visites",
        verbose_name="Patient",
    )
    date_heure = models.DateTimeField(
        default=timezone.now,
        verbose_name="Date et heure de visite",
    )
    service = models.CharField(
        max_length=30,
        choices=Service.choices,
        verbose_name="Service demandé",
    )
    statut = models.CharField(
        max_length=20,
        choices=Statut.choices,
        default=Statut.EN_ATTENTE,
        verbose_name="Statut",
    )
    agent_accueil = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="visites_creees",
        verbose_name="Agent d'accueil",
    )

    class Meta:
        ordering = ["-date_heure", "-id"]
        verbose_name = "Visite"
        verbose_name_plural = "Visites"

    def __str__(self):
        return f"Visite #{self.pk} - {self.patient.numero_dossier} ({self.get_service_display()})"