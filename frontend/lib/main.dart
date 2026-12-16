import 'package:flutter/material.dart';
import 'core/theme.dart';
import 'models/utilisateur.dart';
import 'screens/login_screen.dart';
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
      home: const EcranRacine(),
    );
  }
}

class EcranRacine extends StatefulWidget {
  const EcranRacine({super.key});

  @override
  State<EcranRacine> createState() => _EcranRacineState();
}

class _EcranRacineState extends State<EcranRacine> {
  final SessionService _sessionService = SessionService();
  UtilisateurSession? _session;
  bool _chargement = true;

  @override
  void initState() {
    super.initState();
    _chargerSessionInitiale();
  }

  Future<void> _chargerSessionInitiale() async {
    final session = await _sessionService.chargerSession();
    if (!mounted) return;
    setState(() {
      _session = session;
      _chargement = false;
    });
  }

  void _onConnexion(UtilisateurSession session) {
    setState(() {
      _session = session;
    });
  }

  Future<void> _onDeconnexion() async {
    await _sessionService.effacerSession();
    if (!mounted) return;
    setState(() {
      _session = null;
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_chargement) {
      return const Scaffold(
        body: Center(child: CircularProgressIndicator()),
      );
    }

    if (_session == null) {
      return LoginScreen(onConnexionReussie: _onConnexion);
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('SiraSanté — Session active'),
        actions: [
          IconButton(
            icon: const Icon(Icons.logout),
            tooltip: 'Déconnexion',
            onPressed: _onDeconnexion,
          ),
        ],
      ),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.verified_user, size: 56, color: SiraSanteTheme.succes),
              const SizedBox(height: 12),
              Text(
                'Connecté : ${_session!.nomComplet}',
                style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 6),
              Text('Rôle : ${_session!.role.libelle}'),
              const SizedBox(height: 20),
              OutlinedButton.icon(
                onPressed: _onDeconnexion,
                icon: const Icon(Icons.logout),
                label: const Text('Se déconnecter'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}