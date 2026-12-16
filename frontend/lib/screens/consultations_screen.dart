import 'package:flutter/material.dart';
import '../core/theme.dart';
import '../models/consultation.dart';
import '../models/utilisateur.dart';
import '../services/consultation_service.dart';

class ConsultationsScreen extends StatefulWidget {
  final UtilisateurSession session;

  const ConsultationsScreen({super.key, required this.session});

  @override
  State<ConsultationsScreen> createState() => _ConsultationsScreenState();
}

class _ConsultationsScreenState extends State<ConsultationsScreen> {
  final ConsultationService _service = ConsultationService();
  final TextEditingController _rechercheController = TextEditingController();

  List<Consultation> _toutes = [];
  List<Consultation> _filtrees = [];
  String _filtreStatut = 'TOUS';
  bool _chargement = true;

  @override
  void initState() {
    super.initState();
    _charger();
    _rechercheController.addListener(_appliquerFiltres);
  }

  @override
  void dispose() {
    _rechercheController.dispose();
    super.dispose();
  }

  Future<void> _charger() async {
    setState(() => _chargement = true);
    final liste = await _service.chargerConsultations(widget.session);
    if (!mounted) return;
    setState(() {
      _toutes = liste;
      _chargement = false;
    });
    _appliquerFiltres();
  }

  void _appliquerFiltres() {
    final q = _rechercheController.text.trim().toLowerCase();
    setState(() {
      _filtrees = _toutes.where((c) {
        final matchStatut =
            _filtreStatut == 'TOUS' || c.statut == _filtreStatut;
        final matchTexte =
            q.isEmpty ||
            c.patientNom.toLowerCase().contains(q) ||
            c.patientMatricule.toLowerCase().contains(q) ||
            c.reference.toLowerCase().contains(q) ||
            c.motif.toLowerCase().contains(q);
        return matchStatut && matchTexte;
      }).toList();
    });
  }

