import 'dart:io';

import 'package:app_muscu/app/app.dart';
import 'package:app_muscu/core/database/app_database.dart';
import 'package:app_muscu/core/database/database_provider.dart';
import 'package:app_muscu/core/platform/barcode_scanner.dart';
import 'package:app_muscu/core/platform/gemini_client.dart';
import 'package:app_muscu/core/platform/health_data.dart';
import 'package:app_muscu/core/platform/label_photo_capture.dart';
import 'package:app_muscu/core/platform/open_food_facts_client.dart';
import 'package:app_muscu/core/platform/screen_awake.dart';
import 'package:app_muscu/core/platform/url_opener.dart';
import 'package:app_muscu/core/utils/clock_tick.dart';
import 'package:app_muscu/features/exercises/data/exercise_photo_storage.dart';
import 'package:app_muscu/features/rest_timer/data/rest_notifications.dart';
import 'package:app_muscu/features/settings/data/settings_repository.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'fake_barcode_scanner.dart';
import 'fake_gemini_client.dart';
import 'fake_health_data.dart';
import 'fake_label_photo_capture.dart';
import 'fake_open_food_facts_client.dart';
import 'fake_rest_notifications.dart';
import 'fake_screen_awake.dart';
import 'fake_url_opener.dart';
import 'test_database.dart';

/// Comme `testWidgets`, mais avec l'app complète sur un écran de téléphone
/// (360 × 1200 dp), une base de test en mémoire préparée par [setUp], de
/// fausses notifications (voir [notificationsOf]) et une fausse mise en
/// veille (voir [screenAwakeOf]).
void testApp(
  String description,
  Future<void> Function(WidgetTester tester) body, {
  Future<void> Function(AppDatabase db)? setUp,
}) {
  testWidgets(description, (tester) async {
    tester.view.physicalSize = const Size(1080, 3600);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);

    final db = createTestDatabase();
    // Pro débloquée par défaut : la plupart des tests exercent des
    // fonctionnalités, pas les verrous (D63). Ceux qui testent les verrous
    // remettent `is_pro` à faux dans leur propre `setUp`.
    await SettingsRepository(db).unlockPro();
    await setUp?.call(db);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          appDatabaseProvider.overrideWithValue(db),
          // Chronomètres figés : un flux qui avance chaque seconde empêcherait
          // `pumpAndSettle` de se terminer.
          clockTickProvider.overrideWith((ref) => const Stream.empty()),
          restNotificationsProvider.overrideWithValue(FakeRestNotifications()),
          screenAwakeProvider.overrideWithValue(FakeScreenAwake()),
          healthDataProvider.overrideWithValue(FakeHealthData()),
          barcodeScannerProvider.overrideWithValue(FakeBarcodeScanner()),
          openFoodFactsClientProvider.overrideWithValue(
            FakeOpenFoodFactsClient(),
          ),
          geminiClientProvider.overrideWithValue(FakeGeminiClient()),
          labelPhotoCaptureProvider.overrideWithValue(FakeLabelPhotoCapture()),
          urlOpenerProvider.overrideWithValue(FakeUrlOpener()),
          // Vrai système de fichiers, dans un dossier temporaire : pas besoin
          // de fausse implémentation, `dart:io` marche déjà sous `flutter
          // test` (seul `getApplicationDocumentsDirectory` ne marche pas).
          exercisePhotoStorageProvider.overrideWithValue(
            FilesystemExercisePhotoStorage(() async => Directory.systemTemp),
          ),
        ],
        child: const AppMuscu(),
      ),
    );
    await tester.pumpAndSettle();

    await body(tester);

    // On démonte l'app avant la fin du test : Drift ferme ses flux avec un
    // minuteur de durée nulle, qu'il faut laisser s'écouler.
    await tester.pumpWidget(const SizedBox());
    await tester.pump(Duration.zero);
    await db.close();
  });
}

/// Les fausses notifications de l'app en cours de test.
FakeRestNotifications notificationsOf(WidgetTester tester) =>
    ProviderScope.containerOf(tester.element(find.byType(AppMuscu)))
            .read(restNotificationsProvider)
        as FakeRestNotifications;

/// La fausse mise en veille de l'app en cours de test (ST-04).
FakeScreenAwake screenAwakeOf(WidgetTester tester) =>
    ProviderScope.containerOf(tester.element(find.byType(AppMuscu)))
            .read(screenAwakeProvider)
        as FakeScreenAwake;

/// Les fausses données de santé de l'app en cours de test (D36).
FakeHealthData healthDataOf(WidgetTester tester) =>
    ProviderScope.containerOf(tester.element(find.byType(AppMuscu)))
            .read(healthDataProvider)
        as FakeHealthData;

/// Le faux scanner de code-barre de l'app en cours de test (NU-07).
FakeBarcodeScanner barcodeScannerOf(WidgetTester tester) =>
    ProviderScope.containerOf(tester.element(find.byType(AppMuscu)))
            .read(barcodeScannerProvider)
        as FakeBarcodeScanner;

/// Le faux client OpenFoodFacts de l'app en cours de test (NU-07).
FakeOpenFoodFactsClient openFoodFactsOf(WidgetTester tester) =>
    ProviderScope.containerOf(tester.element(find.byType(AppMuscu)))
            .read(openFoodFactsClientProvider)
        as FakeOpenFoodFactsClient;

