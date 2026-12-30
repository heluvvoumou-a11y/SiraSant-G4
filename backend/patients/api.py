"""API JSON des patients et des visites, utilisée par l'application Flutter."""
import json
import re
from functools import wraps

from django.conf import settings
from django.contrib.auth import authenticate
from django.core import signing
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.views.decorators.csrf import csrf_exempt

from accounts.audit import enregistrer_action
from accounts.models import JournalAction, User

from .forms import PatientCreationForm, VisiteCreationForm
from .models import Patient, Visite
from .views import rechercher_patients

SEL = "api-sirasante"
DUREE_JETON = 8 * 60 * 60  # secondes
ROLES_LECTURE = {
    User.Role.RECEPTIONNISTE,
    User.Role.INFIRMIER,
    User.Role.SAGE_FEMME,
    User.Role.MEDECIN_CHEF,
}


def _peut_lire(user):
    return user.is_superuser or user.role in ROLES_LECTURE


def _peut_creer(user):
    return user.is_superuser or user.role == User.Role.RECEPTIONNISTE


def _erreur(message, statut):
    return JsonResponse({"erreur": message}, status=statut)


def _utilisateur_du_jeton(request):
    jeton = request.headers.get("Authorization", "").removeprefix("Bearer ")
    try:
        donnees = signing.loads(jeton, salt=SEL, max_age=DUREE_JETON)
    except signing.BadSignature:
        return None
    user = User.objects.filter(pk=donnees["id"], is_active=True).first()
    # Un changement de mot de passe annule les anciens jetons.
    if user and constant_time_compare(donnees["h"], user.get_session_auth_hash()):
        return user
    return None


def api_view(*methodes, connexion_requise=True):
    def decorateur(vue):
        @csrf_exempt  # authentification par jeton, sans cookie
        @wraps(vue)
        def enveloppe(request, *args, **kwargs):
            if request.method == "OPTIONS":
                reponse = HttpResponse(status=204)
            elif request.method not in methodes:
                reponse = _erreur("Méthode non autorisée.", 405)
            elif connexion_requise and not (user := _utilisateur_du_jeton(request)):
                reponse = _erreur("Session expirée, reconnectez-vous.", 401)
            else:
                if connexion_requise:
                    request.user = user
                reponse = vue(request, *args, **kwargs)
            # Flutter Web tourne sur un autre port : autorisé en développement seulement.
            origine = request.headers.get("Origin", "")
            if settings.DEBUG and re.fullmatch(r"http://(localhost|127\.0\.0\.1):\d+", origine):
                reponse["Access-Control-Allow-Origin"] = origine
                reponse["Access-Control-Allow-Headers"] = "Authorization, Content-Type"
                reponse["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
            return reponse
        return enveloppe
    return decorateur


def _corps(request):
    try:
        donnees = json.loads(request.body or b"{}")
    except ValueError:
        return {}
    return donnees if isinstance(donnees, dict) else {}


def _resume(patient):
    return {
        "id": patient.pk,
        "numero_dossier": patient.numero_dossier,
        "nom": patient.nom,
        "prenom": patient.prenom,
        "sexe": patient.get_sexe_display(),
        "telephone": patient.telephone,
        "date_naissance": str(patient.date_naissance or ""),
        "age_declare": patient.age_declare,
        "adresse_quartier": patient.adresse_quartier,
        "personne_contact_nom": patient.personne_contact_nom,
        "personne_contact_telephone": patient.personne_contact_telephone,
    }


def _erreurs_formulaire(form):
    return _erreur(" ".join(m for liste in form.errors.values() for m in liste), 400)


@api_view("POST", connexion_requise=False)
def connexion(request):
    donnees = _corps(request)
    user = authenticate(
        request,
        username=str(donnees.get("username", "")).strip(),
        password=str(donnees.get("password", "")),
    )
    if user is None:
        return _erreur("Identifiants invalides ou compte inactif.", 401)
    if not _peut_lire(user):
        return _erreur("Votre rôle ne donne pas accès aux patients.", 403)
    enregistrer_action(
        action=JournalAction.TypeAction.CONNEXION,
        utilisateur=user,
        request=request,
        cible=user.username,
        details="Connexion depuis l'application mobile.",
    )
    jeton = signing.dumps({"id": user.pk, "h": user.get_session_auth_hash()}, salt=SEL)
    return JsonResponse({"jeton": jeton, "peut_creer": _peut_creer(user)})


@api_view("GET", "POST")
def patients(request):
    if not _peut_lire(request.user):
        return _erreur("Accès refusé.", 403)
    if request.method == "GET":
        liste = rechercher_patients(
            Patient.objects.order_by("-date_creation"), request.GET.get("q", "").strip()
        )
        return JsonResponse({"patients": [_resume(p) for p in liste[:50]]})

    if not _peut_creer(request.user):
        return _erreur("Seul l'agent d'accueil peut créer un patient.", 403)
    form = PatientCreationForm(_corps(request))
    if not form.is_valid():
        return _erreurs_formulaire(form)
    patient = form.save(commit=False)
    patient.cree_par = request.user
    patient.save()
    enregistrer_action(
        action=JournalAction.TypeAction.AUTRE,
        utilisateur=request.user,
        request=request,
        cible=patient.numero_dossier,
        details=f"Création d'un dossier patient : {patient.nom} {patient.prenom}.",
    )
    patient.refresh_from_db()
    return JsonResponse(_resume(patient), status=201)


@api_view("GET")
def detail(request, patient_id):
    if not _peut_lire(request.user):
        return _erreur("Accès refusé.", 403)
    patient = get_object_or_404(Patient, pk=patient_id)
    visites = [
        {
            "date": timezone.localtime(v.date_heure).strftime("%d/%m/%Y %H:%M"),
            "service": v.get_service_display(),
            "statut": v.get_statut_display(),
            "payee": v.est_payee,
        }
        for v in patient.visites.order_by("-date_heure", "-id")
    ]
    services = [{"code": code, "nom": nom} for code, nom in Visite.Service.choices]
    return JsonResponse({**_resume(patient), "visites": visites, "services": services})


@api_view("POST")
def creer_visite(request, patient_id):
    if not _peut_creer(request.user):
        return _erreur("Seul l'agent d'accueil peut créer une visite.", 403)
    patient = get_object_or_404(Patient, pk=patient_id)
    form = VisiteCreationForm(
        {
            "service": _corps(request).get("service", ""),
            "statut": Visite.Statut.EN_ATTENTE,
            "date_heure": timezone.localtime().strftime("%Y-%m-%dT%H:%M"),
        }
    )
    if not form.is_valid():
        return _erreurs_formulaire(form)
    visite = form.save(commit=False)
    visite.patient = patient
    visite.agent_accueil = request.user
    visite.save()
    return JsonResponse({"id": visite.pk}, status=201)