  Future<void> _ouvrirFormulaireCreation() async {
    final formKey = GlobalKey<FormState>();
    final patientNomCtrl = TextEditingController();
    final matriculeCtrl = TextEditingController();
    final motifCtrl = TextEditingController();
    final diagnosticCtrl = TextEditingController();
    final prescriptionCtrl = TextEditingController();
    String statut = 'TERMINEE';
    bool enregistrement = false;

    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx, setModalState) {
            return Padding(
              padding: EdgeInsets.only(
                left: 20,
                right: 20,
                top: 20,
                bottom: MediaQuery.of(ctx).viewInsets.bottom + 24,
              ),
              child: SingleChildScrollView(
                child: Form(
                  key: formKey,
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Text(
                        'Nouvelle consultation',
                        style: TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 14),
                      TextFormField(
                        controller: patientNomCtrl,
                        decoration: const InputDecoration(
                          labelText: 'Nom complet du patient *',
                        ),
                        validator: (v) => (v == null || v.trim().isEmpty)
                            ? 'Patient requis'
                            : null,
                      ),
                      const SizedBox(height: 10),
                      TextFormField(
                        controller: matriculeCtrl,
                        decoration: const InputDecoration(
                          labelText: 'Matricule patient (ex: PAT-2026-001)',
                        ),
                      ),
                      const SizedBox(height: 10),
                      TextFormField(
                        controller: motifCtrl,
                        decoration: const InputDecoration(
                          labelText: 'Motif de consultation *',
                        ),
                        validator: (v) => (v == null || v.trim().isEmpty)
                            ? 'Motif requis'
                            : null,
                      ),
                      const SizedBox(height: 10),
                      TextFormField(
                        controller: diagnosticCtrl,
                        maxLines: 2,
                        decoration: const InputDecoration(
                          labelText: 'Diagnostic / observations',
                        ),
                      ),
                      const SizedBox(height: 10),
                      TextFormField(
                        controller: prescriptionCtrl,
                        maxLines: 2,
                        decoration: const InputDecoration(
                          labelText: 'Prescription / soins prodigués',
                        ),
                      ),
                      const SizedBox(height: 10),
                      DropdownButtonFormField<String>(
                        initialValue: statut,
                        decoration: const InputDecoration(labelText: 'Statut'),
                        items: const [
                          DropdownMenuItem(
                            value: 'EN_COURS',
                            child: Text('En cours'),
                          ),
                          DropdownMenuItem(
                            value: 'TERMINEE',
                            child: Text('Terminée'),
                          ),
                        ],
                        onChanged: (val) {
                          if (val != null) {
                            setModalState(() => statut = val);
                          }
                        },
                      ),
                      const SizedBox(height: 18),
                      FilledButton.icon(
                        onPressed: enregistrement
                            ? null
                            : () async {
                                if (!formKey.currentState!.validate()) return;
                                setModalState(() => enregistrement = true);
                                final cree = await _service.creerConsultation(
                                  session: widget.session,
                                  patientNom: patientNomCtrl.text,
                                  patientMatricule: matriculeCtrl.text,
                                  motif: motifCtrl.text,
                                  diagnostic: diagnosticCtrl.text,
                                  prescription: prescriptionCtrl.text,
                                  statut: statut,
                                );
                                if (!ctx.mounted) return;
                                Navigator.of(ctx).pop();
                                await _charger();
                                if (!mounted) return;
                                ScaffoldMessenger.of(context).showSnackBar(
                                  SnackBar(
                                    backgroundColor: SiraSanteTheme.succes,
                                    content: Text(
                                      'Consultation ${cree.reference} enregistrée.',
                                    ),
                                  ),
                                );
                              },
                        icon: const Icon(Icons.save),
                        label: const Text('Enregistrer la consultation'),
                      ),
                    ],
                  ),
                ),
              ),
            );
          },
        );
      },
    );
  }

  void _afficherDetail(Consultation c) {
    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('${c.reference} — ${c.patientNom}'),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Matricule : ${c.patientMatricule}'),
              const SizedBox(height: 6),
              Text('Praticien : ${c.praticienNom}'),
              const SizedBox(height: 6),
              Text('Date : ${c.dateConsultation}'),
              const SizedBox(height: 6),
              Text('Statut : ${c.statut}'),
              const Divider(height: 16),
              const Text(
                'Motif',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
              Text(c.motif.isEmpty ? 'Non renseigné' : c.motif),
              const SizedBox(height: 8),
              const Text(
                'Diagnostic',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
              Text(c.diagnostic.isEmpty ? 'Non renseigné' : c.diagnostic),
              const SizedBox(height: 8),
              const Text(
                'Prescription',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
              Text(c.prescription.isEmpty ? 'Aucune' : c.prescription),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Fermer'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Consultations'),
        actions: [
          IconButton(icon: const Icon(Icons.refresh), onPressed: _charger),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _ouvrirFormulaireCreation,
        backgroundColor: SiraSanteTheme.secondaire,
        foregroundColor: Colors.white,
        icon: const Icon(Icons.add_box),
        label: const Text('Nouvelle consultation'),
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 12, 12, 6),
            child: TextField(
              controller: _rechercheController,
              decoration: InputDecoration(
                hintText: 'Rechercher par patient, référence ou motif...',
                prefixIcon: const Icon(Icons.search),
                suffixIcon: _rechercheController.text.isNotEmpty
                    ? IconButton(
                        icon: const Icon(Icons.clear),
                        onPressed: () => _rechercheController.clear(),
                      )
                    : null,
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
            child: Row(
              children: [
                for (final entry in const [
                  ('TOUS', 'Tous'),
                  ('EN_COURS', 'En cours'),
                  ('TERMINEE', 'Terminées'),
                ]) ...[
                  ChoiceChip(
                    label: Text(entry.$2),
                    selected: _filtreStatut == entry.$1,
                    onSelected: (_) {
                      setState(() => _filtreStatut = entry.$1);
                      _appliquerFiltres();
                    },
                  ),
                  const SizedBox(width: 8),
                ],
              ],
            ),
          ),
          Expanded(
            child: _chargement
                ? const Center(child: CircularProgressIndicator())
                : _filtrees.isEmpty
                ? const Center(child: Text('Aucune consultation trouvée.'))
                : RefreshIndicator(
                    onRefresh: _charger,
                    child: ListView.builder(
                      padding: const EdgeInsets.fromLTRB(12, 6, 12, 84),
                      itemCount: _filtrees.length,
                      itemBuilder: (context, index) {
                        final c = _filtrees[index];
                        final estEnCours = c.statut == 'EN_COURS';
                        return Card(
                          margin: const EdgeInsets.only(bottom: 8),
                          child: ListTile(
                            leading: CircleAvatar(
                              backgroundColor:
                                  (estEnCours
                                          ? Colors.orange
                                          : SiraSanteTheme.succes)
                                      .withValues(alpha: 0.14),
                              child: Icon(
                                Icons.medical_services_outlined,
                                color: estEnCours
                                    ? Colors.orange.shade800
                                    : SiraSanteTheme.succes,
                              ),
                            ),
                            title: Text(
                              '${c.patientNom} (${c.reference})',
                              style: const TextStyle(
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                            subtitle: Text(
                              '${c.motif} • ${c.dateConsultation}',
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                            ),
                            trailing: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                if (!c.synchronise)
                                  const Padding(
                                    padding: EdgeInsets.only(right: 6),
                                    child: Icon(
                                      Icons.cloud_off,
                                      size: 18,
                                      color: Colors.orange,
                                    ),
                                  ),
                                const Icon(Icons.chevron_right),
                              ],
                            ),
                            onTap: () => _afficherDetail(c),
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
