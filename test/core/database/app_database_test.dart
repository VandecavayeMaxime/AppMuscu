import 'package:app_muscu/core/database/app_database.dart';
import 'package:app_muscu/features/exercises/domain/exercise_enums.dart';
import 'package:drift/drift.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../helpers/test_database.dart';

void main() {
  late AppDatabase db;

  setUp(() => db = createTestDatabase());
  tearDown(() => db.close());

  group('bibliothèque initiale (EX-01)', () {
    test('contient les 523 exercices de base', () async {
      final exercises = await db.select(db.exercises).get();

      expect(exercises, hasLength(523));
      expect(
        exercises.every((e) => !e.isCustom && e.deletedAt == null),
        isTrue,
      );
      expect(
        exercises.map((e) => e.name),
        containsAll([
          'Bench Press (Barbell)',
          'Squat (Barbell)',
          'Pull-Up',
          'Plank',
        ]),
      );
    });

    test(
      'muscles pondérés : chaque exercice a son groupe à 100 % (D76)',
      () async {
        final exercises = await db.select(db.exercises).get();

        for (final e in exercises) {
          expect(e.muscleWeights[e.bodyPart], 100, reason: e.name);
        }
        final bench = exercises.firstWhere(
          (e) => e.name == 'Bench Press (Barbell)',
        );
        expect(bench.muscleWeights.values.toSet(), {100, 50});
      },
    );

    test(
      'familles (D69) : variantes rattachées, doublons absents (D72)',
      () async {
        final families = await db.select(db.exerciseFamilies).get();
        final exercises = await db.select(db.exercises).get();
        final names = {for (final e in exercises) e.name};

        expect(families, hasLength(78));
        final pushdown = families.firstWhere(
          (f) => f.name == 'Tricep Pushdown',
        );
        expect(
          exercises.where((e) => e.familyId == pushdown.id).map((e) => e.name),
          unorderedEquals(['Tricep Pushdown (Cable)', 'V-Bar Tricep Pushdown']),
        );
        expect(names, isNot(contains('Preacher Curl')));
        expect(names, isNot(contains('Dumbbell Sumo Squat')));
        // Chaque famille a au moins deux variantes.
        for (final family in families) {
          expect(
            exercises.where((e) => e.familyId == family.id).length,
            greaterThanOrEqualTo(2),
            reason: family.name,
          );
        }
      },
    );

    test('couvre les trois types de suivi', () async {
      final exercises = await db.select(db.exercises).get();

      expect(
        exercises.map((e) => e.trackingType).toSet(),
        TrackingType.values.toSet(),
      );
    });
  });

  group('séance en cours (WO-02)', () {
    test('refuse une deuxième séance en cours', () async {
      await db.into(db.workouts).insert(WorkoutsCompanion.insert(name: 'A'));

      await expectLater(
        db.into(db.workouts).insert(WorkoutsCompanion.insert(name: 'B')),
        throwsA(isA<Exception>()),
      );
    });

    test(
      'accepte une nouvelle séance quand la précédente est terminée',
      () async {
        await db
            .into(db.workouts)
            .insert(
              WorkoutsCompanion.insert(
                name: 'A',
                endedAt: Value(DateTime(2026)),
              ),
            );
        await db.into(db.workouts).insert(WorkoutsCompanion.insert(name: 'B'));

        expect(await db.select(db.workouts).get(), hasLength(2));
      },
    );

    test(
      'accepte une nouvelle séance quand la précédente est supprimée',
      () async {
        await db
            .into(db.workouts)
            .insert(
              WorkoutsCompanion.insert(
                name: 'A',
                deletedAt: Value(DateTime(2026)),
              ),
            );
        await db.into(db.workouts).insert(WorkoutsCompanion.insert(name: 'B'));

        expect(await db.select(db.workouts).get(), hasLength(2));
      },
    );
  });

  group('intégrité', () {
    test('refuse une référence vers un élément inexistant', () async {
      await expectLater(
        db
            .into(db.workoutExercises)
            .insert(
              WorkoutExercisesCompanion.insert(
                workoutId: 'inexistant',
                exerciseId: benchPressId,
                position: 0,
              ),
            ),
        throwsA(isA<Exception>()),
      );
    });

    test("supprimer une séance supprime ses exercices et ses séries", () async {
      final workout = await db
          .into(db.workouts)
          .insertReturning(WorkoutsCompanion.insert(name: 'A'));
      final exercise = await db
          .into(db.workoutExercises)
          .insertReturning(
            WorkoutExercisesCompanion.insert(
              workoutId: workout.id,
              exerciseId: benchPressId,
              position: 0,
            ),
          );
      await db
          .into(db.workoutSets)
          .insert(
            WorkoutSetsCompanion.insert(
              workoutExerciseId: exercise.id,
              position: 0,
            ),
          );

      await db.delete(db.workouts).delete(workout);

      expect(await db.select(db.workoutExercises).get(), isEmpty);
      expect(await db.select(db.workoutSets).get(), isEmpty);
    });
  });
}
