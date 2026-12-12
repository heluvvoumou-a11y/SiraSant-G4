from datetime import date
from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from patients.models import Patient


class Command(BaseCommand):
    help = "Crée les comptes et les patients fictifs de démonstration."

    comptes_demo = [
        {
            "username": "demo_admin",
            "email": "demo_admin@sirasante.test",
            "first_name": "Admin",
            "last_name": "Demo",
            "role": "ADMIN",
        },
        {
            "username": "demo_medecin",
            "email": "demo_medecin@sirasante.test",
            "first_name": "Mariam",
            "last_name": "Demo",
            "role": "MEDECIN_CHEF",
        },
        {
            "username": "demo_infirmier",
            "email": "demo_infirmier@sirasante.test",
            "first_name": "Moussa",
            "last_name": "Demo",
            "role": "INFIRMIER",
        },
        {
            "username": "demo_sage_femme",
            "email": "demo_sage_femme@sirasante.test",
            "first_name": "Aminata",
            "last_name": "Demo",
            "role": "SAGE_FEMME",
        },
        {
            "username": "demo_reception",
            "email": "demo_reception@sirasante.test",
            "first_name": "Fatoumata",
            "last_name": "Demo",
            "role": "RECEPTIONNISTE",
        },
        {
            "username": "demo_caissier",
            "email": "demo_caissier@sirasante.test",
            "first_name": "Ibrahim",
            "last_name": "Demo",
            "role": "CAISSIER",
        },
    ]

    patients_demo = [
        ("TRAORE", "Aminata", "F", date(1998, 4, 12), 28),
        ("DIALLO", "Mariam", "F", date(2001, 7, 5), 24),
        ("KONE", "Moussa", "M", date(1995, 2, 18), 31),
        ("TOURE", "Fatoumata", "F", date(1989, 9, 23), 37),
        ("COULIBALY", "Ibrahim", "M", date(2005, 1, 10), 21),
        ("SANGARE", "Aïssata", "F", date(1992, 11, 3), 34),
        ("KEITA", "Mamadou", "M", date(1999, 6, 15), 46),
        ("SIDIBE", "Oumou", "F", date(2010, 3, 8), 16),
        ("DIARRA", "Boubacar", "M", date(1975, 12, 20), 50),
        ("MAIGA", "Hawa", "F", date(2000, 8, 30), 26),
    ]

    def handle(self, *args, **options):
        comptes_a_creer = []

        for donnees in self.comptes_demo:
            utilisateur = User.objects.filter(
                username=donnees["username"]
            ).first()

            if utilisateur:
                if utilisateur.role != donnees["role"]:
                    raise CommandError(
                        f"Le compte {donnees['username']} existe "
                        "mais possède un rôle différent. "
                        "Aucune modification n'a été effectuée."
                    )
                self.stdout.write(
                    f"Compte déjà présent : {donnees['username']}"
                )
            else:
                comptes_a_creer.append(donnees)

        mot_de_passe = None

        if comptes_a_creer:
            mot_de_passe = getpass(
                "Choisis un mot de passe pour les nouveaux comptes de démonstration : "
            )
            confirmation = getpass("Confirme le mot de passe : ")

            if mot_de_passe != confirmation:
                raise CommandError("Les deux mots de passe ne correspondent pas.")

            try:
                validate_password(mot_de_passe)
            except ValidationError as erreur:
                raise CommandError(
                    "Mot de passe non accepté : " + "; ".join(erreur.messages)
                )

        patients_crees = 0
        patients_existants = 0
        comptes_crees = 0

        with transaction.atomic():
            for donnees in comptes_a_creer:
                User.objects.create_user(
                    username=donnees["username"],
                    email=donnees["email"],
                    first_name=donnees["first_name"],
                    last_name=donnees["last_name"],
                    role=donnees["role"],
                    password=mot_de_passe,
                )
                comptes_crees += 1

            reception = User.objects.filter(
                username="demo_reception",
                role="RECEPTIONNISTE",
            ).first()

            for nom, prenom, sexe, naissance, age in self.patients_demo:
                existe = Patient.objects.filter(
                    nom=nom,
                    prenom=prenom,
                    sexe=sexe,
                    date_naissance=naissance,
                    adresse_quartier="Données fictives - Démonstration",
                ).exists()

                if existe:
                    patients_existants += 1
                    continue

                Patient.objects.create(
                    nom=nom,
                    prenom=prenom,
                    sexe=sexe,
                    date_naissance=naissance,
                    age_declare=age,
                    adresse_quartier="Données fictives - Démonstration",
                    cree_par=reception,
                )
                patients_crees += 1

        self.stdout.write(self.style.SUCCESS(
            f"Terminé : {comptes_crees} compte(s) créé(s), "
            f"{patients_crees} patient(s) créé(s), "
            f"{patients_existants} patient(s) déjà présent(s)."
        ))