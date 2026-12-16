import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';
import '../models/utilisateur.dart';

class SessionService {
  static const String _cleSession = 'sirasante_session_utilisateur';

  Future<void> sauvegarderSession(UtilisateurSession session) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_cleSession, jsonEncode(session.toJson()));
  }

  Future<UtilisateurSession?> chargerSession() async {
    final prefs = await SharedPreferences.getInstance();
    final brut = prefs.getString(_cleSession);
    if (brut == null || brut.isEmpty) {
      return null;
    }
    try {
      final map = jsonDecode(brut) as Map<String, dynamic>;
      return UtilisateurSession.fromJson(map);
    } catch (_) {
      return null;
    }
  }

  Future<void> effacerSession() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_cleSession);
  }
}