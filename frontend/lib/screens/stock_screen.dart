import 'package:flutter/material.dart';
import '../core/role_permissions.dart';
import '../core/theme.dart';
import '../models/medicament.dart';
import '../models/utilisateur.dart';
import '../services/stock_service.dart';

class StockScreen extends StatefulWidget {
  final UtilisateurSession session;

  const StockScreen({super.key, required this.session});

  @override
  State<StockScreen> createState() => _StockScreenState();
}

class _StockScreenState extends State<StockScreen> {
  final StockService _service = StockService();
  List<Medicament> _medicaments = [];
  bool _alertesUniquement = false;
  bool _chargement = true;

  @override
  void initState() {
    super.initState();
    _charger();
  }

  Future<void> _charger() async {
    setState(() => _chargement = true);
    final liste = await _service.chargerMedicaments(widget.session);
    if (!mounted) return;
    setState(() {
      _medicaments = liste;
      _chargement = false;
    });
  }

  Future<void> _ouvrirDialogueMouvement(Medicament med) async {
    final qteCtrl = TextEditingController(text: '1');
    String typeMouvement = 'SORTIE';
    String? erreurLocale;

    await showDialog<void>(
      context: context,
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx, setDlgState) {
            return AlertDialog(
              title: Text(med.nom),
              content: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text('Stock actuel : ${med.quantiteStock} (${med.forme})'),
                  Text('Seuil d\'alerte : ${med.seuilAlerte}'),
                  const SizedBox(height: 12),
                  DropdownButtonFormField<String>(
                    initialValue: typeMouvement,
                    decoration: const InputDecoration(
                      labelText: 'Type de mouvement',
                    ),
                    items: const [
                      DropdownMenuItem(
                        value: 'ENTREE',
                        child: Text('Entrée en stock (+)'),
                      ),
                      DropdownMenuItem(
                        value: 'SORTIE',
                        child: Text('Sortie de stock (-)'),
                      ),
                    ],
                    onChanged: (val) {
                      if (val != null) {
                        setDlgState(() {
                          typeMouvement = val;
                          erreurLocale = null;
                        });
                      }
                    },
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: qteCtrl,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(labelText: 'Quantité'),
                  ),
                  if (erreurLocale != null) ...[
                    const SizedBox(height: 8),
                    Text(
                      erreurLocale!,
                      style: const TextStyle(
                        color: SiraSanteTheme.alerte,
                        fontSize: 12,
                      ),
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
                    final qte = int.tryParse(qteCtrl.text.trim()) ?? 0;
                    try {
                      await _service.enregistrerMouvement(
                        session: widget.session,
                        medicament: med,
                        typeMouvement: typeMouvement,
                        quantite: qte,
                      );
                      if (!ctx.mounted) return;
                      Navigator.of(ctx).pop();
                      await _charger();
                      if (!mounted) return;
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(
                          backgroundColor: SiraSanteTheme.succes,
                          content: Text('Mouvement de stock enregistré.'),
                        ),
                      );
                    } catch (e) {
                      setDlgState(() {
                        erreurLocale = e.toString().replaceFirst(
                          'Exception: ',
                          '',
                        );
                      });
                    }
                  },
                  child: const Text('Valider'),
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
    final perms = RolePermissions(UserRole.fromApi(widget.session.role.code));
    final affiche = _alertesUniquement
        ? _medicaments.where((m) => m.estEnAlerte).toList()
        : _medicaments;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Stock de médicaments'),
        actions: [
          IconButton(icon: const Icon(Icons.refresh), onPressed: _charger),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 12, 12, 4),
            child: Row(
              children: [
                FilterChip(
                  label: const Text('Alertes stock bas uniquement'),
                  selected: _alertesUniquement,
                  onSelected: (val) => setState(() => _alertesUniquement = val),
                ),
              ],
            ),
          ),
          Expanded(
            child: _chargement
                ? const Center(child: CircularProgressIndicator())
                : affiche.isEmpty
                ? const Center(child: Text('Aucun médicament à afficher.'))
                : RefreshIndicator(
                    onRefresh: _charger,
                    child: ListView.builder(
                      padding: const EdgeInsets.all(12),
                      itemCount: affiche.length,
                      itemBuilder: (context, index) {
                        final m = affiche[index];
                        final alerte = m.estEnAlerte;
                        return Card(
                          margin: const EdgeInsets.only(bottom: 8),
                          child: ListTile(
                            leading: CircleAvatar(
                              backgroundColor:
                                  (alerte
                                          ? SiraSanteTheme.alerte
                                          : SiraSanteTheme.succes)
                                      .withValues(alpha: 0.14),
                              child: Icon(
                                alerte
                                    ? Icons.warning_amber_rounded
                                    : Icons.medication,
                                color: alerte
                                    ? SiraSanteTheme.alerte
                                    : SiraSanteTheme.succes,
                              ),
                            ),
                            title: Text(
                              '${m.nom} (${m.code})',
                              style: const TextStyle(
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                            subtitle: Text(
                              'Stock : ${m.quantiteStock} ${m.forme} • Seuil : ${m.seuilAlerte}',
                            ),
                            trailing: perms.canEditStock
                                ? IconButton(
                                    icon: const Icon(Icons.swap_vert),
                                    tooltip: 'Entrée / Sortie',
                                    onPressed: () =>
                                        _ouvrirDialogueMouvement(m),
                                  )
                                : null,
                            onTap: perms.canEditStock
                                ? () => _ouvrirDialogueMouvement(m)
                                : null,
                          ),
                        );
                      },
                    ),
                  ),
          ),
        ],
      ),
    );
  }
}
