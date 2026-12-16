import 'package:flutter/material.dart';
import '../core/theme.dart';
import '../models/patient.dart';
import '../models/utilisateur.dart';
import '../services/patient_service.dart';

class PatientsScreen extends StatefulWidget {
  final UtilisateurSession session;

  const PatientsScreen({super.key, required this.session});

  @override
  State<PatientsScreen> createState() => _PatientsScreenState();
}

class _PatientsScreenState extends State<PatientsScreen> {
  final PatientService _patientService = PatientService();
  final TextEditingController _rechercheController = TextEditingController();

  List<Patient> _tousPatients = [];
  List<Patient> _patientsFiltres = [];
  bool _chargement = true;

  @override
  void initState() {
    super.initState();
    _charger();
    _rechercheController.addListener(_filtrer);
  }

  @override
  void dispose() {
    _rechercheController.dispose();
    super.dispose();
  }

  Future<void> _charger() async {
    setState(() => _chargement = true);
    final liste = await _patientService.chargerPatients(widget.session);
    if (!mounted) return;
    setState(() {
      _tousPatients = liste;
      _chargement = false;
    });
    _filtrer();
  }

  void _filtrer() {
    final q = _rechercheController.text.trim().toLowerCase();
    setState(() {
      if (q.isEmpty) {
        _patientsFiltres = List<Patient>.from(_tousPatients);
      } else {
        _patientsFiltres = _tousPatients.where((p) {
          return p.nomComplet.toLowerCase().contains(q) ||
              p.matricule.toLowerCase().contains(q) ||
              p.telephone.toLowerCase().contains(q);
        }).toList();
      }
    });
  }

