from functools import wraps
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    AvenantConsultationForm,
    ConsultationForm,
    DiagnosticPrescriptionForm,
    PatientCreationForm,
    RendezVousCPNForm,
    SuiviRendezVousCPNForm,
    VisiteCreationForm,
)
try:
    from .audit import enregistrer_action, JournalAction
except ImportError:
    from accounts.audit import enregistrer_action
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


def _est_medecin_chef(user):
    return bool(
        getattr(user, "is_superuser", False)
        or getattr(user, "role", None) == User.Role.MEDECIN_CHEF
    )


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


def _verifier_droit_soins(view_func):
    try:
        from accounts.permissions import soins_requis
        return soins_requis(view_func)
    except ImportError:
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect("login")
            if getattr(request.user, "is_superuser", False):
                return view_func(request, *args, **kwargs)
            if getattr(request.user, "role", None) not in {
                User.Role.INFIRMIER,
                User.Role.SAGE_FEMME,
                User.Role.MEDECIN_CHEF,
            }:
                msg = "Accès refusé : seuls l'infirmier, la sage-femme ou le médecin-chef peuvent gérer les consultations."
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

    consultations = (
        patient.consultations.select_related("medecin", "valide_par", "autorise_differe_par", "visite")
        .prefetch_related("avenants__auteur")
        .order_by("-date_consultation", "-id")
    )

    return render(
        request,
        "patients/detail_patient.html",
        {
            "patient": patient,
            "visites": visites,
            "consultations": consultations,
            "peut_valider_consultation": _est_medecin_chef(request.user),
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
            cpn_maj = form.save(commit=False)
            if cpn_maj.date_reelle and cpn_maj.statut == RendezVousCPN.Statut.PLANIFIE:
                cpn_maj.statut = RendezVousCPN.Statut.HONORE
            cpn_maj.save()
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
        "patients/suivi_cpn.html",
        {
            "patient": patient,
            "cpn": cpn,
            "form": form,
        },
    )


@login_required
@_verifier_droit_soins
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
        post_data = request.POST.copy()
        # Tâche 3 : toute création démarre en BROUILLON (évite le blocage clean() sur VALIDEE sans diagnostic)
        post_data["statut"] = Consultation.Statut.BROUILLON

        form = ConsultationForm(post_data, initial=initial_data)
        if form.is_valid():
            consultation = form.save(commit=False)
            consultation.patient = patient
            consultation.medecin = request.user
            consultation.statut = Consultation.Statut.BROUILLON
            consultation.date_validation = None
            consultation.valide_par = None

            # Tâche 7 : urgence + engagement de paiement différé
            engagement = (consultation.engagement_paiement_differe or "").strip()
            if consultation.exception_urgence:
                if not engagement:
                    form.add_error(
                        "engagement_paiement_differe",
                        "Un engagement de paiement différé est obligatoire pour une exception d'urgence.",
                    )
                    return render(
                        request,
                        "patients/creer_consultation.html",
                        {"patient": patient, "form": form},
                    )
                if _est_medecin_chef(request.user):
                    consultation.autorise_differe_par = request.user
                    consultation.date_autorisation_differe = timezone.now()
            else:
                consultation.engagement_paiement_differe = ""
                consultation.autorise_differe_par = None
                consultation.date_autorisation_differe = None

            consultation.full_clean()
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
                    f"(visite #{consultation.visite_id or 'aucune'}, {consultation.get_statut_display()}"
                    f"{', urgence différée' if consultation.exception_urgence else ''})."
                ),
            )
            messages.success(
                request,
                f"Consultation #{consultation.pk} enregistrée ({consultation.get_statut_display()}).",
            )
            return redirect("patients:detail_patient", patient_id=patient.pk)
    else:
        form = ConsultationForm(initial=initial_data)

    return render(
        request,
        "patients/creer_consultation.html",
        {
            "patient": patient,
            "form": form,
        },
    )


