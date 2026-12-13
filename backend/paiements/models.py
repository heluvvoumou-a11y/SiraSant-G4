from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, models, transaction
from django.utils import timezone

from patients.models import Patient, Visite


class SequenceTicket(models.Model):
    prefixe = models.CharField(max_length=10, default="TCK")
    annee = models.PositiveIntegerField()
    dernier_numero = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = [("prefixe", "annee")]
        verbose_name = "Séquence de ticket"
        verbose_name_plural = "Séquences de tickets"

    def __str__(self):
        return f"{self.prefixe}-{self.annee} ({self.dernier_numero})"


class Prestation(models.Model):
    PRESTATIONS_PAR_DEFAUT = [
        ("CONS_GEN", "Consultation générale", Visite.Service.CONSULTATION, Decimal("1000.00")),
        ("CONS_CPN", "Consultation prénatale (CPN)", Visite.Service.CPN, Decimal("500.00")),
        ("VACCIN", "Vaccination", Visite.Service.VACCINATION, Decimal("500.00")),
        ("SOINS_INF", "Soins infirmiers / Pansement", Visite.Service.SOINS, Decimal("1500.00")),
        ("URGENCE_PEC", "Prise en charge urgence", Visite.Service.URGENCE, Decimal("2000.00")),
    ]

    code = models.CharField(
        max_length=30,
        unique=True,
        verbose_name="Code prestation",
    )
    libelle = models.CharField(
        max_length=150,
        verbose_name="Libellé de la prestation",
    )
    service = models.CharField(
        max_length=30,
        choices=Visite.Service.choices,
        blank=True,
        default="",
        verbose_name="Service associé",
    )
    tarif = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Tarif (FCFA)",
    )
    actif = models.BooleanField(
        default=True,
        verbose_name="Prestation active",
    )

    class Meta:
        ordering = ["code", "libelle"]
        verbose_name = "Prestation"
        verbose_name_plural = "Prestations"

    def __str__(self):
        return f"{self.code} - {self.libelle} ({self.tarif} FCFA)"

    @classmethod
    def assurer_prestations_par_defaut(cls):
        for code, libelle, service, tarif in cls.PRESTATIONS_PAR_DEFAUT:
            cls.objects.get_or_create(
                code=code,
                defaults={
                    "libelle": libelle,
                    "service": service,
                    "tarif": tarif,
                    "actif": True,
                },
            )


class Ticket(models.Model):

    class Statut(models.TextChoices):
        EN_ATTENTE = "EN_ATTENTE", "En attente de paiement"
        PAYE = "PAYE", "Payé"
        ANNULE = "ANNULE", "Annulé"

    numero_ticket = models.CharField(
        max_length=25,
        unique=True,
        editable=False,
        db_index=True,
        verbose_name="Numéro de ticket",
    )
    patient = models.ForeignKey(
        Patient,
        on_delete=models.PROTECT,
        related_name="tickets",
        verbose_name="Patient",
    )
    visite = models.ForeignKey(
        Visite,
        on_delete=models.PROTECT,
        related_name="tickets",
        verbose_name="Visite associée",
    )
    prestation = models.ForeignKey(
        Prestation,
        on_delete=models.PROTECT,
        related_name="tickets",
        verbose_name="Prestation",
    )
    montant = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        editable=False,
        verbose_name="Montant appliqué (FCFA)",
    )
    statut = models.CharField(
        max_length=20,
        choices=Statut.choices,
        default=Statut.EN_ATTENTE,
        verbose_name="Statut du ticket",
    )
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tickets_crees",
        verbose_name="Créé par",
    )
    date_creation = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création",
    )

    class Meta:
        ordering = ["-date_creation", "-id"]
        verbose_name = "Ticket"
        verbose_name_plural = "Tickets"

    def __str__(self):
        return f"{self.numero_ticket} - {self.patient.numero_dossier} ({self.montant} FCFA)"

    def clean(self):
        super().clean()
        if self.visite_id and self.patient_id and self.visite.patient_id != self.patient_id:
            raise ValidationError(
                {"visite": "La visite sélectionnée n'appartient pas au patient choisi."}
            )
        if self.prestation_id and self.prestation.tarif < 0:
            raise ValidationError(
                {"prestation": "Le tarif de la prestation ne peut pas être négatif."}
            )

    @classmethod
    def generer_numero_ticket(cls, annee=None, prefixe="TCK"):
        annee_cible = annee or timezone.localdate().year
        with transaction.atomic():
            seq, _ = SequenceTicket.objects.select_for_update().get_or_create(
                prefixe=prefixe,
                annee=annee_cible,
                defaults={"dernier_numero": 0},
            )
            seq.dernier_numero += 1
            seq.save(update_fields=["dernier_numero"])
            return f"{prefixe}-{annee_cible:04d}-{seq.dernier_numero:05d}"

    def save(self, *args, **kwargs):
        self.clean()
        if self.prestation_id and self.montant is None:
            self.montant = self.prestation.tarif

        if not self.numero_ticket:
            for _ in range(5):
                self.numero_ticket = self.generer_numero_ticket()
                try:
                    with transaction.atomic():
                        return super().save(*args, **kwargs)
                except IntegrityError:
                    self.numero_ticket = ""
            raise IntegrityError("Impossible de générer un numéro de ticket unique.")

        return super().save(*args, **kwargs)