import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from accounts.models import User


class Command(BaseCommand):
    help = (
        "Synchronise les groupes Django, les permissions de base par domaine "
        "et le compte de démonstration GERANT_PHARMACIE."
    )

    def handle(self, *args, **options):
        UserModel = get_user_model()
        roles = [role.value for role in User.Role]

        groupes = {
            role: Group.objects.get_or_create(name=role)[0]
            for role in roles
        }

        # Admin : toutes les permissions
        groupes[User.Role.ADMIN.value].permissions.set(Permission.objects.all())

        # Gérant de pharmacie : lecture, création et modification sur le stock
        stock_lecture_ecriture = Permission.objects.filter(
            content_type__app_label="stock",
            codename__startswith=("view_", "add_", "change_"),
        )
        groupes[User.Role.GERANT_PHARMACIE.value].permissions.set(stock_lecture_ecriture)

        # Soins / encadrement : consultation du stock
        stock_consultation = Permission.objects.filter(
            content_type__app_label="stock",
            codename__startswith="view_",
        )
        for role in (
            User.Role.MEDECIN_CHEF.value,
            User.Role.INFIRMIER.value,
            User.Role.SAGE_FEMME.value,
        ):
            groupes[role].permissions.set(stock_consultation)

        # Réceptionniste : gestion courante des patients (sans suppression)
        patients_droits = Permission.objects.filter(
            content_type__app_label="patients",
            codename__startswith=("view_", "add_", "change_"),
        )
        groupes[User.Role.RECEPTIONNISTE.value].permissions.set(patients_droits)

        # Caissier : consultation et enregistrement des paiements
        paiements_droits = Permission.objects.filter(
            content_type__app_label="paiements",
            codename__startswith=("view_", "add_"),
        )
        groupes[User.Role.CAISSIER.value].permissions.set(paiements_droits)

        # Compte de démonstration gérant de pharmacie
        username = os.getenv("DEMO_PHARMACIE_USER", "gerant.pharmacie")
        email = os.getenv("DEMO_PHARMACIE_EMAIL", "pharmacie.demo@sirasante.local")
        password = os.getenv("DEMO_PHARMACIE_PASSWORD", "PharmaDemo@2026")

        compte_demo, created = UserModel.objects.get_or_create(
            username=username,
            defaults={
                "email": email,
                "is_active": True,
                "role": User.Role.GERANT_PHARMACIE.value,
            },
        )
        compte_demo.role = User.Role.GERANT_PHARMACIE.value
        compte_demo.is_active = True
        if created:
            compte_demo.set_password(password)
        compte_demo.save()
        compte_demo.groups.set([groupes[User.Role.GERANT_PHARMACIE.value]])

        etat = "créé" if created else "vérifié et synchronisé"
        self.stdout.write(
            self.style.SUCCESS(
                f"Groupes synchronisés ; compte démo '{username}' {etat}."
            )
        )
