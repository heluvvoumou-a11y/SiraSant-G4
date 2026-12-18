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
  }) async {
    final nomNettoye = identifiant.trim();

    if (nomNettoye.isEmpty) {
      throw Exception('Veuillez saisir votre identifiant.');
    }

    if (motDePasse.isEmpty) {
      throw Exception('Veuillez saisir votre mot de passe.');
    }

    final uri = Uri.parse('${ApiConfig.baseUrl}/auth/login/');

    late http.Response reponse;

    try {
      reponse = await http
          .post(
            uri,
            headers: {
              'Content-Type': 'application/json',
              'Accept': 'application/json',
            },
            body: jsonEncode({'username': nomNettoye, 'password': motDePasse}),
          )
          .timeout(ApiConfig.timeout);
    } catch (e) {
      if (e.toString().contains('TimeoutException')) {
        throw Exception('Le serveur met trop de temps à répondre. Réessayez.');
      }

      throw Exception(
        'Impossible de contacter le serveur. Vérifiez votre connexion.',
      );
    }

    if (reponse.statusCode == 400 || reponse.statusCode == 401) {
      throw Exception('Identifiant ou mot de passe incorrect.');
    }

    if (reponse.statusCode == 403) {
      throw Exception(
        'Votre compte ne dispose pas de l’autorisation nécessaire.',
      );
    }

    if (reponse.statusCode != 200 && reponse.statusCode != 201) {
      throw Exception(
        'Erreur du serveur (${reponse.statusCode}). Réessayez plus tard.',
      );
    }

    dynamic decoded;

    try {
      decoded = jsonDecode(reponse.body);
    } catch (_) {
      throw Exception('Réponse invalide du serveur.');
    }

    if (decoded is! Map) {
      throw Exception('Les informations reçues du serveur sont invalides.');
    }

    final data = Map<String, dynamic>.from(decoded);

    final mapUtilisateur = data['user'] is Map
        ? Map<String, dynamic>.from(data['user'] as Map)
        : Map<String, dynamic>.from(data);

    final token = data['token'] ?? data['access'] ?? data['key'];

    if (token == null || token.toString().trim().isEmpty) {
      throw Exception('Le serveur n’a pas fourni de jeton de connexion.');
    }

    mapUtilisateur['token'] = token.toString();

    if ((mapUtilisateur['username'] ?? '').toString().isEmpty) {
      mapUtilisateur['username'] = nomNettoye;
    }

    late UtilisateurSession session;

    try {
      session = UtilisateurSession.fromJson(mapUtilisateur);
    } catch (_) {
      throw Exception(
        'Impossible de récupérer votre profil utilisateur. '
        'Vérifiez les informations renvoyées par Django.',
      );
    }

    await _sessionService.sauvegarderSession(session);

    return session;
  }

  Future<void> deconnecter() async {
    await _sessionService.effacerSession();
  }
}
