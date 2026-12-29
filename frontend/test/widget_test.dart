import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/core/role_permissions.dart';
import 'package:frontend/main.dart';
import 'package:frontend/models/utilisateur.dart';

void main() {
  test('le gérant de pharmacie est reconnu et peut modifier le stock', () {
    final role = RoleUtilisateur.fromCode('GERANT_PHARMACIE');

    expect(role, RoleUtilisateur.gerantPharmacie);
    expect(
      RolePermissions(UserRole.fromApi(role.code)).canEditStock,
      isTrue,
    );
  });

  testWidgets('SiraSanté démarre sans erreur', (WidgetTester tester) async {
    await tester.pumpWidget(const SiraSanteApp());
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));

    expect(find.byType(MaterialApp), findsOneWidget);
  });
}
