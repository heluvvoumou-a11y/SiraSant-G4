from functools import wraps
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import PatientCreationForm
from .models import Patient

User = get_user_model()

ROLES_AUTORISES_CREATION_PATIENT = {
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
            if getattr(request.user, "role", None) not in ROLES_AUTORISES_CREATION_PATIENT:
                msg = "Accès refusé : votre rôle ne vous autorise pas à gérer les dossiers patients."
                messages.error(request, msg)
                raise PermissionDenied(msg)
            return view_func(request, *args, **kwargs)
        return _wrapped


@login_required
@_verifier_droit_patient
def creer_patient_view(request):
    if request.method == "POST":
        form = PatientCreationForm(request.POST)
        if form.is_valid():
            patient = form.save(commit=False)
            patient.cree_par = request.user
            patient.save()
            messages.success(
                request,
                f"Dossier patient créé avec succès : {patient.numero_dossier} ({patient.nom.upper()} {patient.prenom}).",
            )
            return redirect("detail_patient", patient_id=patient.pk)
    else:
        form = PatientCreationForm()

    return render(request, "patients/creer_patient.html", {"form": form})


@login_required
@_verifier_droit_patient
def detail_patient_view(request, patient_id):
    patient = get_object_or_404(Patient, pk=patient_id)
    return render(request, "patients/detail_patient.html", {"patient": patient})
