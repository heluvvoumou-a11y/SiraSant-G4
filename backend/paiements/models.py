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


class SequenceRecu(models.Model):
    prefixe = models.CharField(max_length=10, default="REC")
    annee = models.PositiveIntegerField()
    dernier_numero = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = [("prefixe", "annee")]
        verbose_name = "Séquence de reçu"
        verbose_name_plural = "Séquences de reçus"

    def __str__(self):
        return f"{self.prefixe}-{self.annee} ({self.dernier_numero})"


class SequenceTransactionMobileMoney(models.Model):
    prefixe = models.CharField(max_length=10, default="MM")
    annee = models.PositiveIntegerField()
    dernier_numero = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = [("prefixe", "annee")]
        verbose_name = "Séquence de transaction Mobile Money"
        verbose_name_plural = "Séquences de transactions Mobile Money"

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


class Paiement(models.Model):

    class ModePaiement(models.TextChoices):
        ESPECES = "ESPECES", "Espèces"
        MOBILE_MONEY = "MOBILE_MONEY", "Mobile Money"

    class OperateurMobileMoney(models.TextChoices):
        ORANGE_MONEY = "ORANGE_MONEY", "Orange Money"
        MOOV_MONEY = "MOOV_MONEY", "Moov Money"
        WAVE = "WAVE", "Wave"

    class StatutTransaction(models.TextChoices):
        CONFIRME = "CONFIRME", "Confirmé"
        ECHOUE = "ECHOUE", "Échoué"

    reference_recu = models.CharField(
        max_length=25,
        unique=True,
        editable=False,
        db_index=True,
        verbose_name="Référence du reçu",
    )
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.PROTECT,
        related_name="paiements",
        verbose_name="Ticket concerné",
    )
    mode_paiement = models.CharField(
        max_length=20,
        choices=ModePaiement.choices,
        default=ModePaiement.ESPECES,
        verbose_name="Mode de paiement",
    )
    operateur_mobile_money = models.CharField(
        max_length=30,
        choices=OperateurMobileMoney.choices,
        blank=True,
        default="",
        verbose_name="Opérateur Mobile Money",
    )
    telephone_payeur = models.CharField(
        max_length=30,
        blank=True,
        default="",
        verbose_name="Numéro de téléphone payeur",
    )
    reference_transaction = models.CharField(
        max_length=35,
        unique=True,
        null=True,
        blank=True,
        editable=False,
        db_index=True,
        verbose_name="Référence de transaction",
    )
    statut_transaction = models.CharField(
        max_length=20,
        choices=StatutTransaction.choices,
        default=StatutTransaction.CONFIRME,
        verbose_name="Statut de transaction",
    )
    montant_paye = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Montant payé (FCFA)",
    )
    caissier = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="paiements_encaisses",
        verbose_name="Caissier",
    )
    date_paiement = models.DateTimeField(
        default=timezone.now,
        verbose_name="Date et heure de paiement",
    )

    class Meta:
        ordering = ["-date_paiement", "-id"]
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"

    def __str__(self):
        return f"{self.reference_recu} - {self.ticket.numero_ticket} ({self.montant_paye} FCFA)"

    @classmethod
    def generer_reference_recu(cls, annee=None, prefixe="REC"):
        annee_cible = annee or timezone.localdate().year
        with transaction.atomic():
            seq, _ = SequenceRecu.objects.select_for_update().get_or_create(
                prefixe=prefixe,
                annee=annee_cible,
                defaults={"dernier_numero": 0},
            )
            seq.dernier_numero += 1
            seq.save(update_fields=["dernier_numero"])
            return f"{prefixe}-{annee_cible:04d}-{seq.dernier_numero:05d}"

    @classmethod
    def generer_reference_transaction(cls, annee=None, prefixe="MM"):
        annee_cible = annee or timezone.localdate().year
        with transaction.atomic():
            seq, _ = SequenceTransactionMobileMoney.objects.select_for_update().get_or_create(
                prefixe=prefixe,
                annee=annee_cible,
                defaults={"dernier_numero": 0},
            )
            seq.dernier_numero += 1
            seq.save(update_fields=["dernier_numero"])
            return f"{prefixe}-{annee_cible:04d}-{seq.dernier_numero:05d}"

    def clean(self):
        super().clean()
        if self.ticket_id and not self.pk:
            if self.ticket.statut == Ticket.Statut.PAYE:
                raise ValidationError({"ticket": "Ce ticket a déjà été payé."})
            if self.ticket.statut == Ticket.Statut.ANNULE:
                raise ValidationError({"ticket": "Impossible d'encaisser un ticket annulé."})
        if self.montant_paye is not None and self.montant_paye <= Decimal("0.00"):
            raise ValidationError({"montant_paye": "Le montant payé doit être supérieur à zéro."})
        if self.ticket_id and self.montant_paye is not None and self.montant_paye < self.ticket.montant:
            raise ValidationError(
                {
                    "montant_paye": (
                        f"Le montant payé ({self.montant_paye} FCFA) est inférieur "
                        f"au montant du ticket ({self.ticket.montant} FCFA)."
                    )
                }
            )
        if self.mode_paiement == self.ModePaiement.MOBILE_MONEY:
            if not self.operateur_mobile_money:
                raise ValidationError(
                    {"operateur_mobile_money": "Veuillez sélectionner un opérateur Mobile Money."}
                )
            if not (self.telephone_payeur or "").strip():
                raise ValidationError(
                    {"telephone_payeur": "Veuillez saisir le numéro de téléphone du payeur."}
                )

    @property
    def est_confirme(self):
        return self.statut_transaction == self.StatutTransaction.CONFIRME

    @property
    def monnaie_rendue(self):
        if self.mode_paiement != self.ModePaiement.ESPECES or not self.ticket_id or self.montant_paye is None:
            return Decimal("0.00")
        rendu = self.montant_paye - self.ticket.montant
        return rendu if rendu > Decimal("0.00") else Decimal("0.00")

    def save(self, *args, **kwargs):
        if self.montant_paye is None and self.ticket_id:
            self.montant_paye = self.ticket.montant
        if self.telephone_payeur:
            self.telephone_payeur = self.telephone_payeur.strip()
        self.clean()

        with transaction.atomic():
            if not self.reference_recu:
                for _ in range(5):
                    self.reference_recu = self.generer_reference_recu()
                    try:
                        with transaction.atomic():
                            resultat = super().save(*args, **kwargs)
                        break
                    except IntegrityError:
                        self.reference_recu = ""
                else:
                    raise IntegrityError("Impossible de générer une référence de reçu unique.")
            else:
                resultat = super().save(*args, **kwargs)

            if self.mode_paiement == self.ModePaiement.MOBILE_MONEY and not self.reference_transaction:
                for _ in range(5):
                    self.reference_transaction = self.generer_reference_transaction()
                    try:
                        with transaction.atomic():
                            super().save(update_fields=["reference_transaction"])
                        break
                    except IntegrityError:
                        self.reference_transaction = None
                else:
                    raise IntegrityError("Impossible de générer une référence de transaction Mobile Money unique.")

            if self.statut_transaction == self.StatutTransaction.CONFIRME:
                ticket = self.ticket
                if ticket.statut != Ticket.Statut.PAYE:
                    ticket.statut = Ticket.Statut.PAYE
                    ticket.save(update_fields=["statut"])

                visite = ticket.visite
                if not visite.est_payee:
                    visite.est_payee = True
                    visite.save(update_fields=["est_payee"])

            return resultat