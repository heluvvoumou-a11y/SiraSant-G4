from calendar import monthrange
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum, Count
from django.db.models.functions import Abs
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.audit import enregistrer_action
from accounts.models import JournalAction
from accounts.permissions import caisse_requis, medecin_chef_requis
from patients.models import Visite

from .forms import (
    ClotureCaisseForm,
    PaiementEspecesForm,
    TicketCreationForm,
)
from .models import (
    ClotureCaisse,
    Paiement,
    Prestation,
    Ticket,
)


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

    prestations = Prestation.objects.filter(
        actif=True
    ).order_by("code")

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
        visite_cible = get_object_or_404(
            Visite.objects.select_related("patient"),
            pk=visite_id,
        )

    if request.method == "POST":
        form = TicketCreationForm(
            request.POST,
            visite=visite_cible,
        )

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
                    f"Génération du ticket {ticket.numero_ticket} "
                    f"pour {ticket.patient.numero_dossier} "
                    f"(visite #{ticket.visite_id}, "
                    f"prestation {ticket.prestation.code}, "
                    f"montant {ticket.montant} FCFA)."
                ),
            )

            messages.success(
                request,
                f"Ticket {ticket.numero_ticket} généré "
                f"({ticket.montant} FCFA) pour {ticket.patient}.",
            )

            return redirect(
                "paiements:detail_ticket",
                ticket_id=ticket.pk,
            )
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
        Ticket.objects.select_related(
            "patient",
            "visite",
            "prestation",
            "cree_par",
        ),
        pk=ticket_id,
    )

    paiement = _obtenir_paiement_confirme(ticket)

    tentatives_paiement = (
        ticket.paiements.select_related("caissier")
        .order_by("-date_paiement", "-id")
    )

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
        Ticket.objects.select_related(
            "patient",
            "visite",
            "prestation",
        ),
        pk=ticket_id,
    )

    if (
        _obtenir_paiement_confirme(ticket) is not None
        or ticket.statut == Ticket.Statut.PAYE
    ):
        messages.error(
            request,
            f"Le ticket {ticket.numero_ticket} est déjà payé.",
        )
        return redirect(
            "paiements:detail_ticket",
            ticket_id=ticket.pk,
        )

    if ticket.statut == Ticket.Statut.ANNULE:
        messages.error(
            request,
            f"Le ticket {ticket.numero_ticket} est annulé et ne peut pas être payé.",
        )
        return redirect(
            "paiements:detail_ticket",
            ticket_id=ticket.pk,
        )

    if request.method == "POST":
        form = PaiementEspecesForm(
            request.POST,
            ticket=ticket,
        )

        if form.is_valid():
            paiement = form.save(commit=False)
            paiement.ticket = ticket
            paiement.mode_paiement = Paiement.ModePaiement.ESPECES
            paiement.statut_transaction = (
                Paiement.StatutTransaction.CONFIRME
            )
            paiement.caissier = request.user
            paiement.save()

            enregistrer_action(
                action=JournalAction.TypeAction.AUTRE,
                utilisateur=request.user,
                request=request,
                cible=paiement.reference_recu,
                details=(
                    f"Paiement en espèces du ticket "
                    f"{ticket.numero_ticket} "
                    f"(montant payé {paiement.montant_paye} FCFA, "
                    f"reçu {paiement.reference_recu})."
                ),
            )

            messages.success(
                request,
                f"Paiement enregistré. Reçu "
                f"{paiement.reference_recu} généré "
                f"pour le ticket {ticket.numero_ticket}.",
            )

            return redirect(
                "paiements:detail_recu",
                paiement_id=paiement.pk,
            )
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


@login_required
@medecin_chef_requis
def autoriser_paiement_differe_urgence_view(request, visite_id):
    visite = get_object_or_404(
        Visite.objects.select_related(
            "patient",
            "autorise_par",
        ),
        pk=visite_id,
    )

    if visite.service != Visite.Service.URGENCE:
        messages.error(
            request,
            "Le paiement différé est réservé aux visites d'urgence.",
        )
        return redirect(
            "patients:detail_patient",
            patient_id=visite.patient_id,
        )

    if visite.est_payee:
        messages.info(
            request,
            "Cette visite est déjà payée. "
            "Aucune autorisation différée n'est nécessaire.",
        )
        return redirect(
            "patients:detail_patient",
            patient_id=visite.patient_id,
        )

    if request.method == "POST":
        engagement = request.POST.get(
            "engagement_paiement",
            "",
        ).strip()

        if not engagement:
            messages.error(
                request,
                "Veuillez renseigner l'engagement de paiement.",
            )
        else:
            visite.paiement_differe_autorise = True
            visite.engagement_paiement = engagement
            visite.autorise_par = request.user
            visite.date_autorisation = timezone.now()

            visite.save(
                update_fields=[
                    "paiement_differe_autorise",
                    "engagement_paiement",
                    "autorise_par",
                    "date_autorisation",
                ]
            )

            enregistrer_action(
                action=JournalAction.TypeAction.AUTRE,
                utilisateur=request.user,
                request=request,
                cible=visite.patient.numero_dossier,
                details=(
                    f"Autorisation de paiement différé "
                    f"pour la visite urgente #{visite.pk}. "
                    f"Engagement : {engagement}"
                ),
            )

            messages.success(
                request,
                "Urgence autorisée avec engagement de paiement.",
            )

            return redirect(
                "patients:detail_patient",
                patient_id=visite.patient_id,
            )

    return render(
        request,
        "paiements/autoriser_urgence.html",
        {"visite": visite},
    )


