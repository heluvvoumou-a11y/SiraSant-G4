from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.audit import enregistrer_action
from accounts.models import JournalAction
from accounts.permissions import caisse_requis
from patients.models import Visite
from .forms import PaiementEspecesForm, PaiementMobileMoneyForm, TicketCreationForm
from .models import Paiement, Prestation, Ticket


def _obtenir_paiement_confirme(ticket):
    return ticket.paiements.filter(
        statut_transaction=Paiement.StatutTransaction.CONFIRME
    ).order_by("-date_paiement", "-id").first()


@login_required
@caisse_requis
def liste_tickets_view(request):
    requete = (request.GET.get("q") or "").strip()
    tickets_qs = Ticket.objects.select_related(
        "patient",
        "visite",
        "prestation",
        "cree_par",
    ).prefetch_related("paiements").order_by("-date_creation", "-id")

    if requete:
        tickets_qs = tickets_qs.filter(
            Q(numero_ticket__icontains=requete)
            | Q(patient__numero_dossier__icontains=requete)
            | Q(patient__nom__icontains=requete)
            | Q(patient__prenom__icontains=requete)
            | Q(prestation__libelle__icontains=requete)
        )

    prestations = Prestation.objects.filter(actif=True).order_by("code")

    return render(
        request,
        "paiements/liste_tickets.html",
        {
            "tickets": tickets_qs,
            "prestations": prestations,
            "requete": requete,
        },
    )


@login_required
@caisse_requis
def creer_ticket_view(request, visite_id=None):
    visite_cible = None
    if visite_id is not None:
        visite_cible = get_object_or_404(Visite.objects.select_related("patient"), pk=visite_id)

    if request.method == "POST":
        form = TicketCreationForm(request.POST, visite=visite_cible)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.cree_par = request.user
            ticket.save()

            enregistrer_action(
                action=JournalAction.TypeAction.AUTRE,
                utilisateur=request.user,
                request=request,
                cible=ticket.numero_ticket,
                details=(
                    f"Génération du ticket {ticket.numero_ticket} pour {ticket.patient.numero_dossier} "
                    f"(visite #{ticket.visite_id}, prestation {ticket.prestation.code}, "
                    f"montant {ticket.montant} FCFA)."
                ),
            )
            messages.success(
                request,
                f"Ticket {ticket.numero_ticket} généré ({ticket.montant} FCFA) pour {ticket.patient}.",
            )
            return redirect("paiements:detail_ticket", ticket_id=ticket.pk)
    else:
        form = TicketCreationForm(visite=visite_cible)

    return render(
        request,
        "paiements/creer_ticket.html",
        {
            "form": form,
            "visite_cible": visite_cible,
        },
    )


@login_required
@caisse_requis
def detail_ticket_view(request, ticket_id):
    ticket = get_object_or_404(
        Ticket.objects.select_related("patient", "visite", "prestation", "cree_par"),
        pk=ticket_id,
    )
    paiement = _obtenir_paiement_confirme(ticket)
    tentatives_paiement = ticket.paiements.select_related("caissier").order_by("-date_paiement", "-id")
    return render(
        request,
        "paiements/detail_ticket.html",
        {
            "ticket": ticket,
            "paiement": paiement,
            "tentatives_paiement": tentatives_paiement,
        },
    )


