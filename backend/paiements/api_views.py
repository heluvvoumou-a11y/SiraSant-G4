from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.audit import enregistrer_action
from accounts.models import JournalAction, User
from patients.models import Patient, Visite

from .forms import (
    TicketCreationForm,
    PaiementEspecesForm,
    PaiementMobileMoneyForm,
)
from .models import Ticket, Paiement, Prestation


def _autorisation_caisse(user):
    return (
        user.is_superuser
        or user.role in [
            User.Role.CAISSIER,
            User.Role.MEDECIN_CHEF,
        ]
    )


def _ticket_en_json(ticket):
    paiement = ticket.paiements.order_by("-date_paiement").first()

    return {
        "id": ticket.id,
        "numero_ticket": ticket.numero_ticket,
        "patient_id": ticket.patient_id,
        "patient_nom": f"{ticket.patient.nom} {ticket.patient.prenom}",
        "visite_id": ticket.visite_id,
        "prestation_id": ticket.prestation_id,
        "prestation": ticket.prestation.libelle,
        "montant_fcfa": str(ticket.montant),
        "statut": ticket.statut,
        "mode_paiement": paiement.mode_paiement if paiement else None,
        "operateur_mobile": (
            paiement.operateur_mobile_money if paiement else None
        ),
        "reference_paiement": (
            paiement.reference_transaction if paiement else None
        ),
        "reference_recu": paiement.reference_recu if paiement else None,
    }


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def api_tickets_view(request):
    if not _autorisation_caisse(request.user):
        return Response(
            {"detail": "Accès réservé au personnel autorisé de la caisse."},
            status=status.HTTP_403_FORBIDDEN,
        )

    if request.method == "GET":
        tickets = (
            Ticket.objects
            .select_related("patient", "visite", "prestation")
            .order_by("-date_creation")
        )

        return Response([
            _ticket_en_json(ticket)
            for ticket in tickets
        ])

    form = TicketCreationForm(request.data)

    if not form.is_valid():
        return Response(
            form.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )

    with transaction.atomic():
        ticket = form.save(commit=False)
        ticket.cree_par = request.user
        ticket.save()

        enregistrer_action(
            request=request,
            action=JournalAction.TypeAction.AUTRE,
            cible=f"Ticket {ticket.numero_ticket}",
            details="Création d'un ticket de paiement",
        )

    return Response(
        _ticket_en_json(ticket),
        status=status.HTTP_201_CREATED,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def api_options_paiement_view(request):
    if not _autorisation_caisse(request.user):
        return Response(
            {"detail": "Accès réservé au personnel autorisé de la caisse."},
            status=status.HTTP_403_FORBIDDEN,
        )

    Prestation.assurer_prestations_par_defaut()

    patients = Patient.objects.order_by("nom", "prenom")

    visites = (
        Visite.objects
        .select_related("patient")
        .filter(est_payee=False)
        .exclude(statut=Visite.Statut.ANNULEE)
        .order_by("-date_heure")
    )

    prestations = Prestation.objects.filter(
        actif=True
    ).order_by("libelle")

    return Response({
        "patients": [
            {
                "id": patient.id,
                "numero_dossier": patient.numero_dossier,
                "nom": patient.nom,
                "prenom": patient.prenom,
            }
            for patient in patients
        ],
        "visites": [
            {
                "id": visite.id,
                "patient_id": visite.patient_id,
                "patient_nom": (
                    f"{visite.patient.nom} {visite.patient.prenom}"
                ),
                "service": visite.service,
                "date_heure": visite.date_heure.isoformat(),
                "statut": visite.statut,
            }
            for visite in visites
        ],
        "prestations": [
            {
                "id": prestation.id,
                "code": prestation.code,
                "libelle": prestation.libelle,
                "service": prestation.service,
                "tarif": str(prestation.tarif),
            }
            for prestation in prestations
        ],
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_payer_ticket_view(request, ticket_id):
    if not _autorisation_caisse(request.user):
        return Response(
            {"detail": "Accès réservé au personnel autorisé de la caisse."},
            status=status.HTTP_403_FORBIDDEN,
        )

    ticket = get_object_or_404(Ticket, pk=ticket_id)

    mode = request.data.get("mode_paiement")

    if mode == Paiement.ModePaiement.ESPECES:
        form = PaiementEspecesForm(
            request.data,
            ticket=ticket,
        )
    elif mode == Paiement.ModePaiement.MOBILE_MONEY:
        form = PaiementMobileMoneyForm(
            request.data,
            ticket=ticket,
        )
    else:
        return Response(
            {"mode_paiement": "Mode de paiement invalide."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not form.is_valid():
        return Response(
            form.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )

    with transaction.atomic():
        paiement = form.save(commit=False)
        paiement.ticket = ticket
        paiement.mode_paiement = mode
        paiement.caissier = request.user
        paiement.save()

        enregistrer_action(
            request=request,
            action=JournalAction.TypeAction.AUTRE,
            cible=f"Ticket {ticket.numero_ticket}",
            details="Encaissement d'un paiement",
        )

    ticket.refresh_from_db()

    return Response(
        {
            "message": "Paiement enregistré avec succès.",
            "ticket": _ticket_en_json(ticket),
            "reference_recu": paiement.reference_recu,
            "reference_transaction": paiement.reference_transaction,
        },
        status=status.HTTP_201_CREATED,
    )