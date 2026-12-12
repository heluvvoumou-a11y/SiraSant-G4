from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import PatientCreationForm, VisiteCreationForm
from accounts.audit import enregistrer_action
from accounts.models import JournalAction
from .models import Patient, Visite

User = get_user_model()

ROLES_AUTORISES_DOSSIER_PATIENT = {
    User.Role.RECEPTIONNISTE,
    User.Role.INFIRMIER,
    User.Role.SAGE_FEMME,
    User.Role.MEDECIN_CHEF,
}


def _verifier_droit_patient(view_func):
    try:
        from accounts.permissions import accueil_et_soins_requis
        return accueil_et_soins_requis(view_func)
    except ImportError:
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect("login")
            if getattr(request.user, "is_superuser", False):
                return view_func(request, *args, **kwargs)
            if getattr(request.user, "role", None) not in ROLES_AUTORISES_DOSSIER_PATIENT:
                msg = "Accès refusé : votre rôle ne vous autorise pas à accéder aux dossiers patients."
                messages.error(request, msg)
                raise PermissionDenied(msg)
            return view_func(request, *args, **kwargs)
        return _wrapped


@login_required
@_verifier_droit_patient
def liste_patients_view(request):
    requete_recherche = (request.GET.get("q") or "").strip()
    filtre_sexe = (request.GET.get("sexe") or "").strip().upper()

    patients_qs = Patient.objects.select_related("cree_par").order_by("-date_creation")

    if requete_recherche:
        patients_qs = patients_qs.filter(
            Q(numero_dossier__icontains=requete_recherche)
            | Q(nom__icontains=requete_recherche)
            | Q(prenom__icontains=requete_recherche)
            | Q(telephone__icontains=requete_recherche)
        )

    if filtre_sexe in {Patient.Sexe.MASCULIN, Patient.Sexe.FEMININ}:
        patients_qs = patients_qs.filter(sexe=filtre_sexe)

    paginator = Paginator(patients_qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "patients": page_obj.object_list,
        "requete_recherche": requete_recherche,
        "filtre_sexe": filtre_sexe,
        "total_resultats": patients_qs.count(),
    }
    return render(request, "patients/liste_patients.html", context)


@login_required
@_verifier_droit_patient
def creer_patient_view(request):
    doublons = []

    if request.method == "POST":
        form = PatientCreationForm(request.POST)

        if form.is_valid():
            patient = form.save(commit=False)

            nom = patient.nom.strip()
            telephone = (patient.telephone or "").strip()
            date_naissance = patient.date_naissance

            confirmer_autre_personne = (
                request.POST.get("confirmer_autre_personne") == "1"
            )

            # Vérification uniquement si les trois informations sont disponibles.
            if date_naissance and telephone and not confirmer_autre_personne:
                doublons = list(
                    Patient.objects.filter(
                        nom__iexact=nom,
                        date_naissance=date_naissance,
                        telephone__iexact=telephone,
                    ).order_by("-date_creation")
                )

            # Si une correspondance existe, on affiche les dossiers possibles.
            # Aucun patient n'est enregistré à cette étape.
            if doublons:
                return render(
                    request,
                    "patients/creer_patient.html",
                    {
                        "form": form,
                        "doublons": doublons,
                    },
                )

            patient.cree_par = request.user
            patient.save()

            enregistrer_action(
                action=JournalAction.TypeAction.AUTRE,
                utilisateur=request.user,
                request=request,
                cible=patient.numero_dossier,
                details=(
                    f"Création d'un dossier patient : "
                    f"{patient.nom} {patient.prenom}."
                ),
            )

            messages.success(
                request,
                f"Dossier patient créé avec succès : "
                f"{patient.numero_dossier} "
                f"({patient.nom.upper()} {patient.prenom}).",
            )

            return redirect(
                "patients:detail_patient",
                patient_id=patient.pk,
            )
    else:
        form = PatientCreationForm()

    return render(
        request,
        "patients/creer_patient.html",
        {
            "form": form,
            "doublons": doublons,
        },
    )


@login_required
@_verifier_droit_patient
def detail_patient_view(request, patient_id):
    patient = get_object_or_404(
        Patient.objects.select_related("cree_par"),
        pk=patient_id,
    )

    visites = patient.visites.select_related(
        "agent_accueil"
    ).order_by("-date_heure", "-id")

    return render(
        request,
        "patients/detail_patient.html",
        {
            "patient": patient,
            "visites": visites,
        },
    )


@login_required
@_verifier_droit_patient
def creer_visite_view(request, patient_id):
    patient = get_object_or_404(Patient, pk=patient_id)

    if request.method == "POST":
        form = VisiteCreationForm(request.POST)

        if form.is_valid():
            visite = form.save(commit=False)
            visite.patient = patient
            visite.agent_accueil = request.user
            visite.save()

            messages.success(
                request,
                f"Visite ({visite.get_service_display()}) "
                f"enregistrée pour {patient.numero_dossier}.",
            )

            return redirect(
                "patients:detail_patient",
                patient_id=patient.pk,
            )
    else:
        form = VisiteCreationForm()

    return render(
        request,
        "patients/creer_visite.html",
        {
            "patient": patient,
            "form": form,
        },
    )