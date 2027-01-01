import re
from datetime import timedelta
from django.conf import settings
from django.core.exceptions import ValidationError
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
    est_payee = models.BooleanField(
        default=False,
        verbose_name="Visite payée",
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
        etat_paiement = "Payée" if self.est_payee else ("Urgence" if self.service == self.Service.URGENCE else "Non payée")
        return f"Visite #{self.pk} - {self.patient.numero_dossier} ({self.get_service_display()} - {etat_paiement})"

    @property
    def est_autorisee_consultation(self):
        return bool(self.est_payee or self.service == self.Service.URGENCE)


class RendezVousCPN(models.Model):

    class Statut(models.TextChoices):
        PLANIFIE = "PLANIFIE", "Planifié"
        HONORE = "HONORE", "Honoré"
        REPORTE = "REPORTE", "Reporté"
        MANQUE = "MANQUE", "Non honoré"

    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name="rendez_vous_cpn",
        verbose_name="Patiente",
    )
    visite_origine = models.ForeignKey(
        Visite,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cpn_programmes",
        verbose_name="Visite d'origine",
    )
    numero_cpn = models.PositiveSmallIntegerField(
        default=1,
        verbose_name="Numéro de CPN",
    )
    date_prevue = models.DateField(
        verbose_name="Date prévue de la CPN",
    )
    prochaine_date_proposee = models.DateField(
        null=True,
        blank=True,
        verbose_name="Prochaine date CPN proposée",
    )
    statut = models.CharField(
        max_length=20,
        choices=Statut.choices,
        default=Statut.PLANIFIE,
        verbose_name="Statut du rendez-vous",
    )
    observations = models.TextField(
        blank=True,
        default="",
        verbose_name="Observations",
    )
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cpn_programmes",
        verbose_name="Programmé par",
    )
    date_creation = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création",
    )
    date_reelle = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date réelle du rendez-vous",
    )

    class Meta:
        ordering = ["-date_prevue", "-id"]
        verbose_name = "Rendez-vous CPN"
        verbose_name_plural = "Rendez-vous CPN"

    def __str__(self):
        return f"CPN {self.numero_cpn} - {self.patient.numero_dossier} ({self.date_prevue})"

    @staticmethod
    def proposer_prochaine_date(date_reference, delai_jours=28):
        if not date_reference:
            return None
        return date_reference + timedelta(days=delai_jours)

    def save(self, *args, **kwargs):
        if self.date_prevue and not self.prochaine_date_proposee:
            self.prochaine_date_proposee = self.proposer_prochaine_date(self.date_prevue)
        return super().save(*args, **kwargs)

    @property
    def statut_suivi(self):
        aujourd_hui = timezone.localdate()
        if self.date_reelle:
            if self.date_reelle <= self.date_prevue:
                return "HONORE"
            return "EN_RETARD"
        if self.date_prevue and self.date_prevue < aujourd_hui:
            return "NON_HONORE"
        return "PLANIFIE"

    @property
    def statut_suivi_libelle(self):
        libelles = {
            "HONORE": "Honoré",
            "EN_RETARD": "En retard",
            "NON_HONORE": "Non honoré",
            "PLANIFIE": "Planifié",
        }
        return libelles.get(self.statut_suivi, self.statut_suivi)


