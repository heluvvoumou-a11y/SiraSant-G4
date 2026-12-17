from django.contrib.auth import authenticate
from django.db.models import Sum, F
from django.utils import timezone

from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from patients.models import Patient, Consultation
from paiements.models import Ticket, Paiement
from stock.models import Medicament

from .audit import enregistrer_action
from .models import JournalAction


@api_view(["POST"])
@permission_classes([AllowAny])
def api_connexion_view(request):
    username = request.data.get("username", "").strip()
    password = request.data.get("password", "")

    if not username or not password:
        return Response(
            {"message": "Veuillez saisir votre identifiant et votre mot de passe."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    utilisateur = authenticate(
        request=request,
        username=username,
        password=password,
    )

    if utilisateur is None or not utilisateur.is_active:
        return Response(
            {"message": "Identifiants incorrects."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    token, _ = Token.objects.get_or_create(user=utilisateur)

    nom_complet = (
        f"{utilisateur.first_name} {utilisateur.last_name}".strip()
        or utilisateur.username
    )

    enregistrer_action(
        action=JournalAction.TypeAction.CONNEXION,
        utilisateur=utilisateur,
        request=request,
        cible=utilisateur.username,
        details="Connexion réussie depuis l'application mobile.",
    )

    return Response(
        {
            "token": token.key,
            "username": utilisateur.username,
            "nom_complet": nom_complet,
            "role": utilisateur.role,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def api_dashboard_view(request):
    aujourd_hui = timezone.localdate()

    total_patients = Patient.objects.count()

    consultations_jour = Consultation.objects.filter(
        date_consultation__date=aujourd_hui,
        statut=Consultation.Statut.VALIDEE,
    ).count()

    tickets_en_attente = Ticket.objects.filter(
        statut=Ticket.Statut.EN_ATTENTE
    ).count()

    recettes = Paiement.objects.filter(
        statut_transaction=Paiement.StatutTransaction.CONFIRME,
        date_paiement__date=aujourd_hui,
    ).aggregate(total=Sum("montant_paye"))

    recettes_jour_fcfa = recettes["total"] or 0

    medicaments_en_alerte = Medicament.objects.filter(
        actif=True,
        quantite_stock__lte=F("seuil_alerte"),
    ).count()

    return Response(
        {
            "total_patients": total_patients,
            "consultations_jour": consultations_jour,
            "tickets_en_attente": tickets_en_attente,
            "recettes_jour_fcfa": recettes_jour_fcfa,
            "medicaments_en_alerte": medicaments_en_alerte,
        },
        status=status.HTTP_200_OK,
    )