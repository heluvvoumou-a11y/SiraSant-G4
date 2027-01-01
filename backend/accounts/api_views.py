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

from patients.models import Patient, Visite, Consultation
from stock.models import Medicament, MouvementStock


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

    # Déterminer le rôle de l'utilisateur
    role = "ADMIN" if request.user.is_superuser else request.user.role

    # Indicateurs généraux : accessibles à tous les utilisateurs connectés
    patients_recus_jour = Visite.objects.filter(
        date_heure__date=aujourd_hui
    ).values("patient_id").distinct().count()

    consultations_jour = Consultation.objects.filter(
        date_consultation__date=aujourd_hui,
        statut=Consultation.Statut.VALIDEE,
    ).count()

    # Indicateurs des tickets
    roles_tickets = {
        "ADMIN",
        "MEDECIN_CHEF",
        "RECEPTIONNISTE",
        "CAISSIER",
    }

    tickets_en_attente = None
    if role in roles_tickets:
        tickets_en_attente = Ticket.objects.filter(
            statut=Ticket.Statut.EN_ATTENTE
        ).count()

    # Indicateurs financiers
    roles_finances = {
        "ADMIN",
        "MEDECIN_CHEF",
        "CAISSIER",
    }

    recettes_jour_fcfa = None
    if role in roles_finances:
        recettes = Paiement.objects.filter(
            mode_paiement=Paiement.ModePaiement.ESPECES,
            statut_transaction=Paiement.StatutTransaction.CONFIRME,
            date_paiement__date=aujourd_hui,
        ).aggregate(total=Sum("montant_paye"))

        recettes_jour_fcfa = recettes["total"] or 0

    # Indicateurs du stock
    roles_stock = {
        "ADMIN",
        "MEDECIN_CHEF",
        "INFIRMIER",
        "SAGE_FEMME",
        "GERANT_PHARMACIE",
    }

    medicaments_en_alerte = None
    mouvements_stock_jour = None

    if role in roles_stock:
        medicaments_en_alerte = Medicament.objects.filter(
            actif=True,
            quantite_stock__lte=F("seuil_alerte"),
        ).count()

        mouvements_stock_jour = MouvementStock.objects.filter(
            date_mouvement__date=aujourd_hui
        ).count()

    return Response(
        {
            "patients_recus_jour": patients_recus_jour,
            "consultations_jour": consultations_jour,
            "tickets_en_attente": tickets_en_attente,
            "recettes_jour_fcfa": recettes_jour_fcfa,
            "medicaments_en_alerte": medicaments_en_alerte,
            "mouvements_stock_jour": mouvements_stock_jour,
        },
        status=status.HTTP_200_OK,
    )