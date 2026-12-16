import 'dart:convert';
import 'package:http/http.dart' as http;
import '../core/api_config.dart';
import '../models/utilisateur.dart';
import 'session_service.dart';

class AuthService {
  final SessionService _sessionService = SessionService();

  Future<UtilisateurSession> connecter({
    required String identifiant,
    required String motDePasse,
    required RoleUtilisateur roleSecours,
    bool modeDemoHorsLigne = false,
  }) async {
    final nomNettoye = identifiant.trim();
    if (nomNettoye.isEmpty) {
      throw Exception("Veuillez saisir votre nom d'utilisateur ou identifiant.");
    }

    if (!modeDemoHorsLigne) {
      try {
        final uri = Uri.parse('${ApiConfig.baseUrl}/auth/login/');
        final reponse = await http
            .post(
              uri,
              headers: {'Content-Type': 'application/json'},
              body: jsonEncode({
                'username': nomNettoye,
                'password': motDePasse,
              }),
            )
            .timeout(ApiConfig.timeout);

        if (reponse.statusCode == 200 || reponse.statusCode == 201) {
          final data = jsonDecode(reponse.body);
          final mapUtilisateur = data is Map<String, dynamic>
              ? (data['user'] is Map<String, dynamic>
                  ? Map<String, dynamic>.from(data['user'])
                  : Map<String, dynamic>.from(data))
              : <String, dynamic>{};

          if (data is Map<String, dynamic> && data['token'] != null) {
            mapUtilisateur['token'] = data['token'];
          } else if (data is Map<String, dynamic> && data['access'] != null) {
            mapUtilisateur['token'] = data['access'];
          }

          if ((mapUtilisateur['username'] ?? '').toString().isEmpty) {
            mapUtilisateur['username'] = nomNettoye;
          }

          final session = UtilisateurSession.fromJson(mapUtilisateur);
          await _sessionService.sauvegarderSession(session);
          return session;
        }

        if (reponse.statusCode == 400 || reponse.statusCode == 401) {
          throw Exception("Identifiants incorrects.");
        }
      } catch (e) {
        if (e.toString().contains("Identifiants incorrects")) {
          rethrow;
        }
        // Repli local/démo si le serveur API n'est pas encore démarré ou inaccessible
      }
    }

    final sessionLocale = UtilisateurSession(
      username: nomNettoye,
      nomComplet: _formaterNom(nomNettoye),
      role: roleSecours,
      token: 'local-session-${roleSecours.code.toLowerCase()}',
    );
    await _sessionService.sauvegarderSession(sessionLocale);
    return sessionLocale;
  }

  Future<void> deconnecter() async {
    await _sessionService.effacerSession();
  }

  String _formaterNom(String identifiant) {
    if (identifiant.isEmpty) return 'Agent SiraSanté';
    return identifiant[0].toUpperCase() + identifiant.substring(1);
  }
}