  Future<void> _ouvrirFormulaireCreation() async {
    final formKey = GlobalKey<FormState>();
    final nomCtrl = TextEditingController();
    final prenomCtrl = TextEditingController();
    final telCtrl = TextEditingController();
    final adresseCtrl = TextEditingController();
    final naissanceCtrl = TextEditingController();
    final groupageCtrl = TextEditingController();
    String sexe = 'F';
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
                        'Nouveau dossier patient',
                        style: TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 14),
                      TextFormField(
                        controller: prenomCtrl,
                        decoration: const InputDecoration(
                          labelText: 'Prénom *',
                        ),
                        validator: (v) => (v == null || v.trim().isEmpty)
                            ? 'Prénom requis'
                            : null,
                      ),
                      const SizedBox(height: 10),
                      TextFormField(
                        controller: nomCtrl,
                        decoration: const InputDecoration(labelText: 'Nom *'),
                        validator: (v) => (v == null || v.trim().isEmpty)
                            ? 'Nom requis'
                            : null,
                      ),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          Expanded(
                            child: DropdownButtonFormField<String>(
                              initialValue: sexe,
                              decoration: const InputDecoration(
                                labelText: 'Sexe',
                              ),
                              items: const [
                                DropdownMenuItem(
                                  value: 'F',
                                  child: Text('Féminin (F)'),
                                ),
                                DropdownMenuItem(
                                  value: 'M',
                                  child: Text('Masculin (M)'),
                                ),
                              ],
                              onChanged: (val) {
                                if (val != null) {
                                  setModalState(() => sexe = val);
                                }
                              },
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: TextFormField(
                              controller: telCtrl,
                              keyboardType: TextInputType.phone,
                              decoration: const InputDecoration(
                                labelText: 'Téléphone *',
                              ),
                              validator: (v) => (v == null || v.trim().isEmpty)
                                  ? 'Téléphone requis'
                                  : null,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 10),
                      TextFormField(
                        controller: adresseCtrl,
                        decoration: const InputDecoration(
                          labelText: 'Adresse / Quartier',
                        ),
                      ),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          Expanded(
                            child: TextFormField(
                              controller: naissanceCtrl,
                              decoration: const InputDecoration(
                                labelText: 'Naissance (AAAA-MM-JJ)',
                              ),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: TextFormField(
                              controller: groupageCtrl,
                              decoration: const InputDecoration(
                                labelText: 'Groupage (ex: O+)',
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 18),
                      FilledButton.icon(
                        onPressed: enregistrement
                            ? null
                            : () async {
                                if (!formKey.currentState!.validate()) return;
                                setModalState(() => enregistrement = true);
                                final cree = await _patientService.creerPatient(
                                  session: widget.session,
                                  nom: nomCtrl.text,
                                  prenom: prenomCtrl.text,
                                  telephone: telCtrl.text,
                                  sexe: sexe,
                                  adresse: adresseCtrl.text,
                                  dateNaissance: naissanceCtrl.text,
                                  groupage: groupageCtrl.text,
                                );
                                if (!ctx.mounted) return;
                                Navigator.of(ctx).pop();
                                await _charger();
                                if (!mounted) return;
                                ScaffoldMessenger.of(context).showSnackBar(
                                  SnackBar(
                                    backgroundColor: SiraSanteTheme.succes,
                                    content: Text(
                                      'Patient ${cree.nomComplet} (${cree.matricule}) enregistré.',
                                    ),
                                  ),
                                );
                              },
                        icon: const Icon(Icons.save),
                        label: const Text('Enregistrer le patient'),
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

  void _afficherDetail(Patient patient) {
    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(patient.nomComplet),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Matricule : ${patient.matricule}'),
            const SizedBox(height: 6),
            Text('Sexe : ${patient.sexe}'),
            const SizedBox(height: 6),
            Text('Téléphone : ${patient.telephone}'),
            const SizedBox(height: 6),
            Text(
              'Adresse : ${patient.adresse.isEmpty ? "Non renseignée" : patient.adresse}',
            ),
            if (patient.dateNaissance != null &&
                patient.dateNaissance!.isNotEmpty) ...[
              const SizedBox(height: 6),
              Text('Naissance : ${patient.dateNaissance}'),
            ],
            if (patient.groupage != null && patient.groupage!.isNotEmpty) ...[
              const SizedBox(height: 6),
              Text('Groupage sanguin : ${patient.groupage}'),
            ],
          ],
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
        title: const Text('Patients'),
        actions: [
          IconButton(icon: const Icon(Icons.refresh), onPressed: _charger),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _ouvrirFormulaireCreation,
        backgroundColor: SiraSanteTheme.primaire,
        foregroundColor: Colors.white,
        icon: const Icon(Icons.person_add),
        label: const Text('Nouveau patient'),
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(12),
            child: TextField(
              controller: _rechercheController,
              decoration: InputDecoration(
                hintText: 'Rechercher par nom, matricule ou téléphone...',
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
          Expanded(
            child: _chargement
                ? const Center(child: CircularProgressIndicator())
                : _patientsFiltres.isEmpty
                ? const Center(child: Text('Aucun patient trouvé.'))
                : RefreshIndicator(
                    onRefresh: _charger,
                    child: ListView.builder(
                      padding: const EdgeInsets.fromLTRB(12, 0, 12, 84),
                      itemCount: _patientsFiltres.length,
                      itemBuilder: (context, index) {
                        final p = _patientsFiltres[index];
                        return Card(
                          margin: const EdgeInsets.only(bottom: 8),
                          child: ListTile(
                            leading: CircleAvatar(
                              backgroundColor: SiraSanteTheme.primaire
                                  .withValues(alpha: 0.12),
                              child: Text(
                                p.nom.isNotEmpty ? p.nom[0].toUpperCase() : 'P',
                                style: const TextStyle(
                                  color: SiraSanteTheme.primaire,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ),
                            title: Text(
                              p.nomComplet,
                              style: const TextStyle(
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                            subtitle: Text('${p.matricule} • ${p.telephone}'),
                            trailing: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                if (!p.synchronise)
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
                            onTap: () => _afficherDetail(p),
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
