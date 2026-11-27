import 'dart:io';

import 'package:app_muscu/app/app.dart';
import 'package:app_muscu/core/database/app_database.dart';
import 'package:app_muscu/core/database/database_provider.dart';
import 'package:app_muscu/core/database/seed/built_in_exercises.dart';
import 'package:app_muscu/core/database/seed/exercise_families.dart';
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

/// Exercice intégré rangé dans une famille (D69) : la liste affiche la
/// famille, la variante se choisit dedans par son libellé (D77).
typedef _Variant = ({String family, String label});

final Map<String, _Variant> _variantsByName = () {
  final familyNames = {for (final f in builtInFamilies) f.id: f.name};
  return {
    for (final e in builtInExercises)
      if (builtInExerciseFamily[e.id.value] case final familyId?)
        e.name.value: (
          family: familyNames[familyId]!,
          label: builtInVariantLabel[e.id.value]!,
        ),
  };
}();

/// Nom affiché partout ailleurs que dans la bibliothèque (séance, modèles…) :
/// « Bench Press · Barre » pour une variante (D77), le nom sinon.
String shownName(String name) => switch (_variantsByName[name]) {
  final v? => '${v.family} · ${v.label}',
  null => name,
};

/// Nom affiché dans la bibliothèque et en titre de la fiche : celui de la
/// famille pour une variante (D69), le nom sinon.
String listedName(String name) => _variantsByName[name]?.family ?? name;

/// Trouve l'exercice [name] dans une liste paresseuse (bibliothèque ou
/// sélecteur), en faisant défiler jusqu'à lui si besoin. Sert aussi bien à
/// vérifier sa présence (`expect(await findExerciseTile(...), findsOneWidget)`)
/// qu'à le toucher. Pour une variante, c'est la ligne de sa famille.
Future<Finder> findExerciseTile(WidgetTester tester, String name) async {
  await _scrollExerciseListToTop(tester);
  final tile = find.widgetWithText(
    ListTile,
    _variantsByName[name]?.family ?? name,
  );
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
  return tile.first;
}

/// Fiche ouverte sur une variante : touche la puce de [name] si ce n'est pas
/// déjà elle (la famille s'ouvre sur sa variante la plus faite).
Future<void> _showVariant(WidgetTester tester, String name) async {
  final variant = _variantsByName[name];
  if (variant == null) return;
  final chip = find.widgetWithText(ChoiceChip, variant.label);
  await tester.ensureVisible(chip);
  await tester.pumpAndSettle();
  if (!tester.widget<ChoiceChip>(chip).selected) {
    await tester.tap(chip);
    await tester.pumpAndSettle();
  }
}

/// Dans le sélecteur d'exercices, sélectionne l'exercice [name] (toucher la
/// ligne), en faisant d'abord défiler la liste jusqu'à lui. Pour une
/// variante : la feuille de sa famille s'ouvre, on coche son libellé, puis on
/// la referme.
Future<void> checkExercise(WidgetTester tester, String name) async {
  final tile = await findExerciseTile(tester, name);
  await tester.ensureVisible(tile);
  await tester.pumpAndSettle();
  await tester.tap(tile);
  await tester.pump();
  final variant = _variantsByName[name];
  if (variant == null) return;
  await tester.pumpAndSettle();
  await tester.tap(find.widgetWithText(CheckboxListTile, variant.label));
  await tester.pumpAndSettle();
  await tester.tapAt(const Offset(20, 20)); // ferme la feuille
  await tester.pumpAndSettle();
}

/// Touche l'exercice [name] dans une liste (bibliothèque, sélecteur…), en
/// faisant d'abord défiler jusqu'à lui (voir [checkExercise]). Dans la
/// bibliothèque, ouvre sa fiche (sur la bonne variante) ; dans le sélecteur,
/// le sélectionne (voir [openExerciseFiche] pour ouvrir sa fiche depuis le
/// sélecteur).
Future<void> tapExercise(WidgetTester tester, String name) async {
  final tile = await findExerciseTile(tester, name);
  await tester.ensureVisible(tile);
  await tester.pumpAndSettle();
  await tester.tap(tile);
  await tester.pumpAndSettle();
  final variant = _variantsByName[name];
  if (variant == null) return;
  final sheetOption = find.widgetWithText(CheckboxListTile, variant.label);
  if (sheetOption.evaluate().isNotEmpty) {
    // Sélecteur : la feuille de la famille.
    await tester.tap(sheetOption);
    await tester.pumpAndSettle();
    await tester.tapAt(const Offset(20, 20));
    await tester.pumpAndSettle();
  } else {
    await _showVariant(tester, name);
  }
}

/// Dans le sélecteur d'exercices, ouvre la fiche de [name] par un appui long
/// (un simple appui le sélectionne, voir [checkExercise]).
Future<void> openExerciseFiche(WidgetTester tester, String name) async {
  final tile = await findExerciseTile(tester, name);
  await tester.ensureVisible(tile);
  await tester.pumpAndSettle();
  await tester.longPress(tile);
  await tester.pumpAndSettle();
  await _showVariant(tester, name);
}

/// Fait défiler l'onglet de la fiche d'un exercice jusqu'à [finder] : la
/// vidéo et les silhouettes des muscles (D76) sont en haut, le reste n'est
/// construit qu'une fois la liste défilée. La liste verticale seulement : la
/// rangée de puces des variantes (D77) défile, elle, à l'horizontale.
Future<void> scrollInFiche(WidgetTester tester, Finder finder) async {
  await tester.scrollUntilVisible(
    finder,
    200,
    scrollable: find
        .byWidgetPredicate(
          (w) => w is Scrollable && w.axisDirection == AxisDirection.down,
        )
        .first,
  );
  await tester.pumpAndSettle();
}

/// En mode « réorganiser », fait glisser l'exercice [name] par sa poignée
/// jusqu'en haut de la liste.
Future<void> dragUp(WidgetTester tester, String name) async {
  final handle = find.descendant(
    of: find.widgetWithText(ListTile, shownName(name)),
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
