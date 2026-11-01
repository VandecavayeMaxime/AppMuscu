import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import '../../helpers/pump_app.dart';
import '../../helpers/test_database.dart';

void main() {
  Future<void> openSettings(WidgetTester tester) async {
    // Pas un onglet du bas (D32) : une icône en haut de chacun des 3 autres.
    await tester.tap(find.byIcon(Icons.settings_outlined));
    await tester.pumpAndSettle();
  }

  Future<void> backToWorkoutTab(WidgetTester tester) async {
    await tester.tap(find.byType(BackButton));
    await tester.pumpAndSettle();
  }

  /// Démarre le modèle vide « Séance libre » et y ajoute un squat.
  Future<void> startSquatWorkout(WidgetTester tester) async {
    await tester.tap(find.text('Séance libre'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Démarrer la séance'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Ajouter des exercices'));
    await tester.pumpAndSettle();
    await checkExercise(tester, 'Squat (Barbell)');
    await tester.tap(find.textContaining('Ajouter ('));
    await tester.pumpAndSettle();
  }

  testApp(
    'temps de repos par défaut, appliqué aux séries (ST-01)',
    setUp: (db) => addEmptyTemplate(db),
    (tester) async {
      await openSettings(tester);
      expect(find.text('2:00'), findsOneWidget);

      await tester.tap(find.text('Temps de repos par défaut'));
      await tester.pumpAndSettle();
      expect(
        find.text('Par défaut (2:00)'),
        findsNothing,
      ); // pas pour le global
      await tester.tap(find.text('1:30'));
      await tester.pumpAndSettle();
      expect(find.text('1:30'), findsOneWidget);

      await backToWorkoutTab(tester);
      await startSquatWorkout(tester);
      expect(find.text('1:30'), findsOneWidget); // ligne de repos
    },
  );

  testApp(
    'son coupé : la notification de fin de repos est sans son (ST-02)',
    setUp: (db) => addEmptyTemplate(db),
    (tester) async {
      await openSettings(tester);
      await tester.tap(find.text('Son'));
      await tester.pumpAndSettle();

      await backToWorkoutTab(tester);
      await startSquatWorkout(tester);
      await tester.enterText(find.byType(TextField).at(0), '100');
      await tester.enterText(find.byType(TextField).at(1), '5');
      await tester.tap(find.byTooltip('Valider la série'));
      await tester.pumpAndSettle();

      final notification = notificationsOf(tester).scheduled.single;
      expect(notification.sound, isFalse);
      expect(notification.vibration, isTrue);
    },
  );

  testApp('thème sombre (ST-03)', (tester) async {
    ThemeMode? themeMode() =>
        tester.widget<MaterialApp>(find.byType(MaterialApp)).themeMode;
    expect(themeMode(), ThemeMode.system);

    await openSettings(tester);
    await tester.ensureVisible(find.text('Sombre'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Sombre'));
    await tester.pumpAndSettle();

    expect(themeMode(), ThemeMode.dark);
  });

  testApp('langue : traduit déjà l’onglet Séance (EN, ES, D64)', (
    tester,
  ) async {
    expect(find.text('Séance'), findsWidgets);
    expect(find.text('Nouveau'), findsOneWidget);

    await openSettings(tester);
    await tester.ensureVisible(find.text('English'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('English'));
    await tester.pumpAndSettle();
    await backToWorkoutTab(tester);

    expect(find.text('Workout'), findsWidgets);
    expect(find.text('New'), findsOneWidget);
    expect(find.text('No templates yet'), findsOneWidget);

    await openSettings(tester);
    await tester.ensureVisible(find.text('Español'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Español'));
    await tester.pumpAndSettle();
    await backToWorkoutTab(tester);

    expect(find.text('Entreno'), findsWidgets);
    expect(find.text('Nueva'), findsOneWidget);
    expect(find.text('Ninguna plantilla'), findsOneWidget);

    // Retour au français : le reste de l'app (pas encore traduit) s'y
    // retrouve toujours, preuve que ce n'est pas un hasard.
    await openSettings(tester);
    await tester.ensureVisible(find.text('Français'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Français'));
    await tester.pumpAndSettle();
    await backToWorkoutTab(tester);

    expect(find.text('Séance'), findsWidgets);
    expect(find.text('Nouveau'), findsOneWidget);
    expect(find.text('Aucun modèle'), findsOneWidget);
  });

  testApp(
    'écran allumé tant qu’une séance est en cours (ST-04)',
    setUp: (db) => addEmptyTemplate(db),
    (tester) async {
      await openSettings(tester);
      await tester.tap(find.text("Garder l'écran allumé"));
      await tester.pumpAndSettle();
      expect(screenAwakeOf(tester).keptOn, isFalse); // pas de séance

      await backToWorkoutTab(tester);
      await startSquatWorkout(tester);
      expect(screenAwakeOf(tester).keptOn, isTrue);

      await tester.tap(find.text('Annuler la séance'));
      await tester.pumpAndSettle();
      await tester.tap(
        find.descendant(
          of: find.byType(AlertDialog),
          matching: find.text('Supprimer'),
        ),
      );
      await tester.pumpAndSettle();
      expect(screenAwakeOf(tester).keptOn, isFalse);
    },
  );

  group('réglages de Nutrition (retirés de l’écran pour le moment, D62)', () {
    testApp('objectif calorique quotidien, réglé à la main (ST-05)', (
      tester,
    ) async {
      await openSettings(tester);
      expect(find.text('2000 kcal'), findsOneWidget);

      await tester.tap(find.text('Objectif calorique quotidien'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField), '2200');
      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      expect(find.text('2200 kcal'), findsOneWidget);
    });

    testApp('objectifs de macros quotidiens, réglés à la main (ST-06)', (
      tester,
    ) async {
      await openSettings(tester);
      expect(find.text('250 g'), findsOneWidget); // glucides
      expect(find.text('100 g'), findsOneWidget); // protéines
      expect(find.text('65 g'), findsOneWidget); // lipides

      await tester.tap(find.text('Objectif de protéines'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField), '120');
      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      expect(find.text('120 g'), findsOneWidget);
    });

    testApp('clé API Gemini, réglée à la main (D52)', (tester) async {
      await openSettings(tester);
      expect(find.text('Non réglée'), findsOneWidget);

      await tester.tap(find.text('Clé API Gemini'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField), 'ma-cle-secrete-1234');
      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      expect(find.text('••••1234'), findsOneWidget);
    });

    testApp('tutoriel pour obtenir une clé API Gemini, avec un lien (D52)', (
      tester,
    ) async {
      await openSettings(tester);

      await tester.tap(find.text('Comment obtenir une clé API ?'));
      await tester.pumpAndSettle();
      expect(find.textContaining('aistudio.google.com'), findsWidgets);

      await tester.tap(find.text('Ouvrir aistudio.google.com'));
      await tester.pumpAndSettle();

      expect(urlOpenerOf(tester).opened, [
        Uri.parse('https://aistudio.google.com/app/apikey'),
      ]);
    });
  }, skip: 'Nutrition retirée de l’app pour le moment (D62)');
}
