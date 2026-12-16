class ApiConfig {
  // 10.0.2.2 pointe vers localhost (127.0.0.1) du PC depuis l'émulateur Android.
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000/api',
  );

  static const Duration timeout = Duration(seconds: 12);
}