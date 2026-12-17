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
  Map<String, dynamic> _options = {};

  bool _chargement = true;
  String? _erreur;

  List<Map<String, dynamic>> _listeOptions(String cle) {
    final valeur = _options[cle];

    if (valeur is! List) return [];

    return valeur
        .whereType<Map>()
        .map((element) => Map<String, dynamic>.from(element))
        .toList();
  }

  int? _id(dynamic valeur) {
    if (valeur is int) return valeur;
    return int.tryParse(valeur?.toString() ?? '');
  }

  int _montant(dynamic valeur) {
    if (valeur is num) return valeur.round();
    return double.tryParse(valeur?.toString() ?? '')?.round() ?? 0;
  }

  @override
  void initState() {
    super.initState();
    _charger();
  }

  Future<void> _charger() async {
    setState(() {
      _chargement = true;
      _erreur = null;
    });

    try {
      final resultats = await Future.wait([
        _service.chargerTickets(widget.session),
        _service.chargerOptions(widget.session),
      ]);

      if (!mounted) return;

      setState(() {
        _tickets = resultats[0] as List<TicketPaiement>;
        _options = resultats[1] as Map<String, dynamic>;
        _chargement = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _chargement = false;
        _erreur = e.toString();
      });
    }
  }

  Future<void> _ouvrirCreationTicket() async {
    final patients = _listeOptions('patients');
    final visites = _listeOptions('visites');
    final prestations = _listeOptions('prestations');

    if (patients.isEmpty || visites.isEmpty || prestations.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Il faut au moins un patient, une visite et une prestation.',
          ),
        ),
      );
      return;
    }

    int? patientId;
    int? visiteId;
    int? prestationId;
    bool enregistrement = false;

    await showDialog<void>(
      context: context,
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx, setDlgState) {
            final visitesDisponibles = visites.where((visite) {
              return patientId != null &&
                  _id(visite['patient_id']) == patientId;
            }).toList();

            final visiteChoisie = visites.where((visite) {
              return _id(visite['id']) == visiteId;
            }).firstOrNull;

            final serviceVisite = visiteChoisie?['service'];

            final prestationsDisponibles = prestations.where((prestation) {
              return serviceVisite == null ||
                  prestation['service'] == serviceVisite ||
                  prestation['service'] == '';
            }).toList();

            return AlertDialog(
              title: const Text('Nouveau ticket'),
              content: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    DropdownButtonFormField<int>(
                      initialValue: patientId,
                      isExpanded: true,
                      decoration: const InputDecoration(
                        labelText: 'Patient *',
                      ),
                      items: patients.map((patient) {
                        final id = _id(patient['id']);
                        return DropdownMenuItem<int>(
                          value: id,
                          child: Text(
                            '${patient['nom']} ${patient['prenom']}',
                          ),
                        );
                      }).toList(),
                      onChanged: enregistrement
                          ? null
                          : (value) {
                              setDlgState(() {
                                patientId = value;
                                visiteId = null;
                                prestationId = null;
                              });
                            },
                    ),
                    const SizedBox(height: 12),
                    DropdownButtonFormField<int>(
                      initialValue: visiteId,
                      isExpanded: true,
                      decoration: const InputDecoration(
                        labelText: 'Visite *',
                      ),
                      items: visitesDisponibles.map((visite) {
                        final id = _id(visite['id']);
                        return DropdownMenuItem<int>(
                          value: id,
                          child: Text(
                            '${visite['service']} - ${visite['statut']}',
                          ),
                        );
                      }).toList(),
                      onChanged: patientId == null || enregistrement
                          ? null
                          : (value) {
                              setDlgState(() {
                                visiteId = value;
                                prestationId = null;
                              });
                            },
                    ),
                    const SizedBox(height: 12),
                    DropdownButtonFormField<int>(
                      initialValue: prestationId,
                      isExpanded: true,
                      decoration: const InputDecoration(
                        labelText: 'Prestation *',
                      ),
                      items: prestationsDisponibles.map((prestation) {
                        final id = _id(prestation['id']);
                        return DropdownMenuItem<int>(
                          value: id,
                          child: Text(
                            '${prestation['libelle']} - '
                            '${_montant(prestation['tarif'])} FCFA',
                          ),
                        );
                      }).toList(),
                      onChanged: visiteId == null || enregistrement
                          ? null
                          : (value) {
                              setDlgState(() {
                                prestationId = value;
                              });
                            },
                    ),
                  ],
                ),
              ),
              actions: [
                TextButton(
                  onPressed: enregistrement
                      ? null
                      : () => Navigator.of(ctx).pop(),
                  child: const Text('Annuler'),
                ),
                FilledButton(
                  onPressed: enregistrement
                      ? null
                      : () async {
                          if (patientId == null ||
                              visiteId == null ||
                              prestationId == null) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(
                                content: Text(
                                  'Sélectionne le patient, la visite '
                                  'et la prestation.',
                                ),
                              ),
                            );
                            return;
                          }

                          setDlgState(() => enregistrement = true);

                          try {
                            await _service.creerTicket(
                              session: widget.session,
                              patientId: patientId!,
                              visiteId: visiteId!,
                              prestationId: prestationId!,
                            );

                            if (!ctx.mounted) return;
                            Navigator.of(ctx).pop();
                            await _charger();

                            if (!mounted) return;
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(
                                content: Text('Ticket créé avec succès.'),
                              ),
                            );
                          } catch (e) {
                            if (!ctx.mounted) return;

                            setDlgState(() => enregistrement = false);

                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(content: Text(e.toString())),
                            );
                          }
                        },
                  child: enregistrement
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                          ),
                        )
                      : const Text('Créer'),
                ),
              ],
            );
          },
        );
      },
    );
  }

  Future<void> _ouvrirEncaissement(TicketPaiement ticket) async {
    String mode = 'ESPECES';
    String operateur = 'ORANGE_MONEY';
    final telephoneCtrl = TextEditingController();

    await showDialog<void>(
      context: context,
      builder: (ctx) {
        bool enregistrement = false;

        return StatefulBuilder(
          builder: (ctx, setDlgState) {
            return AlertDialog(
              title: Text('Encaisser ${ticket.numeroTicket}'),
              content: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text('Patient : ${ticket.patientNom}'),
                    Text('Prestation : ${ticket.prestation}'),
                    Text(
                      'Montant : ${ticket.montantFcfa} FCFA',
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                      ),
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
                      onChanged: enregistrement
                          ? null
                          : (value) {
                              if (value != null) {
                                setDlgState(() => mode = value);
                              }
                            },
                    ),
                    if (mode == 'MOBILE_MONEY') ...[
                      const SizedBox(height: 10),
                      DropdownButtonFormField<String>(
                        initialValue: operateur,
                        decoration: const InputDecoration(
                          labelText: 'Opérateur',
                        ),
                        items: const [
                          DropdownMenuItem(
                            value: 'ORANGE_MONEY',
                            child: Text('Orange Money'),
                          ),
                          DropdownMenuItem(
                            value: 'MOOV_MONEY',
                            child: Text('Moov Money'),
                          ),
                          DropdownMenuItem(
                            value: 'WAVE',
                            child: Text('Wave'),
                          ),
                        ],
                        onChanged: enregistrement
                            ? null
                            : (value) {
                                if (value != null) {
                                  setDlgState(() => operateur = value);
                                }
                              },
                      ),
                      const SizedBox(height: 10),
                      TextField(
                        controller: telephoneCtrl,
                        keyboardType: TextInputType.phone,
                        decoration: const InputDecoration(
                          labelText: 'Téléphone du payeur *',
                          hintText: 'Ex. 70 00 00 00',
                        ),
                      ),
                    ],
                  ],
                ),
              ),
              actions: [
                TextButton(
                  onPressed: enregistrement
                      ? null
                      : () => Navigator.of(ctx).pop(),
                  child: const Text('Annuler'),
                ),
                FilledButton(
                  onPressed: enregistrement
                      ? null
                      : () async {
                          if (mode == 'MOBILE_MONEY' &&
                              telephoneCtrl.text.trim().isEmpty) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(
                                content: Text(
                                  'Saisis le téléphone du payeur.',
                                ),
                              ),
                            );
                            return;
                          }

                          setDlgState(() => enregistrement = true);

                          try {
                            final paye = await _service.encaisserTicket(
                              session: widget.session,
                              ticket: ticket,
                              modePaiement: mode,
                              operateurMobile: mode == 'MOBILE_MONEY'
                                  ? operateur
                                  : null,
                              telephonePayeur: mode == 'MOBILE_MONEY'
                                  ? telephoneCtrl.text.trim()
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
                                  'Paiement enregistré : '
                                  '${paye.referencePaiement ?? ''}',
                                ),
                              ),
                            );
                          } catch (e) {
                            if (!ctx.mounted) return;

                            setDlgState(() => enregistrement = false);

                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(content: Text(e.toString())),
                            );
                          }
                        },
                  child: enregistrement
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                          ),
                        )
                      : const Text('Confirmer le paiement'),
                ),
              ],
            );
          },
        );
      },
    );

    telephoneCtrl.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Tickets & Paiements'),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: _charger,
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _chargement ? null : _ouvrirCreationTicket,
        backgroundColor: SiraSanteTheme.primaire,
        foregroundColor: Colors.white,
        icon: const Icon(Icons.add),
        label: const Text('Nouveau ticket'),
      ),
      body: _chargement
          ? const Center(child: CircularProgressIndicator())
          : _erreur != null
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(
                          Icons.error_outline,
                          size: 42,
                          color: Colors.red,
                        ),
                        const SizedBox(height: 12),
                        Text(
                          _erreur!,
                          textAlign: TextAlign.center,
                        ),
                        const SizedBox(height: 12),
                        FilledButton(
                          onPressed: _charger,
                          child: const Text('Réessayer'),
                        ),
                      ],
                    ),
                  ),
                )
              : RefreshIndicator(
                  onRefresh: _charger,
                  child: _tickets.isEmpty
                      ? ListView(
                          children: const [
                            SizedBox(height: 150),
                            Center(
                              child: Text('Aucun ticket pour le moment.'),
                            ),
                          ],
                        )
                      : ListView.builder(
                          padding: const EdgeInsets.fromLTRB(
                            12,
                            12,
                            12,
                            84,
                          ),
                          itemCount: _tickets.length,
                          itemBuilder: (context, index) {
                            final ticket = _tickets[index];

                            return Card(
                              margin: const EdgeInsets.only(bottom: 8),
                              child: ListTile(
                                leading: CircleAvatar(
                                  backgroundColor:
                                      (ticket.estPaye
                                              ? SiraSanteTheme.succes
                                              : Colors.orange.shade800)
                                          .withValues(alpha: 0.14),
                                  child: Icon(
                                    ticket.estPaye
                                        ? Icons.check_circle
                                        : Icons.receipt_long,
                                    color: ticket.estPaye
                                        ? SiraSanteTheme.succes
                                        : Colors.orange.shade800,
                                  ),
                                ),
                                title: Text(
                                  '${ticket.patientNom} — '
                                  '${ticket.montantFcfa} FCFA',
                                  style: const TextStyle(
                                    fontWeight: FontWeight.bold,
                                  ),
                                ),
                                subtitle: Text(
                                  ticket.estPaye
                                      ? '${ticket.prestation} • Payé '
                                          '(${ticket.referencePaiement ?? ''})'
                                      : '${ticket.prestation} • En attente '
                                          '(${ticket.numeroTicket})',
                                ),
                                trailing: ticket.estPaye
                                    ? const Icon(
                                        Icons.verified,
                                        color: SiraSanteTheme.succes,
                                      )
                                    : FilledButton(
                                        onPressed: () {
                                          _ouvrirEncaissement(ticket);
                                        },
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