class Consultation(models.Model):

    class Statut(models.TextChoices):
        BROUILLON = "BROUILLON", "Brouillon"
        VALIDEE = "VALIDEE", "Validée"

    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name="consultations",
        verbose_name="Patient",
    )
    visite = models.ForeignKey(
        Visite,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="consultations",
        verbose_name="Visite associée",
    )
    motif = models.CharField(
        max_length=255,
        verbose_name="Motif de consultation",
    )
    poids = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Poids (kg)",
    )
    temperature = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        verbose_name="Température (°C)",
    )
    tension = models.CharField(
        max_length=20,
        blank=True,
        default="",
        verbose_name="Tension artérielle",
    )
    exception_urgence = models.BooleanField(
        default=False,
        verbose_name="Exception d'urgence (dispense de paiement préalable)",
    )
    engagement_paiement_differe = models.TextField(
        blank=True,
        default="",
        verbose_name="Engagement de paiement différé (urgence)",
    )
    autorise_differe_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="consultations_differe_autorisees",
        verbose_name="Paiement différé autorisé par",
    )
    date_autorisation_differe = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date d'autorisation du paiement différé",
    )
    diagnostic = models.TextField(
        blank=True,
        default="",
        verbose_name="Diagnostic",
    )
    traitement = models.TextField(
        blank=True,
        default="",
        verbose_name="Traitement / Prescription",
    )
    statut = models.CharField(
        max_length=20,
        choices=Statut.choices,
        default=Statut.BROUILLON,
        verbose_name="Statut",
    )
    medecin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="consultations_realisees",
        verbose_name="Soignant / Médecin",
    )
    date_consultation = models.DateTimeField(
        default=timezone.now,
        verbose_name="Date de consultation",
    )
    date_validation = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de validation",
    )
    valide_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="consultations_validees",
        verbose_name="Validée par",
    )

    class Meta:
        ordering = ["-date_consultation", "-id"]
        verbose_name = "Consultation"
        verbose_name_plural = "Consultations"

    def __str__(self):
        return f"Consultation #{self.pk} - {self.patient.numero_dossier} ({self.get_statut_display()})"

    def clean(self):
        erreurs = {}

        if not (self.motif or "").strip():
            erreurs["motif"] = "Le motif de consultation est obligatoire."

        if self.poids is not None and self.poids <= 0:
            erreurs["poids"] = "Le poids doit être supérieur à 0 kg."

        if self.temperature is not None and not (30.0 <= float(self.temperature) <= 45.0):
            erreurs["temperature"] = "La température doit être comprise entre 30,0 °C et 45,0 °C."

        if self.statut == self.Statut.VALIDEE and not (self.diagnostic or "").strip():
            erreurs["diagnostic"] = "Le diagnostic est obligatoire pour valider une consultation."

        if erreurs:
            raise ValidationError(erreurs)

    def valider(self):
        self.statut = self.Statut.VALIDEE
        if not self.date_validation:
            self.date_validation = timezone.now()
        self.save(update_fields=["statut", "date_validation"])

    def save(self, *args, **kwargs):
        if self.pk:
            original = type(self).objects.filter(pk=self.pk).first()
            if original and original.statut == self.Statut.VALIDEE:
                update_fields = kwargs.get("update_fields")
                champs_verrouilles = (
                    "patient_id",
                    "visite_id",
                    "motif",
                    "poids",
                    "temperature",
                    "tension",
                    "exception_urgence",
                    "engagement_paiement_differe",
                    "diagnostic",
                    "traitement",
                    "statut",
                )
                modifie = any(
                    getattr(original, champ) != getattr(self, champ)
                    for champ in champs_verrouilles
                )
                autorise_validation = (
                    update_fields is not None
                    and set(update_fields).issubset({"statut", "date_validation", "valide_par"})
                )
                if modifie and not autorise_validation:
                    raise ValidationError(
                        "Une consultation validée ne peut pas être modifiée directement. Ajoutez un avenant."
                    )
        return super().save(*args, **kwargs)


class AvenantConsultation(models.Model):
    consultation_originale = models.ForeignKey(
        Consultation,
        on_delete=models.PROTECT,
        related_name="avenants",
        verbose_name="Consultation originale",
    )
    motif_correction = models.CharField(
        max_length=255,
        verbose_name="Motif de la correction",
    )
    diagnostic_corrige = models.TextField(
        verbose_name="Diagnostic corrigé",
    )
    traitement_corrige = models.TextField(
        blank=True,
        default="",
        verbose_name="Traitement corrigé",
    )
    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="avenants_consultations",
        verbose_name="Médecin-chef auteur",
    )
    date_avenant = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de l'avenant",
    )

    class Meta:
        ordering = ["date_avenant", "id"]
        verbose_name = "Avenant de consultation"
        verbose_name_plural = "Avenants de consultation"

    def __str__(self):
        return f"Avenant #{self.pk} sur Consultation #{self.consultation_originale_id}"