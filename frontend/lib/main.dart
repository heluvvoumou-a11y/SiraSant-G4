import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

/// Adresse de l'API Django (application lancée dans Edge sur le même ordinateur).
const apiUrl = 'http://127.0.0.1:8000/api';

String? jeton;
bool peutCreer = false;

Future<Map<String, dynamic>> appel(String chemin,
    {Map<String, dynamic>? envoi}) async {
  final url = Uri.parse('$apiUrl$chemin');
  final entetes = {
    'Content-Type': 'application/json',
    if (jeton != null) 'Authorization': 'Bearer $jeton',
  };
  final http.Response reponse;
  try {
    final requete = envoi == null
        ? http.get(url, headers: entetes)
        : http.post(url, headers: entetes, body: jsonEncode(envoi));
    reponse = await requete.timeout(const Duration(seconds: 15));
  } catch (_) {
    throw 'Serveur Django injoignable. Vérifiez « runserver ».';
  }
  final Map<String, dynamic> donnees;
  try {
    donnees = jsonDecode(utf8.decode(reponse.bodyBytes));
  } catch (_) {
    throw 'Erreur du serveur (${reponse.statusCode}).';
  }
  if (reponse.statusCode >= 400) throw donnees['erreur'] ?? 'Erreur.';
  return donnees;
}

void message(BuildContext context, Object texte) {
  ScaffoldMessenger.of(context)
      .showSnackBar(SnackBar(content: Text('$texte')));
}

void main() => runApp(MaterialApp(
      title: 'SiraSanté',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(colorSchemeSeed: Colors.teal),
      home: const PageConnexion(),
    ));

class PageConnexion extends StatefulWidget {
  const PageConnexion({super.key});

  @override
  State<PageConnexion> createState() => _PageConnexionState();
}

class _PageConnexionState extends State<PageConnexion> {
  final nom = TextEditingController();
  final motDePasse = TextEditingController();

  Future<void> connecter() async {
    try {
      jeton = null;
      final r = await appel('/connexion/',
          envoi: {'username': nom.text, 'password': motDePasse.text});
      jeton = r['jeton'];
      peutCreer = r['peut_creer'];
      motDePasse.clear();
      if (!mounted) return;
      Navigator.push(
          context, MaterialPageRoute(builder: (_) => const PagePatients()));
    } catch (e) {
      if (mounted) message(context, e);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('SiraSanté')),
      body: ListView(padding: const EdgeInsets.all(24), children: [
        TextField(
            controller: nom,
            decoration:
                const InputDecoration(labelText: "Nom d'utilisateur")),
        TextField(
            controller: motDePasse,
            obscureText: true,
            onSubmitted: (_) => connecter(),
            decoration: const InputDecoration(labelText: 'Mot de passe')),
        const SizedBox(height: 24),
        FilledButton(onPressed: connecter, child: const Text('Se connecter')),
      ]),
    );
  }
}

class PagePatients extends StatefulWidget {
  const PagePatients({super.key});

  @override
  State<PagePatients> createState() => _PagePatientsState();
}

class _PagePatientsState extends State<PagePatients> {
  List<dynamic> patients = [];

  String recherche = '';

  @override
  void initState() {
    super.initState();
    charger();
  }

  Future<void> charger() async {
    try {
      final r =
          await appel('/patients/?q=${Uri.encodeQueryComponent(recherche)}');
      if (mounted) setState(() => patients = r['patients']);
    } catch (e) {
      if (mounted) message(context, e);
    }
  }

  Future<void> ouvrir(Widget page) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => page));
    charger();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Patients')),
      floatingActionButton: peutCreer
          ? FloatingActionButton.extended(
              onPressed: () => ouvrir(const PageNouveauPatient()),
              icon: const Icon(Icons.add),
              label: const Text('Nouveau patient'))
          : null,
      body: Column(children: [
        Padding(
          padding: const EdgeInsets.all(12),
          child: TextField(
            decoration: const InputDecoration(
                labelText: 'Rechercher (numéro, nom, téléphone) puis Entrée',
                prefixIcon: Icon(Icons.search)),
            onSubmitted: (texte) {
              recherche = texte.trim();
              charger();
            },
          ),
        ),
        Expanded(
          child: patients.isEmpty
              ? const Center(child: Text('Aucun patient.'))
              : ListView(children: [
                  for (final p in patients)
                    ListTile(
                      title: Text('${p['nom']} ${p['prenom']}'),
                      subtitle: Text(
                          '${p['numero_dossier']} • ${p['telephone']}'),
                      onTap: () => ouvrir(PageFiche(id: p['id'])),
                    ),
                ]),
        ),
      ]),
    );
  }
}

class PageNouveauPatient extends StatefulWidget {
  const PageNouveauPatient({super.key});

  @override
  State<PageNouveauPatient> createState() => _PageNouveauPatientState();
}

