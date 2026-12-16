from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone
from datetime import timedelta
from patients.models import Patient


class Medicament(models.Model):
    code = models.CharField(
        max_length=30,
        unique=True,
        verbose_name="Code médicament",
    )
    nom = models.CharField(
        max_length=150,
        verbose_name="Nom / DCI / Dosage",
    )
    unite = models.CharField(
        max_length=30,
        default="unité",
        verbose_name="Unité",
    )
    quantite_stock = models.PositiveIntegerField(
        default=0,
        verbose_name="Quantité en stock",
    )
    seuil_alerte = models.PositiveIntegerField(
        default=10,
        verbose_name="Seuil d'alerte",
    )
    actif = models.BooleanField(
        default=True,
        verbose_name="Actif",
    )
    date_creation = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création",
    )

    class Meta:
        ordering = ["nom", "code"]
        verbose_name = "Médicament"
        verbose_name_plural = "Médicaments"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantite_stock__gte=0),
                name="medicament_quantite_stock_non_negative",
            )
        ]

    def __str__(self):
        return f"{self.code} - {self.nom} ({self.quantite_stock} {self.unite})"

    @property
    def est_en_alerte(self):
        return self.quantite_stock <= self.seuil_alerte


class MouvementStock(models.Model):

    class TypeMouvement(models.TextChoices):
        ENTREE = "ENTREE", "Entrée en stock"
        SORTIE = "SORTIE", "Sortie / Délivrance"

    medicament = models.ForeignKey(
        Medicament,
        on_delete=models.PROTECT,
        related_name="mouvements",
        verbose_name="Médicament",
    )
    type_mouvement = models.CharField(
        max_length=15,
        choices=TypeMouvement.choices,
        verbose_name="Type de mouvement",
    )
    quantite = models.PositiveIntegerField(
        verbose_name="Quantité",
    )
    quantite_avant = models.PositiveIntegerField(
        editable=False,
        verbose_name="Stock avant mouvement",
    )
    quantite_apres = models.PositiveIntegerField(
        editable=False,
        verbose_name="Stock après mouvement",
    )
    patient = models.ForeignKey(
        Patient,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="delivrances_medicaments",
        verbose_name="Patient bénéficiaire (délivrance)",
    )
    motif = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="Motif / Fournisseur / Ordonnance",
    )
    effectue_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="mouvements_stock_effectues",
        verbose_name="Effectué par",
    )
    date_mouvement = models.DateTimeField(
        default=timezone.now,
        verbose_name="Date du mouvement",
    )

    class Meta:
        ordering = ["-date_mouvement", "-id"]
        verbose_name = "Mouvement de stock"
        verbose_name_plural = "Mouvements de stock"

    def __str__(self):
        return (
            f"{self.get_type_mouvement_display()} - {self.medicament.code} "
            f"({self.quantite} {self.medicament.unite})"
        )

    def clean(self):
        super().clean()
        if self.quantite is not None and self.quantite <= 0:
            raise ValidationError({"quantite": "La quantité du mouvement doit être supérieure à zéro."})

        if self.medicament_id:
            if not self.medicament.actif and self.type_mouvement == self.TypeMouvement.SORTIE:
                raise ValidationError(
                    {"medicament": "Impossible de délivrer un médicament inactif."}
                )
            if self.type_mouvement == self.TypeMouvement.SORTIE and self.quantite is not None:
                if self.quantite > self.medicament.quantite_stock:
                    raise ValidationError(
                        {
                            "quantite": (
                                f"Stock insuffisant pour {self.medicament.nom} : "
                                f"disponible {self.medicament.quantite_stock}, "
                                f"demandé {self.quantite}."
                            )
                        }
                    )

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValidationError(
                "Un mouvement de stock déjà enregistré ne peut pas être modifié."
            )

        with transaction.atomic():
            medicament_verrouille = Medicament.objects.select_for_update().get(
                pk=self.medicament_id
            )
            self.medicament = medicament_verrouille
            self.clean()

            stock_actuel = medicament_verrouille.quantite_stock
            self.quantite_avant = stock_actuel

            if self.type_mouvement == self.TypeMouvement.ENTREE:
                nouveau_stock = stock_actuel + self.quantite

            elif self.type_mouvement == self.TypeMouvement.SORTIE:
                if self.quantite > stock_actuel:
                    raise ValidationError({
                        "quantite": (
                            f"Stock insuffisant pour {medicament_verrouille.nom} : "
                            f"disponible {stock_actuel}, demandé {self.quantite}."
                        )
                    })

                # Vérifier si ce médicament possède des lots enregistrés.
                lots_existants = LotMedicament.objects.filter(
                    medicament=medicament_verrouille
                ).exists()

                if lots_existants:
                    # Sélectionner les lots disponibles dans l'ordre FEFO.
                    lots = list(
                        LotMedicament.objects.select_for_update().filter(
                            medicament=medicament_verrouille,
                            quantite__gt=0,
                            date_peremption__gte=timezone.localdate(),
                        ).order_by("date_peremption", "id")
                    )

                    quantite_disponible = sum(lot.quantite for lot in lots)

                    if quantite_disponible < self.quantite:
                        raise ValidationError({
                            "quantite": (
                                "Quantité insuffisante dans les lots non périmés. "
                                f"Disponible : {quantite_disponible}, "
                                f"demandé : {self.quantite}."
                            )
                        })

                    # Retirer les quantités en commençant par le lot
                    # dont la date de péremption est la plus proche.
                    reste_a_sortir = self.quantite

                    for lot in lots:
                        if reste_a_sortir <= 0:
                            break

                        quantite_a_retirer = min(
                            lot.quantite,
                            reste_a_sortir,
                        )

                        lot.quantite -= quantite_a_retirer
                        lot.save(update_fields=["quantite"])

                        reste_a_sortir -= quantite_a_retirer

                nouveau_stock = stock_actuel - self.quantite

            else:
                raise ValidationError({
                    "type_mouvement": "Type de mouvement invalide."
                })

            self.quantite_apres = nouveau_stock

            medicament_verrouille.quantite_stock = nouveau_stock
            medicament_verrouille.save(update_fields=["quantite_stock"])

            return super().save(*args, **kwargs)



class LotMedicament(models.Model):
    medicament = models.ForeignKey(
        Medicament,
        on_delete=models.CASCADE,
        related_name="lots",
        verbose_name="Médicament",
    )
    numero_lot = models.CharField(
        max_length=100,
        verbose_name="Numéro de lot",
    )
    quantite = models.PositiveIntegerField(
        default=0,
        verbose_name="Quantité dans le lot",
    )
    date_peremption = models.DateField(
        verbose_name="Date de péremption",
    )
    date_creation = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date d'enregistrement",
    )

    class Meta:
        ordering = ["date_peremption", "id"]
        verbose_name = "Lot de médicament"
        verbose_name_plural = "Lots de médicaments"

    def __str__(self):
        return f"Lot {self.numero_lot} - {self.medicament.code} (exp. {self.date_peremption})"

    @property
    def jours_avant_peremption(self):
        if not self.date_peremption:
            return None
        return (self.date_peremption - timezone.localdate()).days

    @property
    def alerte_peremption_60j(self):
        jours = self.jours_avant_peremption
        if jours is None:
            return False
        return jours < 60