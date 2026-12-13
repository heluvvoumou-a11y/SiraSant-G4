from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.audit import enregistrer_action
from accounts.models import JournalAction
from accounts.permissions import caisse_requis
from patients.models import Visite
from .forms import TicketCreationForm
from .models import Prestation, Ticket


@login_required
@caisse_requis
def liste_tickets_view(request):
    requete = (request.GET.get("q") or "").strip()
    tickets_qs = Ticket.objects.select_related(
        "patient",
        "visite",
        "prestation",
        "cree_par",
    ).order_by("-date_creation", "-id")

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
    return render(
        request,
        "paiements/detail_ticket.html",
        {
            "ticket": ticket,
        },
    )