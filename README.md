SiraSanté — CSCOM Benkadi

1. Présentation du projet

SiraSanté est une application de gestion destinée au CSCOM Benkadi. Elle a pour objectif de faciliter la gestion des dossiers des patients, le suivi des visites et l’organisation des accès selon les rôles du personnel.

Ce projet est réalisé dans le cadre d’un travail universitaire en équipe.

2. Fonctionnalités du projet

Le backend comprend actuellement les fonctionnalités suivantes :

* Gestion des utilisateurs et de leurs comptes.
* Gestion des rôles : administrateur, médecin-chef, infirmier, sage-femme, réceptionniste et caissier.
* Création et consultation des dossiers des patients.
* Recherche de patients par numéro de dossier, nom, prénom ou téléphone.
* Filtrage des patients par sexe.
* Enregistrement et consultation des visites.
* Contrôle des accès selon les rôles des utilisateurs.
* Journalisation de certaines actions liées aux comptes utilisateurs, développée dans la branche T16.

3. Technologies utilisées

* Python : langage de programmation du backend.
* Django 6.1.4 : framework utilisé pour développer le backend.
* PostgreSQL : système de gestion de la base de données.
* psycopg 3.3.9 : pilote de connexion à PostgreSQL.
* Flutter et Dart : technologies utilisées pour le client mobile en cours de développement.
* Git et GitHub : outils de gestion du code source et de collaboration.

4. Structure du projet

Le projet est organisé de la manière suivante :

SiraSant-/
│
├── backend/
│   ├── accounts/
│   │   ├── migrations/
│   │   ├── templates/
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── permissions.py
│   │   └── tests.py
│   │
│   ├── patients/
│   │   ├── migrations/
│   │   ├── templates/
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── forms.py
│   │   └── tests.py
│   │
│   ├── config/
│   └── manage.py
│
├── frontend/
│   └── lib/
│       └── main.dart
│
├── diagrammes/
├── documents/
├── maquettes/
└── README.md

5. Installation et configuration du backend

Prérequis

Pour installer et exécuter le backend, il faut disposer de Python, PostgreSQL et Git.

Étape 1 : Récupération du projet

Pour récupérer le projet depuis GitHub, ouvrir un terminal et exécuter les commandes suivantes :

git clone https://github.com/heluvvoumou-a11y/SiraSant-G4.git

cd SiraSant-

Étape 2 : Création de l’environnement virtuel

Accéder au dossier backend :

cd backend

Créer l’environnement virtuel :

py -m venv venv

Activer l’environnement virtuel :

.\venv\Scripts\Activate.ps1

Étape 3 : Installation des dépendances

Mettre à jour pip :

python -m pip install –upgrade pip

Installer Django et les pilotes PostgreSQL :

pip install Django==6.1.4 psycopg==3.3.9 psycopg-binary==3.3.9

Étape 4 : Configuration de la base de données

Créer une base de données PostgreSQL nommée sirasante :

psql -U postgres -c “CREATE DATABASE sirasante;”

Configurer le mot de passe PostgreSQL dans PowerShell :

$env:DB_PASSWORD = “votre_mot_de_passe”

Configurer la clé secrète Django pour l’environnement local :

$env:DJANGO_SECRET_KEY = “votre_cle_secrete”

Remplacer les valeurs d’exemple par les informations locales de chaque développeur. Ne jamais publier les mots de passe ou les clés secrètes sur GitHub.

Étape 5 : Application des migrations

Pour synchroniser la base de données avec les modèles Django, exécuter :

python manage.py migrate

Étape 6 : Création d’un compte administrateur

Pour créer un compte administrateur, exécuter :

python manage.py createsuperuser

Étape 7 : Lancement du serveur

Pour démarrer le serveur de développement Django, exécuter :

python manage.py runserver

Le backend sera accessible à l’adresse suivante :

http://127.0.0.1:8000/

6. Installation et lancement du frontend Flutter

Le dossier frontend contient le projet Flutter. Son développement est en cours. Dans l’état actuel de la branche principale, il contient encore l’application de démonstration initiale de Flutter.

Accéder au dossier frontend :

cd frontend

Installer les dépendances :

flutter pub get

Lancer l’application :

flutter run

7. Exécution des tests

Pour exécuter les tests du backend, accéder au dossier backend puis lancer :

python manage.py test

Pour exécuter les tests du frontend Flutter, accéder au dossier frontend puis lancer :

flutter test

8. Gestion des versions et collaboration

Le projet utilise Git et GitHub pour faciliter le travail en équipe et le suivi des modifications.

Chaque fonctionnalité peut être développée sur une branche dédiée.

Exemple de création d’une branche :

git switch -c feature/nom-de-la-tache

Après les modifications, enregistrer et envoyer le travail sur GitHub avec les commandes suivantes :

git add .

git commit -m “Description de la modification”

git push -u origin feature/nom-de-la-tache

Une Pull Request est ensuite créée afin de permettre la vérification du code par un autre membre de l’équipe avant sa fusion dans la branche principale.

9. Informations sur le projet

Nom du projet : SiraSanté — CSCOM Benkadi

Dépôt GitHub : https://github.com/heluvvoumou-a11y/SiraSant-G4

Ce README présente l’organisation du projet, les technologies utilisées ainsi que les principales étapes nécessaires à son installation et à son exécution.