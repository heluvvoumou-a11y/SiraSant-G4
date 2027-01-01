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
from django.utils import timezone

from accounts.permissions import (
    caisse_requis,
    medecin_chef_requis,
    roles_requis,
)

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
    User.Role.ADMIN,
    User.Role.RECEPTIONNISTE,
    User.Role.INFIRMIER,
    User.Role.SAGE_FEMME,
    User.Role.MEDECIN_CHEF,
}


def _est_medecin_chef(user):
    return bool(
        getattr(user, "is_superuser", False)
        or getattr(user, "role", None) in {
            User.Role.ADMIN,
            User.Role.MEDECIN_CHEF,
        }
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
                msg = "Acces refuse : votre role ne vous autorise pas a acceder aux dossiers patients."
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
@roles_requis(
    User.Role.ADMIN,
    User.Role.MEDECIN_CHEF,
    User.Role.RECEPTIONNISTE,
)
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

    visites = patient.visites.select_related(
        "agent_accueil"
    ).order_by("-date_heure", "-id")

    role = getattr(request.user, "role", None)

    peut_voir_consultations = bool(
        getattr(request.user, "is_superuser", False)
        or role in {
            User.Role.ADMIN,
            User.Role.MEDECIN_CHEF,
            User.Role.INFIRMIER,
        }
    )

    if peut_voir_consultations:
        consultations = (
            patient.consultations.select_related("medecin", "valide_par")
            .prefetch_related("avenants__auteur")
            .order_by("-date_consultation", "-id")
        )
    else:
        consultations = Consultation.objects.none()

    return render(
        request,
        "patients/detail_patient.html",
        {
            "patient": patient,
            "visites": visites,
            "consultations": consultations,
            "peut_voir_consultations": peut_voir_consultations,
            "peut_valider_consultation": _est_medecin_chef(request.user),
        },
    )


@login_required
@roles_requis(
    User.Role.ADMIN,
    User.Role.MEDECIN_CHEF,
    User.Role.RECEPTIONNISTE,
)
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
@roles_requis(
    User.Role.ADMIN,
    User.Role.MEDECIN_CHEF,
    User.Role.SAGE_FEMME,
)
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
@roles_requis(
    User.Role.ADMIN,
    User.Role.MEDECIN_CHEF,
    User.Role.SAGE_FEMME,
)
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
        "patients/suivi_cpn.html",
        {
            "patient": patient,
            "cpn": cpn,
            "form": form,
        },
    )


@login_required
@roles_requis(
    User.Role.ADMIN,
    User.Role.MEDECIN_CHEF,
    User.Role.INFIRMIER,
)
def creer_consultation_view(request, patient_id):
    patient = get_object_or_404(Patient, pk=patient_id)

    visite_id = request.GET.get("visite")
    initial_data = {}

    if visite_id and visite_id.isdigit():
        visite_preselect = patient.visites.filter(
            pk=int(visite_id)
        ).first()

        if visite_preselect:
            initial_data["visite"] = visite_preselect.pk

    if request.method == "POST":
        form = ConsultationForm(
            request.POST,
            patient=patient,
            user=request.user,
        )

        if form.is_valid():
            consultation = form.save(commit=False)
            consultation.patient = patient
            consultation.medecin = request.user

            if consultation.statut == Consultation.Statut.VALIDEE:
                consultation.date_validation = timezone.now()
                consultation.valide_par = request.user

            consultation.save()

            if (
                consultation.visite
                and consultation.visite.statut == Visite.Statut.EN_ATTENTE
            ):
                consultation.visite.statut = Visite.Statut.EN_COURS
                consultation.visite.save(update_fields=["statut"])

            enregistrer_action(
                action=JournalAction.TypeAction.AUTRE,
                utilisateur=request.user,
                request=request,
                cible=patient.numero_dossier,
                details=(
                    f"Création consultation #{consultation.pk} "
                    f"(visite #{consultation.visite_id}, "
                    f"{consultation.get_statut_display()})."
                ),
            )

            messages.success(
                request,
                f"Consultation #{consultation.pk} enregistrée "
                f"({consultation.get_statut_display()}).",
            )
            return redirect(
                "patients:detail_patient",
                patient_id=patient.pk,
            )
    else:
        form = ConsultationForm(
            patient=patient,
            user=request.user,
            initial=initial_data,
        )

    return render(
        request,
        "patients/creer_consultation.html",
        {
            "patient": patient,
            "form": form,
        },
    )


@login_required
@roles_requis(
    User.Role.ADMIN,
    User.Role.MEDECIN_CHEF,
    User.Role.INFIRMIER,
)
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
        form = DiagnosticPrescriptionForm(
            request.POST,
            instance=consultation,
            user=request.user,
        )
        if form.is_valid():
            consultation_maj = form.save(commit=False)

            if consultation_maj.statut == Consultation.Statut.VALIDEE:
                consultation_maj.date_validation = timezone.now()
                consultation_maj.valide_par = request.user

            consultation_maj.save()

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
        form = DiagnosticPrescriptionForm(
            instance=consultation,
            user=request.user,
        )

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
@roles_requis(
    User.Role.ADMIN,
    User.Role.MEDECIN_CHEF,
    message_refus="Accès refusé : seul le médecin-chef ou l'administrateur peut valider une consultation.",
)
def valider_consultation_view(request, patient_id, consultation_id):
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
    consultation.save()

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
@roles_requis(
    User.Role.ADMIN,
    User.Role.MEDECIN_CHEF,
    message_refus="Accès refusé : seuls le médecin-chef et l'administrateur peuvent ajouter un avenant.",
)
def ajouter_avenant_consultation_view(request, patient_id, consultation_id):
    patient = get_object_or_404(Patient, pk=patient_id)
    consultation = get_object_or_404(Consultation, pk=consultation_id, patient=patient)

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


creer_avenant_consultation_view = ajouter_avenant_consultation_view