/// Le faux client Gemini de l'app en cours de test (NU-10).
FakeGeminiClient geminiClientOf(WidgetTester tester) =>
    ProviderScope.containerOf(tester.element(find.byType(AppMuscu)))
            .read(geminiClientProvider)
        as FakeGeminiClient;

/// La fausse capture photo de l'app en cours de test (NU-10).
FakeLabelPhotoCapture labelPhotoCaptureOf(WidgetTester tester) =>
    ProviderScope.containerOf(tester.element(find.byType(AppMuscu)))
            .read(labelPhotoCaptureProvider)
        as FakeLabelPhotoCapture;

/// Le faux ouvreur de lien de l'app en cours de test (D52).
FakeUrlOpener urlOpenerOf(WidgetTester tester) =>
    ProviderScope.containerOf(tester.element(find.byType(AppMuscu)))
            .read(urlOpenerProvider)
        as FakeUrlOpener;

/// Le défileur de la liste d'exercices (bibliothèque ou sélecteur). Pas
/// `Scrollable` seul : la barre de filtres défile aussi horizontalement, et
/// passerait avant la liste (`.first`).
Finder _exerciseListScrollable() => find.descendant(
  of: find.byType(ListView),
  matching: find.byType(Scrollable),
);

/// Remonte la liste tout en haut : `scrollUntilVisible` ne défile que vers
/// le bas, donc chercher un exercice plus haut dans l'ordre alphabétique que
/// le dernier trouvé échouerait sans ça (liste de 83 exercices).
Future<void> _scrollExerciseListToTop(WidgetTester tester) async {
  await tester.drag(_exerciseListScrollable(), const Offset(0, 100000));
  await tester.pumpAndSettle();
}

/// Trouve l'exercice [name] dans une liste paresseuse (bibliothèque ou
/// sélecteur), en faisant défiler jusqu'à lui si besoin. Sert aussi bien à
/// vérifier sa présence (`expect(await findExerciseTile(...), findsOneWidget)`)
/// qu'à le toucher.
Future<Finder> findExerciseTile(WidgetTester tester, String name) async {
  await _scrollExerciseListToTop(tester);
  final tile = find.widgetWithText(ListTile, name);
  // `ensureVisible` ne suffit pas : dans une liste paresseuse, un exercice
  // trop loin n'a pas encore de widget tant qu'on n'a pas défilé jusqu'à
  // lui. `scrollUntilVisible` fait défiler par petits pas et reconstruit la
  // liste à chaque fois, jusqu'à le trouver.
  await tester.scrollUntilVisible(
    tile,
    1000,
    scrollable: _exerciseListScrollable(),
    // Pas par défaut (50 × 200 px) trop court pour une bibliothèque de plus
    // de 500 exercices (D30) : grand pas plutôt que buter sur le nombre
    // maximal d'essais, sinon chaque recherche devient très lente.
    maxScrolls: 100,
  );
  return tile;
}

/// Dans le sélecteur d'exercices, sélectionne l'exercice [name] (toucher la
/// ligne), en faisant d'abord défiler la liste jusqu'à lui.
Future<void> checkExercise(WidgetTester tester, String name) async {
  final tile = await findExerciseTile(tester, name);
  await tester.ensureVisible(tile);
  await tester.pumpAndSettle();
  await tester.tap(tile);
  await tester.pump();
}

/// Touche l'exercice [name] dans une liste (bibliothèque, sélecteur…), en
/// faisant d'abord défiler jusqu'à lui (voir [checkExercise]). Dans la
/// bibliothèque, ouvre sa fiche ; dans le sélecteur, le sélectionne (voir
/// [openExerciseFiche] pour ouvrir sa fiche depuis le sélecteur).
Future<void> tapExercise(WidgetTester tester, String name) async {
  final tile = await findExerciseTile(tester, name);
  await tester.ensureVisible(tile);
  await tester.pumpAndSettle();
  await tester.tap(tile);
  await tester.pumpAndSettle();
}

/// Dans le sélecteur d'exercices, ouvre la fiche de [name] par un appui long
/// (un simple appui le sélectionne, voir [checkExercise]).
Future<void> openExerciseFiche(WidgetTester tester, String name) async {
  final tile = await findExerciseTile(tester, name);
  await tester.ensureVisible(tile);
  await tester.pumpAndSettle();
  await tester.longPress(tile);
  await tester.pumpAndSettle();
}

/// En mode « réorganiser », fait glisser l'exercice [name] par sa poignée
/// jusqu'en haut de la liste.
Future<void> dragUp(WidgetTester tester, String name) async {
  final handle = find.descendant(
    of: find.widgetWithText(ListTile, name),
    matching: find.byIcon(Icons.drag_handle),
  );
  final gesture = await tester.startGesture(tester.getCenter(handle));
  await tester.pump();
  // Par petits pas, comme un vrai doigt : la liste suit le mouvement.
  for (var i = 0; i < 10; i++) {
    await gesture.moveBy(const Offset(0, -20));
    await tester.pump();
  }
  await gesture.up();
  await tester.pumpAndSettle();
}

/// Trouve un onglet par son libellé, dans la barre du bas uniquement.
Finder tab(String label) =>
    find.descendant(of: find.byType(NavigationBar), matching: find.text(label));
