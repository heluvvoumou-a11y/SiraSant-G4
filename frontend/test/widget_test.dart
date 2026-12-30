import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/main.dart';

void main() {
  testWidgets('La page de connexion s’affiche', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: PageConnexion()));
    expect(find.text('Se connecter'), findsOneWidget);
  });
}