@login_required
@_verifier_droit_soins
def modifier_consultation_view(request, patient_id, consultation_id):
    patient = get_object_or_404(Patient, pk=patient_id)
    consultation = get_object_or_404(Consultation, pk=consultation_id, patient=patient)

    if consultation.statut == Consultation.Statut.VALIDEE:
        messages.error(
            request,
            "Cette consultation est déjà validée et verrouillée. Utilisez un avenant pour toute correction.",
        )
        return redirect("patients:detail_patient", patient_id=patient.pk)

    if request.method == "POST":
        post_data = request.POST.copy()
        if not _est_medecin_chef(request.user):
            post_data["statut"] = Consultation.Statut.BROUILLON

        form = DiagnosticPrescriptionForm(post_data, instance=consultation)
        if form.is_valid():
            consultation_maj = form.save(commit=False)
            if consultation_maj.statut == Consultation.Statut.VALIDEE and not _est_medecin_chef(request.user):
                consultation_maj.statut = Consultation.Statut.BROUILLON
                consultation_maj.date_validation = None
                consultation_maj.valide_par = None
            elif consultation_maj.statut == Consultation.Statut.VALIDEE:
                if not (consultation_maj.diagnostic or "").strip():
                    form.add_error("diagnostic", "Le diagnostic est obligatoire pour valider une consultation.")
                    return render(
                        request,
                        "patients/modifier_consultation.html",
                        {
                            "patient": patient,
                            "consultation": consultation,
                            "form": form,
                            "peut_valider_consultation": _est_medecin_chef(request.user),
                        },
                    )
                consultation_maj.date_validation = timezone.now()
                consultation_maj.valide_par = request.user

            consultation_maj.full_clean()
            consultation_maj.save()

            if (
                consultation_maj.statut == Consultation.Statut.VALIDEE
                and consultation_maj.visite
                and consultation_maj.visite.statut != Visite.Statut.ANNULEE
            ):
                consultation_maj.visite.statut = Visite.Statut.TERMINEE
                consultation_maj.visite.save(update_fields=["statut"])

            enregistrer_action(
                action=JournalAction.TypeAction.AUTRE,
                utilisateur=request.user,
                request=request,
                cible=patient.numero_dossier,
                details=(
                    f"Mise à jour diagnostic/prescription consultation #{consultation_maj.pk} "
                    f"(statut : {consultation_maj.get_statut_display()})."
                ),
            )
            messages.success(
                request,
                f"Diagnostic et prescription enregistrés pour la consultation #{consultation_maj.pk} ({consultation_maj.get_statut_display()}).",
            )
            return redirect("patients:detail_patient", patient_id=patient.pk)
    else:
        form = DiagnosticPrescriptionForm(instance=consultation)

    return render(
        request,
        "patients/modifier_consultation.html",
        {
            "patient": patient,
            "consultation": consultation,
            "form": form,
            "peut_valider_consultation": _est_medecin_chef(request.user),
        },
    )


@login_required
@require_POST
def valider_consultation_view(request, patient_id, consultation_id):
    if not _est_medecin_chef(request.user):
        msg = "Accès refusé : seul le médecin-chef peut valider une consultation."
        messages.error(request, msg)
        raise PermissionDenied(msg)

    patient = get_object_or_404(Patient, pk=patient_id)
    consultation = get_object_or_404(Consultation, pk=consultation_id, patient=patient)

    if consultation.statut == Consultation.Statut.VALIDEE:
        messages.info(request, f"La consultation #{consultation.pk} est déjà validée.")
        return redirect("patients:detail_patient", patient_id=patient.pk)

    if not (consultation.diagnostic or "").strip():
        messages.error(
            request,
            "Impossible de valider une consultation sans diagnostic. Veuillez d'abord renseigner le diagnostic.",
        )
        return redirect(
            "patients:modifier_consultation",
            patient_id=patient.pk,
            consultation_id=consultation.pk,
        )

    consultation.statut = Consultation.Statut.VALIDEE
    consultation.date_validation = timezone.now()
    consultation.valide_par = request.user
    if consultation.exception_urgence and not consultation.autorise_differe_par:
        consultation.autorise_differe_par = request.user
        consultation.date_autorisation_differe = timezone.now()
    consultation.full_clean()
    consultation.save()

    if consultation.visite and consultation.visite.statut != Visite.Statut.ANNULEE:
        consultation.visite.statut = Visite.Statut.TERMINEE
        consultation.visite.save(update_fields=["statut"])

    enregistrer_action(
        action=JournalAction.TypeAction.AUTRE,
        utilisateur=request.user,
        request=request,
        cible=patient.numero_dossier,
        details=f"Validation de la consultation #{consultation.pk} par {request.user}.",
    )
    messages.success(request, f"Consultation #{consultation.pk} validée et verrouillée.")
    return redirect("patients:detail_patient", patient_id=patient.pk)


@login_required
def ajouter_avenant_consultation_view(request, patient_id, consultation_id):
    if not _est_medecin_chef(request.user):
        msg = "Accès refusé : seul le médecin-chef peut ajouter un avenant sur une consultation."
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
                details=f"Ajout d'un avenant (#{avenant.pk}) sur la consultation #{consultation.pk}.",
            )
            messages.success(
                request,
                f"Avenant ajouté à la consultation #{consultation.pk}.",
            )
            return redirect("patients:detail_patient", patient_id=patient.pk)
    else:
        form = AvenantConsultationForm()

    return render(
        request,
        "patients/ajouter_avenant_consultation.html",
        {
            "patient": patient,
            "consultation": consultation,
            "form": form,
        },
    )