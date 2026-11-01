@Skip('Nutrition retirée de l’app pour le moment (D62)')
library;

import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import '../../../helpers/pump_app.dart';
import '../../../helpers/test_database.dart';

void main() {
  Future<void> openLibrary(WidgetTester tester) async {
    await tester.tap(tab('Nutrition'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Plus'));
    await tester.pumpAndSettle();
  }

  /// Avec les aliments Ciqual mélangés aux siens (D54), un nom donné n'est
  /// plus forcément visible sans filtrer : on cherche, comme le ferait
  /// l'utilisateur.
  Future<void> searchFor(WidgetTester tester, String query) async {
    await tester.enterText(find.widgetWithText(TextField, 'Rechercher'), query);
    await tester.pumpAndSettle();
  }

  testApp('crée un aliment, le modifie, puis le supprime (NU-02)', (
    tester,
  ) async {
    await openLibrary(tester);
    await tester.tap(find.byIcon(Icons.add));
    await tester.pumpAndSettle();

    await tester.enterText(
      find.widgetWithText(TextField, 'Nom'),
      'Yaourt nature',
    );
    await tester.enterText(
      find.widgetWithText(TextField, 'Portion de référence'),
      '1 pot',
    );
    await tester.enterText(
      find.widgetWithText(TextField, 'Calories (kcal)'),
      '60',
    );
    await tester.tap(find.text('Enregistrer'));
    await tester.pumpAndSettle();
    await searchFor(tester, 'Yaourt nature');

    expect(find.widgetWithText(ListTile, 'Yaourt nature'), findsOneWidget);
    expect(find.text('60 kcal'), findsOneWidget);

    // Modification.
    await tester.tap(find.widgetWithText(ListTile, 'Yaourt nature'));
    await tester.pumpAndSettle();
    expect(find.text('Modifier l’aliment'), findsOneWidget);
    await tester.enterText(
      find.widgetWithText(TextField, 'Calories (kcal)'),
      '65',
    );
    await tester.tap(find.text('Enregistrer'));
    await tester.pumpAndSettle();
    expect(find.text('65 kcal'), findsOneWidget);

    // Suppression (archivage).
    await tester.tap(find.widgetWithText(ListTile, 'Yaourt nature'));
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.delete_outline));
    await tester.pumpAndSettle();
    expect(find.widgetWithText(ListTile, 'Yaourt nature'), findsNothing);
  });

  testApp(
    'appui long sur un aliment : le supprimer, avec un moyen d’annuler '
    '(NU-02, comme une séance, SA-03)',
    setUp: (db) => addFood(db, name: 'Banane'),
    (tester) async {
      await openLibrary(tester);
      await searchFor(tester, 'Banane');
      expect(find.widgetWithText(ListTile, 'Banane'), findsOneWidget);

      await tester.longPress(find.widgetWithText(ListTile, 'Banane'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Supprimer'));
      await tester.pumpAndSettle();

      expect(find.widgetWithText(ListTile, 'Banane'), findsNothing);
      expect(find.text('Aliment supprimé'), findsOneWidget);

      await tester.tap(find.text('Annuler'));
      await tester.pumpAndSettle();
      expect(find.widgetWithText(ListTile, 'Banane'), findsOneWidget);
    },
  );

  testApp(
    'recherche un aliment par nom (NU-02)',
    setUp: (db) async {
      await addFood(db, name: 'Banane');
      await addFood(db, name: 'Carotte');
    },
    (tester) async {
      await openLibrary(tester);
      await searchFor(tester, 'ban');

      expect(find.widgetWithText(ListTile, 'Banane'), findsOneWidget);
      expect(find.widgetWithText(ListTile, 'Carotte'), findsNothing);
    },
  );
}
