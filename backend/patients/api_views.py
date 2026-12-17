from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .forms import PatientCreationForm
from .models import Patient

User = get_user_model()

ROLES_AUTORISES = {
    User.Role.RECEPTIONNISTE,
    User.Role.INFIRMIER,
    User.Role.SAGE_FEMME,
    User.Role.MEDECIN_CHEF,
}


def _patient_en_json(patient):
    return {
        "id": patient.pk,
        "matricule": patient.numero_dossier,
        "nom": patient.nom,
        "prenom": patient.prenom,
        "sexe": patient.sexe,
        "date_naissance": (
            patient.date_naissance.isoformat()
            if patient.date_naissance
            else None
        ),
        "telephone": patient.telephone,
        "adresse": patient.adresse_quartier,
        "groupage": None,
    }


def _autorisation_patient(user):
    return (
        user.is_superuser
        or getattr(user, "role", None) in ROLES_AUTORISES
    )


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def api_patients_view(request):
    if not _autorisation_patient(request.user):
        return Response(
            {"message": "Votre rôle ne permet pas d'accéder aux dossiers patients."},
            status=status.HTTP_403_FORBIDDEN,
        )

    if request.method == "GET":
        patients = Patient.objects.all().order_by("-date_creation")
        return Response(
            [_patient_en_json(patient) for patient in patients],
            status=status.HTTP_200_OK,
        )

    donnees = request.data.copy()

    # Adaptation des noms de champs Flutter aux champs Django.
    donnees["adresse_quartier"] = donnees.get(
        "adresse_quartier",
        donnees.get("adresse", ""),
    )

    form = PatientCreationForm(data=donnees)

    if not form.is_valid():
        return Response(
            {"message": "Données invalides.", "erreurs": form.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    patient = form.save(commit=False)
    patient.cree_par = request.user
    patient.save()

    from accounts.audit import enregistrer_action
    from accounts.models import JournalAction

    enregistrer_action(
        action=JournalAction.TypeAction.AUTRE,
        utilisateur=request.user,
        request=request,
        cible=patient.numero_dossier,
        details=f"Création d'un patient depuis Flutter : {patient.nom} {patient.prenom}.",
    )

    return Response(
        _patient_en_json(patient),
        status=status.HTTP_201_CREATED,
    )