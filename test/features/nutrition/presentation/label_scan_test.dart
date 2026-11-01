@Skip('Nutrition retirée de l’app pour le moment (D62)')
library;

import 'package:app_muscu/core/platform/gemini_client.dart';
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

  testApp('sans clé API Gemini réglée : message, pas de photo prise (NU-10)', (
    tester,
  ) async {
    await openNewFood(tester);

    await tester.tap(find.text('Scanner une étiquette'));
    await tester.pumpAndSettle();

    expect(find.textContaining('clé API Gemini'), findsOneWidget);
  });

  testApp(
    'scan réussi : pré-remplit le formulaire depuis Gemini (NU-10)',
    setUp: (db) => setGeminiApiKey(db, 'ma-cle'),
    (tester) async {
      await openNewFood(tester);

      geminiClientOf(tester).nextResult = (
        name: 'Yaourt nature',
        kcal: 60,
        proteinG: 4,
        carbsG: 5,
        fatG: 3,
      );

      await tester.tap(find.text('Scanner une étiquette'));
      await tester.pumpAndSettle();

      expect(find.widgetWithText(TextField, 'Nom'), findsOneWidget);
      expect(find.text('Yaourt nature'), findsOneWidget);
      expect(find.text('60'), findsOneWidget);
      expect(geminiClientOf(tester).analyzedWithKeys, ['ma-cle']);

      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();
      await tester.enterText(
        find.widgetWithText(TextField, 'Rechercher'),
        'Yaourt nature',
      );
      await tester.pumpAndSettle();
      expect(find.widgetWithText(ListTile, 'Yaourt nature'), findsOneWidget);
    },
  );

  testApp(
    'scan sans résultat : message d’erreur (NU-10)',
    setUp: (db) => setGeminiApiKey(db, 'ma-cle'),
    (tester) async {
      await openNewFood(tester);

      geminiClientOf(tester).nextResult = null;

      await tester.tap(find.text('Scanner une étiquette'));
      await tester.pumpAndSettle();

      expect(find.textContaining('Analyse impossible'), findsOneWidget);
    },
  );

  testApp(
    'scan en échec avec une raison précise : affichée telle quelle (NU-10)',
    setUp: (db) => setGeminiApiKey(db, 'ma-cle'),
    (tester) async {
      await openNewFood(tester);

      geminiClientOf(tester).nextError = GeminiException(
        'Gemini a renvoyé une erreur (401) : clé API invalide',
      );

      await tester.tap(find.text('Scanner une étiquette'));
      await tester.pumpAndSettle();

      expect(find.textContaining('(401)'), findsOneWidget);
      expect(find.textContaining('clé API invalide'), findsOneWidget);
    },
  );

  testApp(
    'photo annulée : rien ne change, pas d’appel à Gemini (NU-10)',
    setUp: (db) => setGeminiApiKey(db, 'ma-cle'),
    (tester) async {
      await openNewFood(tester);
      labelPhotoCaptureOf(tester).nextPhoto = null;

      await tester.tap(find.text('Scanner une étiquette'));
      await tester.pumpAndSettle();

      expect(geminiClientOf(tester).analyzedWithKeys, isEmpty);
    },
  );
}