@login_required
@caisse_requis
def payer_ticket_especes_view(request, ticket_id):
    ticket = get_object_or_404(
        Ticket.objects.select_related("patient", "visite", "prestation"),
        pk=ticket_id,
    )

    if _obtenir_paiement_confirme(ticket) is not None or ticket.statut == Ticket.Statut.PAYE:
        messages.error(request, f"Le ticket {ticket.numero_ticket} est déjà payé.")
        return redirect("paiements:detail_ticket", ticket_id=ticket.pk)

    if ticket.statut == Ticket.Statut.ANNULE:
        messages.error(request, f"Le ticket {ticket.numero_ticket} est annulé et ne peut pas être payé.")
        return redirect("paiements:detail_ticket", ticket_id=ticket.pk)

    if request.method == "POST":
        form = PaiementEspecesForm(request.POST, ticket=ticket)
        if form.is_valid():
            paiement = form.save(commit=False)
            paiement.ticket = ticket
            paiement.mode_paiement = Paiement.ModePaiement.ESPECES
            paiement.statut_transaction = Paiement.StatutTransaction.CONFIRME
            paiement.caissier = request.user
            paiement.save()

            enregistrer_action(
                action=JournalAction.TypeAction.AUTRE,
                utilisateur=request.user,
                request=request,
                cible=paiement.reference_recu,
                details=(
                    f"Paiement en espèces du ticket {ticket.numero_ticket} "
                    f"(montant payé {paiement.montant_paye} FCFA, reçu {paiement.reference_recu})."
                ),
            )
            messages.success(
                request,
                f"Paiement enregistré. Reçu {paiement.reference_recu} généré pour le ticket {ticket.numero_ticket}.",
            )
            return redirect("paiements:detail_recu", paiement_id=paiement.pk)
    else:
        form = PaiementEspecesForm(ticket=ticket)

    return render(
        request,
        "paiements/payer_ticket_especes.html",
        {
            "ticket": ticket,
            "form": form,
        },
    )


@login_required
@caisse_requis
def payer_ticket_mobile_money_view(request, ticket_id):
    ticket = get_object_or_404(
        Ticket.objects.select_related("patient", "visite", "prestation"),
        pk=ticket_id,
    )

    if _obtenir_paiement_confirme(ticket) is not None or ticket.statut == Ticket.Statut.PAYE:
        messages.error(request, f"Le ticket {ticket.numero_ticket} est déjà payé.")
        return redirect("paiements:detail_ticket", ticket_id=ticket.pk)

    if ticket.statut == Ticket.Statut.ANNULE:
        messages.error(request, f"Le ticket {ticket.numero_ticket} est annulé et ne peut pas être payé.")
        return redirect("paiements:detail_ticket", ticket_id=ticket.pk)

    if request.method == "POST":
        form = PaiementMobileMoneyForm(request.POST, ticket=ticket)
        if form.is_valid():
            paiement = form.save(commit=False)
            paiement.ticket = ticket
            paiement.mode_paiement = Paiement.ModePaiement.MOBILE_MONEY
            paiement.caissier = request.user
            paiement.save()

            if paiement.est_confirme:
                enregistrer_action(
                    action=JournalAction.TypeAction.AUTRE,
                    utilisateur=request.user,
                    request=request,
                    cible=paiement.reference_transaction,
                    details=(
                        f"Paiement Mobile Money ({paiement.get_operateur_mobile_money_display()}) "
                        f"confirmé pour le ticket {ticket.numero_ticket} "
                        f"(réf. transaction {paiement.reference_transaction}, reçu {paiement.reference_recu})."
                    ),
                )
                messages.success(
                    request,
                    f"Paiement Mobile Money confirmé (transaction {paiement.reference_transaction}, reçu {paiement.reference_recu}).",
                )
                return redirect("paiements:detail_recu", paiement_id=paiement.pk)

            enregistrer_action(
                action=JournalAction.TypeAction.AUTRE,
                utilisateur=request.user,
                request=request,
                cible=paiement.reference_transaction,
                details=(
                    f"Simulation Mobile Money échouée pour le ticket {ticket.numero_ticket} "
                    f"(réf. transaction {paiement.reference_transaction})."
                ),
            )
            messages.warning(
                request,
                f"Transaction Mobile Money simulée en échec (réf. {paiement.reference_transaction}). "
                f"Le ticket {ticket.numero_ticket} reste en attente de paiement.",
            )
            return redirect("paiements:detail_ticket", ticket_id=ticket.pk)
    else:
        form = PaiementMobileMoneyForm(ticket=ticket)

    return render(
        request,
        "paiements/payer_ticket_mobile_money.html",
        {
            "ticket": ticket,
            "form": form,
        },
    )


@login_required
@caisse_requis
def detail_recu_view(request, paiement_id):
    paiement = get_object_or_404(
        Paiement.objects.select_related(
            "ticket",
            "ticket__patient",
            "ticket__visite",
            "ticket__prestation",
            "caissier",
        ),
        pk=paiement_id,
    )
    return render(
        request,
        "paiements/detail_recu.html",
        {
            "paiement": paiement,
            "ticket": paiement.ticket,
        },
    )