@login_required
def cloture_journaliere_caisse_view(request):
    # Seul le caissier peut effectuer sa propre clôture.
    if getattr(request.user, "role", None) != "CAISSIER":
        raise PermissionDenied

    date_cloture = timezone.localdate()

    cloture_existante = ClotureCaisse.objects.filter(
        caissier=request.user,
        date_cloture=date_cloture,
    ).first()

    total_attendu = Paiement.objects.filter(
        caissier=request.user,
        mode_paiement=Paiement.ModePaiement.ESPECES,
        statut_transaction=Paiement.StatutTransaction.CONFIRME,
        date_paiement__date=date_cloture,
    ).aggregate(
        total=Sum("montant_paye")
    )["total"] or Decimal("0.00")

    if cloture_existante is not None:
        total_attendu = cloture_existante.total_attendu

    if request.method == "POST" and cloture_existante is None:
        form = ClotureCaisseForm(request.POST)

        if form.is_valid():
            try:
                with transaction.atomic():
                    cloture = form.save(commit=False)
                    cloture.caissier = request.user
                    cloture.date_cloture = date_cloture
                    cloture.total_attendu = total_attendu
                    cloture.save()

                enregistrer_action(
                    action=JournalAction.TypeAction.AUTRE,
                    utilisateur=request.user,
                    request=request,
                    cible=f"Clôture caisse {date_cloture}",
                    details=(
                        f"Clôture de caisse enregistrée. "
                        f"Total attendu : {cloture.total_attendu} FCFA ; "
                        f"montant déclaré : {cloture.montant_declare} FCFA ; "
                        f"écart : {cloture.ecart} FCFA."
                    ),
                )

                messages.success(
                    request,
                    "Votre clôture de caisse a été enregistrée.",
                )

                return redirect(
                    "paiements:cloture_journaliere_caisse"
                )

            except IntegrityError:
                messages.error(
                    request,
                    "Une clôture existe déjà pour cette journée.",
                )
                return redirect(
                    "paiements:cloture_journaliere_caisse"
                )
    else:
        form = ClotureCaisseForm()

    return render(
        request,
        "paiements/cloture_caisse.html",
        {
            "form": form,
            "date_cloture": date_cloture,
            "total_attendu": total_attendu,
            "cloture": cloture_existante,
            "cloture_verrouillee": cloture_existante is not None,
        },
    )


@login_required
@medecin_chef_requis
def historique_clotures_caisse_view(request):
    clotures = ClotureCaisse.objects.select_related(
        "caissier"
    ).order_by(
        "-date_cloture",
        "-date_enregistrement",
    )

    return render(
        request,
        "paiements/historique_clotures_caisse.html",
        {
            "clotures": clotures,
        },
    )

@login_required
@medecin_chef_requis
def rapport_mensuel_caisse_view(request):
    aujourd_hui = timezone.localdate()

    try:
        mois = int(request.GET.get("mois", aujourd_hui.month))
        annee = int(request.GET.get("annee", aujourd_hui.year))

        if mois < 1 or mois > 12 or annee < 2000 or annee > aujourd_hui.year + 1:
            raise ValueError

    except (TypeError, ValueError):
        messages.error(request, "Le mois ou l'année sélectionné est invalide.")
        mois = aujourd_hui.month
        annee = aujourd_hui.year

    date_debut = date(annee, mois, 1)
    date_fin = date(annee, mois, monthrange(annee, mois)[1])

    paiements = Paiement.objects.filter(
        mode_paiement=Paiement.ModePaiement.ESPECES,
        statut_transaction=Paiement.StatutTransaction.CONFIRME,
        date_paiement__date__range=(date_debut, date_fin),
    )

    total_recettes = paiements.aggregate(
        total=Sum("montant_paye")
    )["total"] or Decimal("0.00")

    nombre_paiements = paiements.count()

    recettes_journalieres = paiements.values(
        "date_paiement__date"
    ).annotate(
        total=Sum("montant_paye"),
        nombre=Count("id"),
    ).order_by("date_paiement__date")

    recettes_caissiers = paiements.values(
        "caissier__username",
        "caissier__first_name",
        "caissier__last_name",
    ).annotate(
        total=Sum("montant_paye"),
        nombre=Count("id"),
    ).order_by("-total")

    clotures = ClotureCaisse.objects.filter(
        date_cloture__range=(date_debut, date_fin)
    )

    statistiques_ecarts = clotures.aggregate(
        total_ecarts=Sum("ecart"),
        total_ecarts_absolus=Sum(Abs("ecart")),
    )

    mois_options = [
    (1, "Janvier"),
    (2, "Février"),
    (3, "Mars"),
    (4, "Avril"),
    (5, "Mai"),
    (6, "Juin"),
    (7, "Juillet"),
    (8, "Août"),
    (9, "Septembre"),
    (10, "Octobre"),
    (11, "Novembre"),
    (12, "Décembre"),
]

    context = {
        "mois_options": mois_options,
        "mois": mois,
        "annee": annee,
        "date_debut": date_debut,
        "date_fin": date_fin,
        "total_recettes": total_recettes,
        "nombre_paiements": nombre_paiements,
        "recettes_journalieres": recettes_journalieres,
        "recettes_caissiers": recettes_caissiers,
        "nombre_clotures": clotures.count(),
        "total_ecarts": statistiques_ecarts["total_ecarts"] or Decimal("0.00"),
        "total_ecarts_absolus": statistiques_ecarts["total_ecarts_absolus"] or Decimal("0.00"),
    }

    return render(
        request,
        "paiements/rapport_mensuel_caisse.html",
        context,
    )