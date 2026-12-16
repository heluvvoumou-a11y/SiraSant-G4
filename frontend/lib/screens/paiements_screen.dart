import 'package:flutter/material.dart';
import '../core/theme.dart';
import '../models/paiement.dart';
import '../models/utilisateur.dart';
import '../services/paiement_service.dart';

class PaiementsScreen extends StatefulWidget {
  final UtilisateurSession session;

  const PaiementsScreen({super.key, required this.session});

  @override
  State<PaiementsScreen> createState() => _PaiementsScreenState();
}

class _PaiementsScreenState extends State<PaiementsScreen> {
  final PaiementService _service = PaiementService();
  List<TicketPaiement> _tickets = [];
  bool _chargement = true;

  @override
  void initState() {
    super.initState();
    _charger();
  }

  Future<void> _charger() async {
    setState(() => _chargement = true);
    final liste = await _service.chargerTickets(widget.session);
    if (!mounted) return;
    setState(() {
      _tickets = liste;
      _chargement = false;
    });
  }

  Future<void> _ouvrirCreationTicket() async {
    final formKey = GlobalKey<FormState>();
    final patientCtrl = TextEditingController();
    final prestationCtrl = TextEditingController(text: 'Consultation générale');
    final montantCtrl = TextEditingController(text: '2500');

    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Nouveau ticket'),
        content: Form(
          key: formKey,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextFormField(
                controller: patientCtrl,
                decoration: const InputDecoration(
                  labelText: 'Nom du patient *',
                ),
                validator: (v) =>
                    (v == null || v.trim().isEmpty) ? 'Patient requis' : null,
              ),
              const SizedBox(height: 10),
              TextFormField(
                controller: prestationCtrl,
                decoration: const InputDecoration(labelText: 'Prestation *'),
                validator: (v) => (v == null || v.trim().isEmpty)
                    ? 'Prestation requise'
                    : null,
              ),
              const SizedBox(height: 10),
              TextFormField(
                controller: montantCtrl,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(
                  labelText: 'Montant (FCFA) *',
                ),
                validator: (v) {
                  final n = int.tryParse(v?.trim() ?? '') ?? 0;
                  return n <= 0 ? 'Montant invalide' : null;
                },
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Annuler'),
          ),
          FilledButton(
            onPressed: () async {
              if (!formKey.currentState!.validate()) return;
              final montant = int.parse(montantCtrl.text.trim());
              await _service.creerTicket(
                session: widget.session,
                patientNom: patientCtrl.text,
                prestation: prestationCtrl.text,
                montantFcfa: montant,
              );
              if (!ctx.mounted) return;
              Navigator.of(ctx).pop();
              await _charger();
            },
            child: const Text('Créer'),
          ),
        ],
      ),
    );
  }

  Future<void> _ouvrirEncaissement(TicketPaiement ticket) async {
    String mode = 'ESPECES';
    String operateur = 'ORANGE_MONEY';

    await showDialog<void>(
      context: context,
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx, setDlgState) {
            return AlertDialog(
              title: Text('Encaisser ${ticket.numeroTicket}'),
              content: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text('Patient : ${ticket.patientNom}'),
                  Text('Prestation : ${ticket.prestation}'),
                  Text(
                    'Montant : ${ticket.montantFcfa} FCFA',
                    style: const TextStyle(fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 12),
                  DropdownButtonFormField<String>(
                    initialValue: mode,
                    decoration: const InputDecoration(
                      labelText: 'Mode de paiement',
                    ),
                    items: const [
                      DropdownMenuItem(
                        value: 'ESPECES',
                        child: Text('Espèces'),
                      ),
                      DropdownMenuItem(
                        value: 'MOBILE_MONEY',
                        child: Text('Mobile Money'),
                      ),
                    ],
                    onChanged: (val) {
                      if (val != null) setDlgState(() => mode = val);
                    },
                  ),
                  if (mode == 'MOBILE_MONEY') ...[
                    const SizedBox(height: 10),
                    DropdownButtonFormField<String>(
                      initialValue: operateur,
                      decoration: const InputDecoration(labelText: 'Opérateur'),
                      items: const [
                        DropdownMenuItem(
                          value: 'ORANGE_MONEY',
                          child: Text('Orange Money'),
                        ),
                        DropdownMenuItem(
                          value: 'MOOV_MONEY',
                          child: Text('Moov Money'),
                        ),
                        DropdownMenuItem(value: 'WAVE', child: Text('Wave')),
                      ],
                      onChanged: (val) {
                        if (val != null) setDlgState(() => operateur = val);
                      },
                    ),
                  ],
                ],
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.of(ctx).pop(),
                  child: const Text('Annuler'),
                ),
                FilledButton(
                  onPressed: () async {
                    final paye = await _service.encaisserTicket(
                      session: widget.session,
                      ticket: ticket,
                      modePaiement: mode,
                      operateurMobile: mode == 'MOBILE_MONEY'
                          ? operateur
                          : null,
                    );
                    if (!ctx.mounted) return;
                    Navigator.of(ctx).pop();
                    await _charger();
                    if (!mounted) return;
                    ScaffoldMessenger.of(context).showSnackBar(
                      SnackBar(
                        backgroundColor: SiraSanteTheme.succes,
                        content: Text(
                          'Encaissé (${paye.referencePaiement ?? ''})',
                        ),
                      ),
                    );
                  },
                  child: const Text('Confirmer le paiement'),
                ),
              ],
            );
          },
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Tickets & Paiements'),
        actions: [
          IconButton(icon: const Icon(Icons.refresh), onPressed: _charger),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _ouvrirCreationTicket,
        backgroundColor: SiraSanteTheme.primaire,
        foregroundColor: Colors.white,
        icon: const Icon(Icons.add),
        label: const Text('Nouveau ticket'),
      ),
      body: _chargement
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _charger,
              child: ListView.builder(
                padding: const EdgeInsets.fromLTRB(12, 12, 12, 84),
                itemCount: _tickets.length,
                itemBuilder: (context, index) {
                  final t = _tickets[index];
                  return Card(
                    margin: const EdgeInsets.only(bottom: 8),
                    child: ListTile(
                      leading: CircleAvatar(
                        backgroundColor:
                            (t.estPaye
                                    ? SiraSanteTheme.succes
                                    : Colors.orange.shade800)
                                .withValues(alpha: 0.14),
                        child: Icon(
                          t.estPaye ? Icons.check_circle : Icons.receipt_long,
                          color: t.estPaye
                              ? SiraSanteTheme.succes
                              : Colors.orange.shade800,
                        ),
                      ),
                      title: Text(
                        '${t.patientNom} — ${t.montantFcfa} FCFA',
                        style: const TextStyle(fontWeight: FontWeight.bold),
                      ),
                      subtitle: Text(
                        t.estPaye
                            ? '${t.prestation} • Payé (${t.referencePaiement ?? ''})'
                            : '${t.prestation} • En attente (${t.numeroTicket})',
                      ),
                      trailing: t.estPaye
                          ? const Icon(
                              Icons.verified,
                              color: SiraSanteTheme.succes,
                            )
                          : FilledButton(
                              onPressed: () => _ouvrirEncaissement(t),
                              child: const Text('Encaisser'),
                            ),
                    ),
                  );
                },
              ),
            ),
    );
  }
}
