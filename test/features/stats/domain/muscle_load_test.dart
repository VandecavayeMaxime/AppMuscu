import 'package:app_muscu/features/exercises/domain/exercise_enums.dart';
import 'package:app_muscu/features/exercises/domain/muscle_weights.dart';
import 'package:app_muscu/features/stats/domain/muscle_load.dart';
import 'package:flutter_test/flutter_test.dart';

CountedSet _set(BodyPart main, [List<BodyPart> secondary = const []]) =>
    (muscles: weightsFromMainAndSecondary(main, secondary));

void main() {
  group('muscleLoad (RG-17)', () {
    test('chaque muscle compte son implication (D76)', () {
      final load = muscleLoad([
        (
          muscles: {
            BodyPart.lats: 100,
            BodyPart.biceps: 75,
            BodyPart.forearms: 25,
            BodyPart.abs: 0,
          },
        ),
      ]);
      expect(load, {
        BodyPart.lats: 1.0,
        BodyPart.biceps: 0.75,
        BodyPart.forearms: 0.25,
      });
    });

    test('1 par série pour le muscle principal', () {
      final load = muscleLoad([_set(BodyPart.chest), _set(BodyPart.chest)]);
      expect(load, {BodyPart.chest: 2});
    });

    test('½ par muscle secondaire', () {
      final load = muscleLoad([
        _set(BodyPart.chest, [BodyPart.triceps, BodyPart.shoulders]),
      ]);
      expect(load, {
        BodyPart.chest: 1,
        BodyPart.triceps: 0.5,
        BodyPart.shoulders: 0.5,
      });
    });

    test('cumule plusieurs séries sur les mêmes muscles', () {
      final load = muscleLoad([
        _set(BodyPart.lats, [BodyPart.biceps]),
        _set(BodyPart.chest, [BodyPart.biceps]),
      ]);
      expect(load[BodyPart.biceps], 1);
    });

    test('aucune série : carte vide', () {
      expect(muscleLoad(const []), isEmpty);
    });
  });

  group('muscleZoneProgress (SA-04, RG-18)', () {
    // Repère des pectoraux : bas = 6, haut = 20.
    test('0 série : toujours 0 (gris), quel que soit le repère', () {
      expect(muscleZoneProgress(BodyPart.chest, 0), 0);
    });

    test('sous le repère bas : entre 0 et 1', () {
      expect(muscleZoneProgress(BodyPart.chest, 3), 0.5);
      expect(muscleZoneProgress(BodyPart.chest, 6), 1);
    });

    test('entre bas et haut : entre 1 et 2', () {
      expect(muscleZoneProgress(BodyPart.chest, 13), 1.5);
      expect(muscleZoneProgress(BodyPart.chest, 20), 2);
    });

    test('au-delà du repère haut : entre 2 et 3, plafonné', () {
      expect(muscleZoneProgress(BodyPart.chest, 25), 2.5);
      expect(muscleZoneProgress(BodyPart.chest, 30), 3);
      expect(muscleZoneProgress(BodyPart.chest, 100), 3); // plafond
    });

    test('chaque muscle suivi a son propre repère', () {
      expect(muscleVolumeLandmarks.keys.toSet(), muscleMapBodyParts.toSet());
    });
  });

  group('rankedMuscles (SA-05)', () {
    test('du plus au moins travaillé', () {
      final ranked = rankedMuscles({
        BodyPart.abs: 3,
        BodyPart.chest: 10,
        BodyPart.lats: 6,
      });
      expect(ranked.map((e) => e.key), [
        BodyPart.chest,
        BodyPart.lats,
        BodyPart.abs,
      ]);
    });

    test('égalité : ordre de BodyPart (celui de la bibliothèque)', () {
      final ranked = rankedMuscles({BodyPart.triceps: 4, BodyPart.chest: 4});
      expect(ranked.map((e) => e.key), [BodyPart.chest, BodyPart.triceps]);
    });
  });

  group('weeklySetCounts (SA-04)', () {
    final now = DateTime(2026, 9, 26, 18); // un samedi

    WeeklyCountedSet set(
      DateTime workoutStartedAt,
      BodyPart main, [
      List<BodyPart> secondary = const [],
    ]) => (
      workoutStartedAt: workoutStartedAt,
      muscles: weightsFromMainAndSecondary(main, secondary),
    );

    test('au moins 12 semaines, sans trou, la semaine en cours en dernier', () {
      final points = weeklySetCounts(const [], now);
      expect(points, hasLength(12));
      expect(points.last.date, DateTime(2026, 9, 21));
      expect(points.map((p) => p.value), everyElement(0));
    });

    test('sans muscle précisé : toutes les séries comptent 1, quel que soit '
        'le muscle', () {
      final points = weeklySetCounts([
        set(DateTime(2026, 9, 22), BodyPart.chest, [BodyPart.triceps]),
        set(DateTime(2026, 9, 23), BodyPart.lats),
      ], now);
      expect(points.last.value, 2);
    });

    test('avec un muscle précisé : 1 pour le principal, ½ pour un '
        'secondaire, les autres ignorées', () {
      final points = weeklySetCounts(
        [
          set(DateTime(2026, 9, 22), BodyPart.chest),
          set(DateTime(2026, 9, 22), BodyPart.lats, [BodyPart.chest]),
          set(DateTime(2026, 9, 22), BodyPart.quads),
        ],
        now,
        part: BodyPart.chest,
      );
      expect(points.last.value, 1.5);
    });

    test('chaque série dans sa semaine', () {
      final points = weeklySetCounts([
        set(DateTime(2026, 9, 25), BodyPart.chest), // semaine en cours
        set(DateTime(2026, 9, 14), BodyPart.chest), // semaine précédente
      ], now);
      expect(points.last.value, 1);
      expect(points[points.length - 2].value, 1);
    });

    test('remonte jusqu’à la première série si elle est plus ancienne', () {
      final points = weeklySetCounts([
        set(DateTime(2026, 1, 7), BodyPart.chest),
      ], now);
      expect(points.first.date, DateTime(2026, 1, 5));
      expect(points.first.value, 1);
    });
  });
}
