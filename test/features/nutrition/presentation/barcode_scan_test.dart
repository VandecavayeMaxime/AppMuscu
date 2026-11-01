@Skip('Nutrition retirée de l’app pour le moment (D62)')
library;

import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import '../../../helpers/pump_app.dart';
import '../../../helpers/test_database.dart';

void main() {
  Future<void> openNewFood(WidgetTester tester) async {
    await tester.tap(tab('Nutrition'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Plus'));
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.add));
    await tester.pumpAndSettle();
  }

  testApp(
    'scan réussi : pré-remplit le formulaire depuis OpenFoodFacts (NU-07)',
    (tester) async {
      await openNewFood(tester);

      barcodeScannerOf(tester).nextValue = '1234567890123';
      openFoodFactsOf(tester).nextProduct = (
        name: 'Barres choco',
        kcal: 450,
        proteinG: 8,
        carbsG: 55,
        fatG: 20,
      );

      await tester.tap(find.text('Scanner un code-barre'));
      await tester.pumpAndSettle();

      expect(find.widgetWithText(TextField, 'Nom'), findsOneWidget);
      expect(find.text('Barres choco'), findsOneWidget);
      expect(find.text('450'), findsOneWidget);
      expect(find.textContaining('1234567890123'), findsOneWidget);

      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();
      await tester.enterText(
        find.widgetWithText(TextField, 'Rechercher'),
        'Barres choco',
      );
      await tester.pumpAndSettle();
      expect(find.widgetWithText(ListTile, 'Barres choco'), findsOneWidget);
    },
  );

  testApp('scan sans résultat (pas de réseau ou produit inconnu) : message '
      "d'erreur (NU-07)", (tester) async {
    await openNewFood(tester);

    barcodeScannerOf(tester).nextValue = '0000000000000';
    openFoodFactsOf(tester).nextProduct = null;

    await tester.tap(find.text('Scanner un code-barre'));
    await tester.pumpAndSettle();

    expect(find.textContaining('introuvable'), findsOneWidget);
  });

  testApp(
    'scan d’un code déjà connu : retrouve l’aliment existant plutôt que '
    'd’en recréer un (NU-08)',
    setUp: (db) => addFood(db, name: 'Compote', barcode: '1111111111111'),
    (tester) async {
      await openNewFood(tester);

      barcodeScannerOf(tester).nextValue = '1111111111111';

      await tester.tap(find.text('Scanner un code-barre'));
      await tester.pumpAndSettle();

      expect(find.text('Modifier l’aliment'), findsOneWidget);
      expect(find.widgetWithText(TextField, 'Nom'), findsOneWidget);
      expect(find.text('Compote'), findsOneWidget);
      // Pas de requête OpenFoodFacts : l'aliment était déjà connu.
      expect(openFoodFactsOf(tester).lookups, isEmpty);
    },
  );
}