class _PageNouveauPatientState extends State<PageNouveauPatient> {
  static const libelles = {
    'nom': 'Nom',
    'prenom': 'Prénom',
    'date_naissance': 'Date de naissance (AAAA-MM-JJ)',
    'age_declare': 'Âge (si date inconnue)',
    'telephone': 'Téléphone',
    'adresse_quartier': 'Adresse / Quartier',
    'personne_contact_nom': 'Personne à contacter',
    'personne_contact_telephone': 'Téléphone du contact',
  };

  final champs = {
    for (final cle in libelles.keys) cle: TextEditingController()
  };
  String sexe = 'M';
  bool envoiEnCours = false;

  Future<void> enregistrer() async {
    setState(() => envoiEnCours = true); // évite le double clic
    try {
      final r = await appel('/patients/', envoi: {
        for (final c in champs.entries) c.key: c.value.text.trim(),
        'sexe': sexe,
      });
      if (!mounted) return;
      message(context, 'Dossier créé : ${r['numero_dossier']}');
      Navigator.pop(context);
    } catch (e) {
      if (!mounted) return;
      message(context, e);
      setState(() => envoiEnCours = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Nouveau patient')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(children: [
          for (final c in champs.entries)
            TextField(
                controller: c.value,
                decoration: InputDecoration(labelText: libelles[c.key])),
          DropdownButtonFormField<String>(
            initialValue: sexe,
            decoration: const InputDecoration(labelText: 'Sexe'),
            items: const [
              DropdownMenuItem(value: 'M', child: Text('Masculin')),
              DropdownMenuItem(value: 'F', child: Text('Féminin')),
            ],
            onChanged: (valeur) => sexe = valeur!,
          ),
          const SizedBox(height: 24),
          FilledButton(
              onPressed: envoiEnCours ? null : enregistrer,
              child: const Text('Enregistrer le dossier')),
        ]),
      ),
    );
  }
}

class PageFiche extends StatefulWidget {
  const PageFiche({super.key, required this.id});

  final int id;

  @override
  State<PageFiche> createState() => _PageFicheState();
}

class _PageFicheState extends State<PageFiche> {
  Map<String, dynamic>? patient;
  bool envoiEnCours = false;

  @override
  void initState() {
    super.initState();
    charger();
  }

  Future<void> charger() async {
    try {
      final r = await appel('/patients/${widget.id}/');
      if (mounted) setState(() => patient = r);
    } catch (e) {
      if (mounted) message(context, e);
    }
  }

  Future<void> nouvelleVisite() async {
    final code = await showDialog<String>(
      context: context,
      builder: (dialogue) => SimpleDialog(
        title: const Text('Type de prestation'),
        children: [
          for (final s in patient!['services'])
            SimpleDialogOption(
                onPressed: () => Navigator.pop(dialogue, s['code'] as String),
                child: Text(s['nom'])),
        ],
      ),
    );
    if (code == null || !mounted) return;
    setState(() => envoiEnCours = true);
    try {
      await appel('/patients/${widget.id}/visites/',
          envoi: {'service': code});
      if (mounted) message(context, 'Visite enregistrée.');
      await charger();
    } catch (e) {
      if (mounted) message(context, e);
    }
    if (mounted) setState(() => envoiEnCours = false);
  }

  @override
  Widget build(BuildContext context) {
    final p = patient;
    return Scaffold(
      appBar: AppBar(title: Text(p?['numero_dossier'] ?? 'Dossier')),
      floatingActionButton: peutCreer && p != null
          ? FloatingActionButton.extended(
              onPressed: envoiEnCours ? null : nouvelleVisite,
              icon: const Icon(Icons.add),
              label: const Text('Nouvelle visite'))
          : null,
      body: p == null
          ? const Center(child: CircularProgressIndicator())
          : ListView(padding: const EdgeInsets.all(16), children: [
              Text('${p['nom']} ${p['prenom']}',
                  style: Theme.of(context).textTheme.headlineSmall),
              Text('Sexe : ${p['sexe']}'),
              Text('Date de naissance : ${p['date_naissance']}'),
              Text('Âge déclaré : ${p['age_declare'] ?? '—'}'),
              Text('Téléphone : ${p['telephone']}'),
              Text('Adresse : ${p['adresse_quartier']}'),
              Text('Contact : ${p['personne_contact_nom']} '
                  '${p['personne_contact_telephone']}'),
              const Divider(height: 32),
              Text('Historique des visites (${p['visites'].length})',
                  style: Theme.of(context).textTheme.titleMedium),
              for (final v in p['visites'])
                ListTile(
                  title: Text(v['service']),
                  subtitle: Text('${v['date']} • ${v['statut']} • '
                      '${v['payee'] ? 'Payée' : 'Non payée'}'),
                ),
              const SizedBox(height: 80),
            ]),
    );
  }
}
