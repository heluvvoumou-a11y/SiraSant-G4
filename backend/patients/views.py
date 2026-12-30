from functools import wraps
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (
    AvenantConsultationForm,
    ConsultationForm,
    PatientCreationForm,
    RendezVousCPNForm,
    SuiviRendezVousCPNForm,
    VisiteCreationForm,
)
from accounts.audit import enregistrer_action
from accounts.permissions import accueil_requis
from accounts.models import JournalAction
from .models import (
    AvenantConsultation,
    Consultation,
    Patient,
    RendezVousCPN,
    Visite,
)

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


def rechercher_patients(patients_qs, requete):
    """Recherche par numéro, nom, prénom ou téléphone (web et API)."""
    if not requete:
        return patients_qs
    # Chaque mot doit correspondre : "Diarra Aissata" trouve le patient.
    filtre_mots = Q()
    for mot in requete.split():
        filtre_mots &= (
            Q(numero_dossier__icontains=mot)
            | Q(nom__icontains=mot)
            | Q(prenom__icontains=mot)
            | Q(telephone__icontains=mot)
        )
    return patients_qs.filter(filtre_mots | Q(telephone__icontains=requete))


@login_required
@_verifier_droit_patient
def liste_patients_view(request):
    requete_recherche = (request.GET.get("q") or "").strip()
    filtre_sexe = (request.GET.get("sexe") or "").strip().upper()

    patients_qs = Patient.objects.select_related("cree_par").order_by("-date_creation")

    patients_qs = rechercher_patients(patients_qs, requete_recherche)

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
@accueil_requis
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
    consultations = patient.consultations.select_related("medecin", "visite").order_by("-date_consultation", "-id")
    return render(
        request,
        "patients/detail_patient.html",
        {
            "patient": patient,
            "visites": visites,
            "consultations": consultations,
        },
    )


@login_required
@accueil_requis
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


@login_required
@_verifier_droit_patient
def creer_consultation_view(request, patient_id):
    patient = get_object_or_404(Patient, pk=patient_id)
    visite_id = request.GET.get("visite")
    initial_data = {}
    if visite_id and visite_id.isdigit():
        visite_preselect = patient.visites.filter(pk=int(visite_id)).first()
        if visite_preselect:
            initial_data["visite"] = visite_preselect.pk
            if visite_preselect.service == Visite.Service.URGENCE:
                initial_data["exception_urgence"] = True

    if request.method == "POST":
        form = ConsultationForm(request.POST, patient=patient)
        if form.is_valid():
            consultation = form.save(commit=False)
            consultation.patient = patient
            consultation.medecin = request.user
            if consultation.statut == Consultation.Statut.VALIDEE:
                consultation.date_validation = timezone.now()
            consultation.save()

            if consultation.visite and consultation.visite.statut == Visite.Statut.EN_ATTENTE:
                consultation.visite.statut = Visite.Statut.EN_COURS
                consultation.visite.save(update_fields=["statut"])

            enregistrer_action(
                action=JournalAction.TypeAction.AUTRE,
                utilisateur=request.user,
                request=request,
                cible=patient.numero_dossier,
                details=(
                    f"Création consultation #{consultation.pk} "
                    f"(visite #{consultation.visite_id or 'aucune'}, {consultation.get_statut_display()})."
                ),
            )
            messages.success(
                request,
                f"Consultation #{consultation.pk} enregistrée ({consultation.get_statut_display()}).",
            )
            return redirect("patients:detail_patient", patient_id=patient.pk)
    else:
        form = ConsultationForm(patient=patient, initial=initial_data)

    return render(
        request,
        "creer_consultation.html",
        {
            "patient": patient,
            "form": form,
        },
    )


@login_required
def creer_avenant_consultation_view(request, patient_id, consultation_id):
    if not (
        getattr(request.user, "is_superuser", False)
        or getattr(request.user, "role", None) == User.Role.MEDECIN_CHEF
    ):
        msg = "Accès refusé : seul le médecin-chef peut créer un avenant sur une consultation validée."
        messages.error(request, msg)
        raise PermissionDenied(msg)

    patient = get_object_or_404(Patient, pk=patient_id)
    consultation = get_object_or_404(Consultation, pk=consultation_id, patient=patient)

    if consultation.statut != Consultation.Statut.VALIDEE:
        messages.error(
            request,
            "Un avenant ne peut être ajouté que sur une consultation déjà validée.",
        )
        return redirect("patients:detail_patient", patient_id=patient.pk)

    if request.method == "POST":
        form = AvenantConsultationForm(request.POST)
        if form.is_valid():
            avenant = form.save(commit=False)
            avenant.consultation_originale = consultation
            avenant.auteur = request.user
            avenant.save()

            enregistrer_action(
                action=JournalAction.TypeAction.AUTRE,
                utilisateur=request.user,
                request=request,
                cible=patient.numero_dossier,
                details=(
                    f"Ajout avenant #{avenant.pk} sur consultation validée #{consultation.pk} "
                    f"(version originale conservée). Motif : {avenant.motif_correction}."
                ),
            )
            messages.success(
                request,
                f"Avenant #{avenant.pk} enregistré sur la consultation #{consultation.pk}. La version originale est conservée.",
            )
            return redirect("patients:detail_patient", patient_id=patient.pk)
    else:
        form = AvenantConsultationForm(
            initial={
                "diagnostic_corrige": consultation.diagnostic,
                "traitement_corrige": consultation.traitement,
            }
        )

    return render(
        request,
        "creer_avenant_consultation.html",
        {
            "patient": patient,
            "consultation": consultation,
            "avenants": consultation.avenants.select_related("auteur").all(),
            "form": form,
        },
    )