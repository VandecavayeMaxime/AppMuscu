import 'package:app_muscu/core/utils/date_format.dart';
import 'package:app_muscu/features/stats/domain/weekly_sessions.dart';
import 'package:app_muscu/features/stats/presentation/body_silhouette.dart';
import 'package:app_muscu/features/stats/presentation/line_chart.dart';
import 'package:app_muscu/features/stats/presentation/muscles_tab.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import '../../../helpers/pump_app.dart';
import '../../../helpers/test_database.dart';

void main() {
  final thisMonday = startOfWeek(DateTime.now());
  final lastMonday = DateTime(
    thisMonday.year,
    thisMonday.month,
    thisMonday.day - 7,
  );
  DateTime inWeek(DateTime monday, int offsetDays) =>
      DateTime(monday.year, monday.month, monday.day + offsetDays, 18);

  Future<void> openMuscles(WidgetTester tester) async {
    await tester.tap(tab('Stats'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Muscles'));
    await tester.pumpAndSettle();
  }

  /// Touche le muscle situé à [point] (repère de dessin) sur la silhouette
  /// [view] (SA-04, la première pour la face, la deuxième pour le dos).
  Future<void> tapMuscle(
    WidgetTester tester,
    BodyView view,
    Offset point,
  ) async {
    final finder = find.descendant(
      of: find.byKey(const ValueKey('current-week-silhouettes')),
      matching: find.byType(BodySilhouette),
    );
    final index = view == BodyView.front ? 0 : 1;
    final rect = tester.getRect(finder.at(index));
    await tester.tapAt(
      rect.topLeft +
          Offset(
            rect.width * point.dx / bodyWidth,
            rect.height * point.dy / bodyHeight,
          ),
    );
    await tester.pumpAndSettle();
  }

  Finder musclesScrollable() => find
      .descendant(
        of: find.byType(MusclesTab),
        matching: find.byType(Scrollable),
      )
      .first;

  /// Remonte la liste tout en haut (comme après un changement de semaine,
  /// avant de vérifier l'ordre des muscles les plus travaillés).
  Future<void> scrollToTop(WidgetTester tester) async {
    await tester.drag(musclesScrollable(), const Offset(0, 100000));
    await tester.pumpAndSettle();
  }

  /// Fait défiler l'onglet jusqu'à [label] : avec les 16 muscles toujours
  /// listés (D33), les derniers de la liste dépassent l'écran de test.
  Future<void> scrollToMuscle(WidgetTester tester, String label) =>
      tester.scrollUntilVisible(
        find.text(label),
        200,
        scrollable: musclesScrollable(),
      );

  double? rowHighlightAlpha(WidgetTester tester, String label) {
    final box = tester.widget<ColoredBox>(
      find.descendant(
        of: find.widgetWithText(InkWell, label),
        matching: find.byType(ColoredBox),
      ),
    );
    return box.color.a;
  }

  /// Couleur de la ligne (bas/optimal/élevé, RG-23), sans son opacité.
  Color rowFillColor(WidgetTester tester, String label) {
    final box = tester.widget<ColoredBox>(
      find.descendant(
        of: find.widgetWithText(InkWell, label),
        matching: find.byType(ColoredBox),
      ),
    );
    return box.color.withValues(alpha: 1);
  }

  /// Glisse sur la silhouette pour changer de semaine (SA-04) : vers la
  /// droite pour reculer, vers la gauche pour avancer.
  Future<void> swipeWeek(WidgetTester tester, {required bool forward}) async {
    // Remonte d'abord tout en haut : sinon, la position de la silhouette
    // (et donc le point visé par `fling`) dépend d'où la liste a été
    // laissée défilée par un appel précédent, ce qui rend le geste fragile.
    await tester.drag(musclesScrollable(), const Offset(0, 100000));
    await tester.pumpAndSettle();
    // Le centre de la zone entière tombe pile sur l'espace vide entre les
    // deux silhouettes (face/dos) : on vise plutôt la première (face).
    await tester.fling(
      find
          .descendant(
            of: find.byKey(const ValueKey('current-week-silhouettes')),
            matching: find.byType(BodySilhouette),
          )
          .first,
      Offset(forward ? -300 : 300, 0),
      800,
    );
    await tester.pumpAndSettle();
  }

  testApp(
    'sans série validée : le corps et ses 16 muscles quand même, tous à 0 '
    '(D33)',
    (tester) async {
      await openMuscles(tester);
      expect(find.text('Pectoraux'), findsOneWidget);
      expect(rowHighlightAlpha(tester, 'Pectoraux'), closeTo(0.3, 0.001));
      await scrollToMuscle(tester, 'Mollets');
      expect(find.text('Quadriceps'), findsOneWidget);
      expect(find.text('Mollets'), findsOneWidget);
    },
  );

  testApp(
    'une semaine à la fois, du lundi au dimanche, navigable (SA-04, SA-05, '
    'RG-17)',
    setUp: (db) async {
      // Bench press (chest + triceps, épaules) : cette semaine, 2 séries.
      await addWorkout(
        db,
        day: inWeek(thisMonday, 2),
        sets: [TestSet(80, 8), TestSet(80, 8)],
      );
      // Squat (quads + fessiers, ischios) : la semaine dernière, 1 série.
      await addWorkout(
        db,
        day: inWeek(lastMonday, 2),
        exerciseId: squatId,
        sets: [TestSet(100, 5)],
      );
    },
    (tester) async {
      await openMuscles(tester);

      // Semaine en cours par défaut : seul le bench press compte, et on ne
      // peut pas avancer plus loin.
      expect(find.text(formatWeekRange(thisMonday)), findsOneWidget);
      expect(find.text('Revenir à cette semaine'), findsNothing);
      // Glisser vers l'avant ne fait rien : jamais de semaine future.
      await swipeWeek(tester, forward: true);
      expect(find.text(formatWeekRange(thisMonday)), findsOneWidget);
      final orderThisWeek = ['Pectoraux', 'Épaules', 'Triceps'];
      for (final label in orderThisWeek) {
        expect(find.text(label), findsOneWidget);
      }
      double top(String s) => tester.getTopLeft(find.text(s)).dy;
      for (var i = 1; i < orderThisWeek.length; i++) {
        expect(top(orderThisWeek[i - 1]), lessThan(top(orderThisWeek[i])));
      }
      // Non travaillé cette semaine (D33) : toujours listé, mais après.
      await scrollToMuscle(tester, 'Quadriceps');
      expect(find.text('Quadriceps'), findsOneWidget);

      // Semaine précédente : le squat, pas le bench press.
      await swipeWeek(tester, forward: false);
      await scrollToTop(tester);
      expect(find.text(formatWeekRange(lastMonday)), findsOneWidget);
      expect(find.text('Revenir à cette semaine'), findsOneWidget);
      final orderLastWeek = ['Quadriceps', 'Ischios', 'Fessiers'];
      for (final label in orderLastWeek) {
        expect(find.text(label), findsOneWidget);
      }
      for (var i = 1; i < orderLastWeek.length; i++) {
        expect(top(orderLastWeek[i - 1]), lessThan(top(orderLastWeek[i])));
      }
      expect(find.text('0,5'), findsNWidgets(2)); // Ischios et Fessiers
      // Non travaillé cette semaine-là (D33) : toujours listé, mais après.
      await scrollToMuscle(tester, 'Pectoraux');
      expect(find.text('Pectoraux'), findsOneWidget);

      // Encore avant : aucune séance cette semaine-là (D33 : toujours les 16
      // muscles listés, tous à 0, pas de message dédié).
      await swipeWeek(tester, forward: false);
      await scrollToTop(tester);
      expect(find.text('Pectoraux'), findsOneWidget);
      expect(rowHighlightAlpha(tester, 'Pectoraux'), closeTo(0.3, 0.001));
      await scrollToMuscle(tester, 'Quadriceps');
      expect(find.text('Quadriceps'), findsOneWidget);

      // Retour direct à la semaine en cours.
      await scrollToTop(tester);
      await tester.tap(find.text('Revenir à cette semaine'));
      await tester.pumpAndSettle();
      expect(find.text(formatWeekRange(thisMonday)), findsOneWidget);
      expect(find.text('Pectoraux'), findsOneWidget);

      // Toucher les pectoraux sur la silhouette de face les met en avant.
      expect(rowHighlightAlpha(tester, 'Pectoraux'), closeTo(0.3, 0.001));
      await tapMuscle(tester, BodyView.front, const Offset(305, 377));
      expect(rowHighlightAlpha(tester, 'Pectoraux'), closeTo(0.55, 0.001));

      // Toucher à nouveau retire la mise en avant.
      await tapMuscle(tester, BodyView.front, const Offset(305, 377));
      expect(rowHighlightAlpha(tester, 'Pectoraux'), closeTo(0.3, 0.001));
    },
  );

  testApp(
    'atteindre le repère bas d’un muscle le passe déjà en optimal (RG-23)',
    setUp: (db) => addWorkout(
      db,
      day: inWeek(thisMonday, 2),
      exerciseId: pullUpId,
      // Dorsaux (lats) : repère bas = 8 — exactement atteint ici, aucun
      // muscle secondaire (biceps, avant-bras) n'y contribue.
      sets: [for (var i = 0; i < 8; i++) const TestSet(0, 8)],
    ),
    (tester) async {
      await openMuscles(tester);
      await scrollToMuscle(tester, 'Dorsaux');

      expect(rowFillColor(tester, 'Dorsaux'), optimalColor);
    },
  );

  testApp(
    '« Par muscle »/« Fréquence » bascule la vue, par boutons ou en '
    'balayant',
    setUp: (db) => addWorkout(
      db,
      day: inWeek(thisMonday, 2),
      sets: [TestSet(80, 8), TestSet(80, 8)],
    ),
    (tester) async {
      await openMuscles(tester);

      expect(find.text('Séries par muscle'), findsOneWidget);
      expect(find.text('Fréquence des séries'), findsNothing);

      // Le bouton « Fréquence » : le graphique, sans muscle mis en avant
      // (total de toutes les séries).
      await tester.tap(find.text('Fréquence'));
      await tester.pumpAndSettle();
      expect(find.text('Séries par muscle'), findsNothing);
      expect(find.text('Fréquence des séries'), findsOneWidget);
      expect(find.textContaining('2 séries ·'), findsOneWidget);

      // Balayer vers la droite : retour à la liste.
      await tester.fling(find.byType(LineChart), const Offset(300, 0), 800);
      await tester.pumpAndSettle();
      expect(find.text('Séries par muscle'), findsOneWidget);

      // Mettre un muscle en avant puis rebalayer : le graphique suit ce
      // muscle, plus le total (RG-17 : ½ pour un muscle secondaire).
      await tester.tap(find.text('Pectoraux'));
      await tester.pumpAndSettle();
      await tester.fling(find.text('Pectoraux'), const Offset(-300, 0), 800);
      await tester.pumpAndSettle();
      expect(find.text('Pectoraux, fréquence'), findsOneWidget);
      expect(find.textContaining('2 séries ·'), findsOneWidget);

      // Toucher un point du graphique en sélectionne un autre que le
      // dernier (12 semaines, celle-ci toujours la plus à droite).
      await tester.tapAt(tester.getTopLeft(find.byType(LineChart)));
      await tester.pumpAndSettle();
      expect(find.textContaining('0 séries ·'), findsOneWidget);

      // Le bouton « Par muscle » ramène à la liste.
      await tester.tap(find.text('Par muscle'));
      await tester.pumpAndSettle();
      expect(find.text('Séries par muscle'), findsOneWidget);
    },
  );

  testApp(
    'sans la version Pro, l’onglet Muscles propose de la débloquer (D63)',
    setUp: (db) => lockPro(db),
    (tester) async {
      await openMuscles(tester);

      expect(find.text('Séries par muscle'), findsNothing);
      expect(find.text('Carte musculaire — Pro'), findsOneWidget);

      await tester.tap(find.textContaining('Débloquer'));
      await tester.pumpAndSettle();
      expect(find.text('Carte musculaire — Pro'), findsNothing);
      expect(find.text('Pectoraux'), findsOneWidget);
    },
  );
}
