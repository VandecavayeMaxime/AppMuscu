@Skip('Nutrition retirée de l’app pour le moment (D62)')
library;

import 'package:app_muscu/core/utils/date_format.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import '../../../helpers/pump_app.dart';
import '../../../helpers/test_database.dart';

void main() {
  final today = DateTime.now();
  DateTime day(int d) =>
      DateTime(today.year, today.month, today.day, 0).add(Duration(days: d));

  Future<void> openNutrition(WidgetTester tester) async {
    await tester.tap(tab('Nutrition'));
    await tester.pumpAndSettle();
  }

  /// Touche le « + » du repas [mealTitle] (« Petit-déjeuner », « Déjeuner »…,
  /// D48).
  Future<void> tapAdd(WidgetTester tester, String mealTitle) async {
    final section = find.widgetWithText(ListTile, mealTitle);
    await tester.tap(
      find.descendant(of: section, matching: find.byIcon(Icons.add)),
    );
    await tester.pumpAndSettle();
  }

  /// Avec les aliments Ciqual mélangés aux siens (D54), un nom donné n'est
  /// plus forcément visible sans filtrer : on cherche, comme le ferait
  /// l'utilisateur, dans l'écran d'ajout ouvert par [tapAdd].
  Future<void> searchFor(WidgetTester tester, String query) async {
    await tester.enterText(
      find.widgetWithText(TextField, 'Rechercher un aliment'),
      query,
    );
    await tester.pumpAndSettle();
  }

  /// Le résumé du jour affiché : les jours voisins ont leur propre résumé,
  /// hors-écran mais toujours dans l'arbre pendant un glissement (comme les
  /// silhouettes de l'onglet Muscles, SA-04) — il faut viser celui-ci pour
  /// ne pas tomber sur un doublon.
  Finder currentSummary(String text) => find.descendant(
    of: find.byKey(const ValueKey('current-day-summary')),
    matching: find.text(text),
  );

  testApp(
    'journal vide : les 4 repas sont là, sans aliment (NU-01, NU-03, D48)',
    (tester) async {
      await openNutrition(tester);
      expect(find.text('Petit-déjeuner'), findsOneWidget);
      expect(find.text('Déjeuner'), findsOneWidget);
      expect(find.text('En-cas'), findsOneWidget);
      expect(find.text('Dîner'), findsOneWidget);
      expect(currentSummary('Mangées'), findsOneWidget);
      expect(currentSummary('Restantes'), findsOneWidget);
    },
  );

  testApp(
    'un repas du jour : totaux et bilan (NU-03, NU-04, NU-06, D48)',
    setUp: (db) async {
      final foodId = await addFood(
        db,
        name: 'Banane',
        portionLabel: '1 banane',
        kcal: 90,
        proteinG: 1,
        carbsG: 23,
        fatG: 0.3,
      );
      await addFoodEntry(
        db,
        foodId: foodId,
        day: day(0),
        quantity: 2,
        mealLabel: 'snack',
      );
    },
    (tester) async {
      await openNutrition(tester);

      expect(find.text('Banane'), findsOneWidget);
      // Portion « 1 banane » : la quantité (2) s'affiche directement dans
      // cette unité plutôt qu'avec le libellé complet de la portion.
      expect(find.text('2 banane'), findsOneWidget);
      // Mangé, total du repas et ligne de l'aliment affichent tous 180.
      expect(find.text('180 kcal'), findsWidgets);
    },
  );

  testApp('glisser vers la gauche avance, y compris dans le futur (D51)', (
    tester,
  ) async {
    await openNutrition(tester);
    expect(find.text("Aujourd'hui"), findsOneWidget);

    await tester.fling(
      find.byKey(const ValueKey('current-day-summary')),
      const Offset(-300, 0),
      1000,
    );
    await tester.pumpAndSettle();

    expect(find.text("Aujourd'hui"), findsNothing);
    expect(find.text(formatFullDate(day(1))), findsOneWidget);
  });

  testApp(
    'quantité saisie directement dans l’unité de la portion, pas un '
    'multiple de 100 g (NU-03)',
    setUp: (db) =>
        addFood(db, name: 'Riz maison', portionLabel: '100 g', kcal: 130),
    (tester) async {
      await openNutrition(tester);
      await tapAdd(tester, 'Déjeuner');
      await searchFor(tester, 'Riz maison');
      await tester.tap(find.widgetWithText(ListTile, 'Riz maison'));
      await tester.pumpAndSettle();

      final quantityField = find.widgetWithText(TextField, 'Quantité (g)');
      expect(quantityField, findsOneWidget);
      await tester.enterText(quantityField, '80');
      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      expect(find.text('80 g'), findsOneWidget);
      // 130 kcal pour 100 g → 104 kcal pour 80 g.
      expect(find.text('104 kcal'), findsWidgets); // Mangé + ligne du repas
    },
  );

  testApp(
    'navigation entre jours, en glissant la date (NU-03, SA-04)',
    setUp: (db) async {
      final foodId = await addFood(db, name: 'Banane');
      await addFoodEntry(db, foodId: foodId, day: day(-1), quantity: 1);
    },
    (tester) async {
      await openNutrition(tester);
      expect(find.text('Banane'), findsNothing);

      // Glisser vers la droite recule d'un jour.
      await tester.fling(
        find.byKey(const ValueKey('current-day-summary')),
        const Offset(300, 0),
        1000,
      );
      await tester.pumpAndSettle();
      expect(find.text('Banane'), findsOneWidget);
    },
  );

  testApp(
    'appui long sur un aliment : le supprimer, avec un moyen d’annuler '
    '(NU-03, D49)',
    setUp: (db) async {
      final foodId = await addFood(db, name: 'Banane');
      await addFoodEntry(
        db,
        foodId: foodId,
        day: day(0),
        mealLabel: 'breakfast',
      );
    },
    (tester) async {
      await openNutrition(tester);
      expect(find.text('Banane'), findsOneWidget);

      await tester.longPress(find.widgetWithText(ListTile, 'Banane'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Supprimer'));
      await tester.pumpAndSettle();

      expect(find.text('Banane'), findsNothing);
      expect(find.text('Aliment supprimé'), findsOneWidget);

      await tester.tap(find.text('Annuler'));
      await tester.pumpAndSettle();
      expect(find.text('Banane'), findsOneWidget);
    },
  );

  testApp(
    'la flèche d’un repas le replie puis le déplie (D48, D55)',
    setUp: (db) async {
      final foodId = await addFood(db, name: 'Banane');
      await addFoodEntry(
        db,
        foodId: foodId,
        day: day(0),
        mealLabel: 'breakfast',
      );
    },
    (tester) async {
      await openNutrition(tester);
      expect(find.text('Banane'), findsOneWidget);

      final section = find.widgetWithText(ListTile, 'Petit-déjeuner');
      await tester.tap(
        find.descendant(of: section, matching: find.byIcon(Icons.expand_less)),
      );
      await tester.pumpAndSettle();
      expect(find.text('Banane'), findsNothing);

      await tester.tap(
        find.descendant(of: section, matching: find.byIcon(Icons.expand_more)),
      );
      await tester.pumpAndSettle();
      expect(find.text('Banane'), findsOneWidget);
    },
  );

  testApp(
    'toucher un repas ouvre sa page : total et macros de ce repas seulement '
    '(D55)',
    setUp: (db) async {
      final banane = await addFood(
        db,
        name: 'Banane',
        kcal: 90,
        proteinG: 1,
        carbsG: 23,
        fatG: 0,
      );
      final riz = await addFood(
        db,
        name: 'Riz maison',
        kcal: 130,
        proteinG: 3,
        carbsG: 28,
        fatG: 0,
      );
      await addFoodEntry(
        db,
        foodId: banane,
        day: day(0),
        mealLabel: 'breakfast',
      );
      await addFoodEntry(db, foodId: riz, day: day(0), mealLabel: 'lunch');
    },
    (tester) async {
      await openNutrition(tester);

      await tester.tap(find.text('Petit-déjeuner'));
      await tester.pumpAndSettle();

      expect(find.text('Petit-déjeuner'), findsOneWidget); // titre de la page
      expect(find.text('90 kcal'), findsWidgets); // total du repas
      expect(find.text('Riz maison'), findsNothing); // pas celui du déjeuner
      expect(find.text('Banane'), findsOneWidget);
    },
  );

  testApp(
    'ajoute un repas depuis la bibliothèque existante (NU-03, D48)',
    setUp: (db) =>
        addFood(db, name: 'Banane', portionLabel: '1 banane', kcal: 90),
    (tester) async {
      await openNutrition(tester);
      await tapAdd(tester, 'Déjeuner');
      await searchFor(tester, 'Banane');

      await tester.tap(find.widgetWithText(ListTile, 'Banane'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      // Ajouté depuis le « + » de Déjeuner : classé là, pas ailleurs.
      final section = find.widgetWithText(ListTile, 'Déjeuner');
      expect(
        find.descendant(of: section, matching: find.text('90 kcal')),
        findsOneWidget,
      );
      expect(find.text('Banane'), findsOneWidget);
    },
  );

  testApp(
    "crée un aliment depuis l'ajout de repas, puis l'ajoute direct (NU-02, "
    'NU-03)',
    (tester) async {
      await openNutrition(tester);
      await tapAdd(tester, 'Petit-déjeuner');
      await searchFor(tester, 'Pomme maison');

      await tester.tap(find.text('Nouvel aliment'));
      await tester.pumpAndSettle();
      await tester.enterText(
        find.widgetWithText(TextField, 'Nom'),
        'Pomme maison',
      );
      await tester.enterText(
        find.widgetWithText(TextField, 'Calories (kcal)'),
        '52',
      );
      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      // Revenu sur l'ajout de repas : le dialogue de quantité s'ouvre déjà
      // (D46), pas besoin de retoucher l'aliment dans la liste.
      expect(find.text('Pomme maison'), findsWidgets);
      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      expect(find.text('Pomme maison'), findsOneWidget);
      expect(find.text('52 kcal'), findsWidgets);
    },
  );

  testApp('objectif calorique quotidien, pris depuis Réglages (NU-05, D48)', (
    tester,
  ) async {
    await tester.tap(find.byIcon(Icons.settings_outlined));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Objectif calorique quotidien'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), '2500');
    await tester.tap(find.text('Enregistrer'));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(BackButton));
    await tester.pumpAndSettle();

    await openNutrition(tester);
    expect(currentSummary('2500'), findsOneWidget); // Restantes
  });

  testApp(
    'revenir à aujourd’hui : réapparaît après avoir changé de jour (D50)',
    (tester) async {
      await openNutrition(tester);
      expect(find.text("Revenir à aujourd'hui"), findsNothing);

      await tester.fling(
        find.byKey(const ValueKey('current-day-summary')),
        const Offset(300, 0),
        1000,
      );
      await tester.pumpAndSettle();
      expect(find.text("Revenir à aujourd'hui"), findsOneWidget);

      await tester.tap(find.text("Revenir à aujourd'hui"));
      await tester.pumpAndSettle();
      expect(find.text("Aujourd'hui"), findsOneWidget);
      expect(find.text("Revenir à aujourd'hui"), findsNothing);
    },
  );
}
