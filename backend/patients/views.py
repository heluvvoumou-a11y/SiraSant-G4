from functools import wraps
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import PatientCreationForm, RendezVousCPNForm,SuiviRendezVousCPNForm, VisiteCreationForm
from accounts.audit import enregistrer_action
from accounts.models import JournalAction
from .models import Patient, RendezVousCPN, Visite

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
    if request.method == "POST":
        form = PatientCreationForm(request.POST)
        if form.is_valid():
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
            messages.success(
                request,
                f"Dossier patient créé avec succès : {patient.numero_dossier} ({patient.nom.upper()} {patient.prenom}).",
            )
            return redirect("patients:detail_patient", patient_id=patient.pk)
    else:
        form = PatientCreationForm()

    return render(request, "patients/creer_patient.html", {"form": form})


@login_required
@_verifier_droit_patient
def detail_patient_view(request, patient_id):
    patient = get_object_or_404(
        Patient.objects.select_related("cree_par"),
        pk=patient_id,
    )
    visites = patient.visites.select_related("agent_accueil").order_by("-date_heure", "-id")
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
                f"Visite ({visite.get_service_display()}) enregistrée pour {patient.numero_dossier}.",
            )
            return redirect("patients:detail_patient", patient_id=patient.pk)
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




@login_required
@_verifier_droit_patient
def programmer_cpn_view(request, patient_id):
    patient = get_object_or_404(Patient, pk=patient_id)
    prochaine_cpn_num = (patient.rendez_vous_cpn.count() or 0) + 1

    if request.method == "POST":
        form = RendezVousCPNForm(request.POST)
        if form.is_valid():
            cpn = form.save(commit=False)
            cpn.patient = patient
            cpn.cree_par = request.user
            if not cpn.prochaine_date_proposee and cpn.date_prevue:
                cpn.prochaine_date_proposee = RendezVousCPN.proposer_prochaine_date(cpn.date_prevue)
            cpn.save()

            enregistrer_action(
                action=JournalAction.TypeAction.AUTRE,
                utilisateur=request.user,
                request=request,
                cible=patient.numero_dossier,
                details=(
                    f"Programmation CPN #{cpn.numero_cpn} prévue le {cpn.date_prevue} "
                    f"(prochaine CPN proposée le {cpn.prochaine_date_proposee})."
                ),
            )
            messages.success(
                request,
                f"CPN #{cpn.numero_cpn} enregistrée pour {patient.numero_dossier}. "
                f"Prochain rendez-vous CPN proposé : {cpn.prochaine_date_proposee}.",
            )
            return redirect("patients:detail_patient", patient_id=patient.pk)
    else:
        form = RendezVousCPNForm(initial={"numero_cpn": prochaine_cpn_num})

    return render(
        request,
        "patients/programmer_cpn.html",
        {
            "patient": patient,
            "form": form,
            "prochaine_cpn_num": prochaine_cpn_num,
        },
    )


@login_required
@_verifier_droit_patient
def suivi_cpn_view(request, patient_id, cpn_id):
    patient = get_object_or_404(Patient, pk=patient_id)
    cpn = get_object_or_404(RendezVousCPN, pk=cpn_id, patient=patient)

    if request.method == "POST":
        form = SuiviRendezVousCPNForm(request.POST, instance=cpn)
        if form.is_valid():
            cpn_maj = form.save()
            enregistrer_action(
                action=JournalAction.TypeAction.AUTRE,
                utilisateur=request.user,
                request=request,
                cible=patient.numero_dossier,
                details=(
                    f"Suivi CPN #{cpn_maj.numero_cpn} : date prévue {cpn_maj.date_prevue}, "
                    f"date réelle {cpn_maj.date_reelle or 'non renseignée'}, "
                    f"statut suivi {cpn_maj.statut_suivi_libelle}."
                ),
            )
            messages.success(
                request,
                f"Suivi de la CPN #{cpn_maj.numero_cpn} mis à jour ({cpn_maj.statut_suivi_libelle}).",
            )
            return redirect("patients:detail_patient", patient_id=patient.pk)
    else:
        form = SuiviRendezVousCPNForm(instance=cpn)

    return render(
        request,
        "suivi_cpn.html",
        {
            "patient": patient,
            "cpn": cpn,
            "form": form,
        },
    )