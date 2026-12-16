import 'dart:convert';
import 'package:http/http.dart' as http;
import '../core/api_config.dart';
import '../models/dashboard_stats.dart';
import '../models/utilisateur.dart';

class DashboardService {
  Future<DashboardStats> chargerStatistiques(UtilisateurSession session) async {
    try {
      final uri = Uri.parse('${ApiConfig.baseUrl}/dashboard/');
      final headers = <String, String>{
        'Content-Type': 'application/json',
        if (session.token != null && !session.token!.startsWith('local-session-'))
          'Authorization': 'Bearer ${session.token}',
      };

      final reponse = await http.get(uri, headers: headers).timeout(ApiConfig.timeout);
      if (reponse.statusCode == 200) {
        final data = jsonDecode(reponse.body);
        if (data is Map<String, dynamic>) {
          return DashboardStats.fromJson(data);
        }
      }
    } catch (_) {
      // Fallback hors-ligne / mode démo si l'endpoint n'est pas encore démarré
    }

    return DashboardStats.demo();
  }
}