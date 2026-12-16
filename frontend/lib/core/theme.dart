import 'package:flutter/material.dart';

class SiraSanteTheme {
  static const Color primaire = Color(0xFF0F766E);
  static const Color secondaire = Color(0xFF1E3A8A);
  static const Color fond = Color(0xFFF4F7F9);
  static const Color alerte = Color(0xFFB91C1C);
  static const Color succes = Color(0xFF15803D);

  static ThemeData get lightTheme {
    return ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(
        seedColor: primaire,
        primary: primaire,
        secondary: secondaire,
        surface: Colors.white,
      ),
      scaffoldBackgroundColor: fond,
      appBarTheme: const AppBarTheme(
        backgroundColor: primaire,
        foregroundColor: Colors.white,
        elevation: 0,
      ),
      cardTheme: CardThemeData(
        color: Colors.white,
        elevation: 1,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(12),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
        ),
      ),
    );
  }
}