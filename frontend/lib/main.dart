import 'package:flutter/material.dart';
import 'core/theme.dart';
import 'models/utilisateur.dart';
import 'services/session_service.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const SiraSanteApp());
}

class SiraSanteApp extends StatelessWidget {
  const SiraSanteApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'SiraSanté',
      debugShowCheckedModeBanner: false,
      theme: SiraSanteTheme.lightTheme,
      home: const DemarrageEcran(),
    );
  }
}

class DemarrageEcran extends StatefulWidget {
  const DemarrageEcran({super.key});

  @override
  State<DemarrageEcran> createState() => _DemarrageEcranState();
}

class _DemarrageEcranState extends State<DemarrageEcran> {
  final SessionService _sessionService = SessionService();
  UtilisateurSession? _session;
  bool _chargement = true;

  @override
  void initState() {
    super.initState();
    _verifierSession();
  }

  Future<void> _verifierSession() async {
    final session = await _sessionService.chargerSession();
    if (!mounted) return;
    setState(() {
      _session = session;
      _chargement = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_chargement) {
      return const Scaffold(
        body: Center(child: CircularProgressIndicator()),
      );
    }

    return Scaffold(
      appBar: AppBar(title: const Text('SiraSanté')),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.health_and_safety, size: 64, color: SiraSanteTheme.primaire),
              const SizedBox(height: 16),
              const Text(
                'SiraSanté — Gestion de Centre de Santé',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 8),
              Text(
                _session != null
                    ? 'Session active : ${_session!.nomComplet} (${_session!.role.libelle})'
                    : 'Socle initialisé — Écran de connexion à venir à l\'étape suivante.',
                textAlign: TextAlign.center,
              ),
            ],
          ),
        ),
      ),
    );
  }
}