// Tests des migrations de la base (NF-08).
// Base générée par `dart run drift_dev make-migrations`, complétée à la main.
import 'package:app_muscu/core/database/app_database.dart';
import 'package:app_muscu/core/database/seed/built_in_exercises.dart';
import 'package:app_muscu/core/database/seed/exercise_families.dart';
import 'package:drift/drift.dart';
import 'package:drift_dev/api/migrations_native.dart';
import 'package:flutter_test/flutter_test.dart';

import 'generated/schema.dart';
import 'generated/schema_v1.dart' as v1;
import 'generated/schema_v2.dart' as v2;
import 'generated/schema_v3.dart' as v3;
import 'generated/schema_v4.dart' as v4;
import 'generated/schema_v5.dart' as v5;
import 'generated/schema_v6.dart' as v6;
import 'generated/schema_v7.dart' as v7;
import 'generated/schema_v8.dart' as v8;
import 'generated/schema_v10.dart' as v10;
import 'generated/schema_v11.dart' as v11;
import 'generated/schema_v12.dart' as v12;
import 'generated/schema_v13.dart' as v13;
import 'generated/schema_v17.dart' as v17;
import 'generated/schema_v18.dart' as v18;
import 'generated/schema_v19.dart' as v19;
import 'generated/schema_v20.dart' as v20;
import 'generated/schema_v21.dart' as v21;
import 'generated/schema_v22.dart' as v22;
import 'generated/schema_v23.dart' as v23;
import 'generated/schema_v24.dart' as v24;
import 'generated/schema_v25.dart' as v25;
import 'generated/schema_v26.dart' as v26;

void main() {
  driftRuntimeOptions.dontWarnAboutMultipleDatabases = true;
  late SchemaVerifier verifier;

  setUpAll(() => verifier = SchemaVerifier(GeneratedHelper()));

  // Pour chaque paire de versions : la base migrée doit avoir exactement la
  // même structure qu'une base créée directement dans la nouvelle version.
  group('structure après migration', () {
    const versions = GeneratedHelper.versions;
    for (final (i, fromVersion) in versions.indexed) {
      for (final toVersion in versions.skip(i + 1)) {
        test('v$fromVersion → v$toVersion', () async {
          final schema = await verifier.schemaAt(fromVersion);
          final db = AppDatabase(schema.newConnection());
          await verifier.migrateAndValidate(db, toVersion);
          await db.close();
        });
      }
    }
  });

  test('v1 → v2 : notes → instructions, unité kg, consignes des exercices '
      'intégrés', () async {
    const benchPressId = '509d3ccf-bf4e-411b-a5db-2d2e491f586c';
    const customId = 'custom-hip-thrust';
    const oldExercises = [
      v1.ExercisesData(
        id: benchPressId,
        createdAt: 0,
        updatedAt: 0,
        name: 'Bench Press (Barbell)',
        nameNormalized: 'developpe couche (barre)',
        equipment: 'barbell',
        bodyPart: 'chest',
        trackingType: 'weightReps',
        isCustom: 0,
      ),
      v1.ExercisesData(
        id: customId,
        createdAt: 0,
        updatedAt: 0,
        name: 'Hip thrust',
        nameNormalized: 'hip thrust',
        equipment: 'barbell',
        bodyPart: 'glutes',
        trackingType: 'weightReps',
        defaultRestSeconds: 90,
        notes: 'Menton rentré',
        isCustom: 1,
      ),
    ];
    final expectedExercises = [
      v2.ExercisesData(
        id: benchPressId,
        createdAt: 0,
        updatedAt: 0,
        name: 'Bench Press (Barbell)',
        nameNormalized: 'developpe couche (barre)',
        equipment: 'barbell',
        bodyPart: 'chest',
        trackingType: 'weightReps',
        weightUnit: 'kg',
        instructions: builtInInstructions[benchPressId],
        isCustom: 0,
      ),
      const v2.ExercisesData(
        id: customId,
        createdAt: 0,
        updatedAt: 0,
        name: 'Hip thrust',
        nameNormalized: 'hip thrust',
        equipment: 'barbell',
        bodyPart: 'glutes',
        trackingType: 'weightReps',
        defaultRestSeconds: 90,
        weightUnit: 'kg',
        instructions: 'Menton rentré',
        isCustom: 1,
      ),
    ];

    await verifier.testWithDataIntegrity(
      oldVersion: 1,
      newVersion: 2,
      createOld: v1.DatabaseAtV1.new,
      createNew: v2.DatabaseAtV2.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) =>
          batch.insertAll(oldDb.exercises, oldExercises),
      validateItems: (newDb) async {
        expect(await newDb.select(newDb.exercises).get(), expectedExercises);
      },
    );
  });

  test('v2 → v3 : les séries existantes sont conservées, sans valeurs '
      'prévues', () async {
    const exercise = v2.ExercisesData(
      id: 'squat',
      createdAt: 0,
      updatedAt: 0,
      name: 'Squat',
      nameNormalized: 'squat',
      equipment: 'barbell',
      bodyPart: 'legs',
      trackingType: 'weightReps',
      weightUnit: 'kg',
      isCustom: 0,
    );
    const workout = v2.WorkoutsData(
      id: 'w1',
      createdAt: 0,
      updatedAt: 0,
      name: 'Séance du soir',
      startedAt: 0,
      endedAt: 3600,
    );
    const entry = v2.WorkoutExercisesData(
      id: 'we1',
      workoutId: 'w1',
      exerciseId: 'squat',
      position: 0,
    );
    const oldSet = v2.WorkoutSetsData(
      id: 's1',
      workoutExerciseId: 'we1',
      position: 0,
      setType: 'normal',
      weightKg: 100,
      reps: 5,
      restSeconds: 180,
      completedAt: 600,
    );
    const expectedSet = v3.WorkoutSetsData(
      id: 's1',
      workoutExerciseId: 'we1',
      position: 0,
      setType: 'normal',
      weightKg: 100,
      reps: 5,
      restSeconds: 180,
      completedAt: 600,
    );

    await verifier.testWithDataIntegrity(
      oldVersion: 2,
      newVersion: 3,
      createOld: v2.DatabaseAtV2.new,
      createNew: v3.DatabaseAtV3.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch
          ..insert(oldDb.exercises, exercise)
          ..insert(oldDb.workouts, workout)
          ..insert(oldDb.workoutExercises, entry)
          ..insert(oldDb.workoutSets, oldSet);
      },
      validateItems: (newDb) async {
        expect(await newDb.select(newDb.workoutSets).get(), [expectedSet]);
      },
    );
  });

  test(
    'v3 → v4 : chaque exercice reprend sa dernière note de séance',
    () async {
      v3.ExercisesData exercise(String id) => v3.ExercisesData(
        id: id,
        createdAt: 0,
        updatedAt: 0,
        name: id,
        nameNormalized: id,
        equipment: 'barbell',
        bodyPart: 'legs',
        trackingType: 'weightReps',
        weightUnit: 'kg',
        isCustom: 0,
      );
      v3.WorkoutsData workout(String id, int startedAt) => v3.WorkoutsData(
        id: id,
        createdAt: 0,
        updatedAt: 0,
        name: id,
        startedAt: startedAt,
        endedAt: startedAt + 3600,
      );
      v3.WorkoutExercisesData entry(String workoutId, String? notes) =>
          v3.WorkoutExercisesData(
            id: 'we-$workoutId',
            workoutId: workoutId,
            exerciseId: 'squat',
            position: 0,
            notes: notes,
          );

      await verifier.testWithDataIntegrity(
        oldVersion: 3,
        newVersion: 4,
        createOld: v3.DatabaseAtV3.new,
        createNew: v4.DatabaseAtV4.new,
        openTestedDatabase: AppDatabase.new,
        createItems: (batch, oldDb) {
          batch
            ..insertAll(oldDb.exercises, [exercise('squat'), exercise('bench')])
            ..insertAll(oldDb.workouts, [
              workout('lundi', 1000),
              workout('mercredi', 2000),
              workout('vendredi', 3000),
            ])
            ..insertAll(oldDb.workoutExercises, [
              entry('lundi', 'Ancienne note'),
              entry('mercredi', 'Siège cran 4'),
              entry('vendredi', null), // pas de note cette fois-là
            ]);
        },
        validateItems: (newDb) async {
          final notes = {
            for (final row in await newDb.select(newDb.exercises).get())
              row.id: row.note,
          };
          expect(notes, {'squat': 'Siège cran 4', 'bench': null});
        },
      );
    },
  );

  test(
    'v4 → v5 : les exercices intégrés reçoivent leurs muscles secondaires',
    () async {
      v4.ExercisesData exercise(String id, {String bodyPart = 'quads'}) =>
          v4.ExercisesData(
            id: id,
            createdAt: 0,
            updatedAt: 0,
            name: id,
            nameNormalized: id,
            equipment: 'barbell',
            bodyPart: bodyPart,
            trackingType: 'weightReps',
            weightUnit: 'kg',
            isCustom: 0,
          );
      // Développé couché (intégré, avec des muscles secondaires) et un
      // exercice perso (jamais touché par la migration).
      const benchPressId = '509d3ccf-bf4e-411b-a5db-2d2e491f586c';
      const customId = 'custom-hip-thrust';

      await verifier.testWithDataIntegrity(
        oldVersion: 4,
        newVersion: 5,
        createOld: v4.DatabaseAtV4.new,
        createNew: v5.DatabaseAtV5.new,
        openTestedDatabase: AppDatabase.new,
        createItems: (batch, oldDb) {
          batch.insertAll(oldDb.exercises, [
            exercise(benchPressId, bodyPart: 'chest'),
            exercise(customId, bodyPart: 'glutes'),
          ]);
        },
        validateItems: (newDb) async {
          // `newDb` est le schéma brut de la version 5 (pas `AppDatabase`) :
          // pas de convertisseur, `secondaryMuscles` reste une chaîne.
          final muscles = {
            for (final row in await newDb.select(newDb.exercises).get())
              row.id: row.secondaryMuscles,
          };
          expect(muscles, {
            benchPressId: 'triceps,shoulders',
            customId: '', // exercice perso : pas de muscle secondaire ajouté
          });
        },
      );
    },
  );

  test('v5 → v6 : « Dos » devient dorsaux, lombaires… (D20)', () async {
    v5.ExercisesData exercise(
      String id, {
      required String bodyPart,
      String secondaryMuscles = '',
    }) => v5.ExercisesData(
      id: id,
      createdAt: 0,
      updatedAt: 0,
      name: id,
      nameNormalized: id,
      equipment: 'barbell',
      bodyPart: bodyPart,
      trackingType: 'weightReps',
      weightUnit: 'kg',
      secondaryMuscles: secondaryMuscles,
      isCustom: 0,
    );
    const rowingId = '8087a454-a438-4c79-be98-f6670785da3e';
    const deadliftId = '7c098dc4-7640-4b19-9dda-14dd6f4cb30a';
    const pullUpId = 'd160b037-2046-44ac-ba37-97784a8cade2';
    const customBackId = 'custom-back-exercise';
    const customChestId = 'custom-chest-exercise';

    await verifier.testWithDataIntegrity(
      oldVersion: 5,
      newVersion: 6,
      createOld: v5.DatabaseAtV5.new,
      createNew: v6.DatabaseAtV6.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch.insertAll(oldDb.exercises, [
          exercise(rowingId, bodyPart: 'back'),
          exercise(deadliftId, bodyPart: 'back'),
          exercise(pullUpId, bodyPart: 'back'),
          // Exercice perso « Dos » : bascule par défaut vers « dorsaux ».
          exercise(
            customBackId,
            bodyPart: 'back',
            secondaryMuscles: 'back,triceps',
          ),
          // Sans rapport avec « Dos » : ni le groupe ni les muscles
          // secondaires (déjà « lombaires ») ne doivent bouger.
          exercise(
            customChestId,
            bodyPart: 'chest',
            secondaryMuscles: 'lowerBack,triceps',
          ),
        ]);
      },
      validateItems: (newDb) async {
        final rows = {
          for (final row in await newDb.select(newDb.exercises).get())
            row.id: row,
        };
        expect(rows[rowingId]!.bodyPart, 'lats');
        expect(rows[deadliftId]!.bodyPart, 'lowerBack');
        expect(rows[pullUpId]!.bodyPart, 'lats');
        expect(rows[customBackId]!.bodyPart, 'lats');
        expect(rows[customBackId]!.secondaryMuscles, 'lats,triceps');
        // Ni le groupe ni les muscles secondaires ne bougent quand ils ne
        // valent pas « back ».
        expect(rows[customChestId]!.bodyPart, 'chest');
        expect(rows[customChestId]!.secondaryMuscles, 'lowerBack,triceps');
      },
    );
  });

  test('v6 → v7 : la bibliothèque reçoit 73 exercices de plus (D21), sans '
      'toucher aux exercices déjà en base', () async {
    v6.ExercisesData custom() => v6.ExercisesData(
      id: 'custom-hip-thrust',
      createdAt: 0,
      updatedAt: 0,
      name: 'Hip thrust perso',
      nameNormalized: 'hip thrust perso',
      equipment: 'barbell',
      bodyPart: 'glutes',
      trackingType: 'weightReps',
      weightUnit: 'kg',
      secondaryMuscles: 'hamstrings',
      isCustom: 1,
    );

    await verifier.testWithDataIntegrity(
      oldVersion: 6,
      newVersion: 7,
      createOld: v6.DatabaseAtV6.new,
      createNew: v7.DatabaseAtV7.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch.insertAll(oldDb.exercises, [custom()]);
      },
      validateItems: (newDb) async {
        final all = await newDb.select(newDb.exercises).get();
        // L'exercice perso déjà en base + les 73 nouveaux (la base de test
        // part vide : les 10 du MVP ne sont insérés qu'à la création d'une
        // vraie base, via `onCreate`).
        expect(all, hasLength(1 + 73));
        expect(
          all.where((e) => e.id == 'custom-hip-thrust').single.name,
          'Hip thrust perso',
        );
        // Un nouvel exercice de chaque groupe musculaire ajouté, présent.
        final names = all.map((e) => e.name).toSet();
        expect(names, contains('Shrug (Barbell)'));
        expect(names, contains('Standing Calf Raise'));
      },
    );
  });

  test('v7 → v8 : les exercices intégrés reprennent leur nom d’usage, en '
      'anglais (D22)', () async {
    v7.ExercisesData exercise(
      String id, {
      required String name,
      bool custom = false,
    }) => v7.ExercisesData(
      id: id,
      createdAt: 0,
      updatedAt: 0,
      name: name,
      nameNormalized: name.toLowerCase(),
      equipment: 'barbell',
      bodyPart: 'chest',
      trackingType: 'weightReps',
      weightUnit: 'kg',
      secondaryMuscles: '',
      isCustom: custom ? 1 : 0,
    );
    const benchPressId = '509d3ccf-bf4e-411b-a5db-2d2e491f586c';
    const customId = 'custom-perso';

    await verifier.testWithDataIntegrity(
      oldVersion: 7,
      newVersion: 8,
      createOld: v7.DatabaseAtV7.new,
      createNew: v8.DatabaseAtV8.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch.insertAll(oldDb.exercises, [
          exercise(benchPressId, name: 'Développé couché (barre)'),
          exercise(customId, name: 'Mon exercice perso', custom: true),
        ]);
      },
      validateItems: (newDb) async {
        final rows = {
          for (final row in await newDb.select(newDb.exercises).get())
            row.id: row,
        };
        expect(rows[benchPressId]!.name, 'Bench Press (Barbell)');
        expect(rows[benchPressId]!.nameNormalized, 'bench press (barbell)');
        // Un exercice perso ne fait pas partie de la bibliothèque : son nom
        // ne bouge pas.
        expect(rows[customId]!.name, 'Mon exercice perso');
      },
    );
  });

  test(
    'v10 → v11 : Chest Dip et Tricep Dip passent en poids + reps (D28)',
    () async {
      v10.ExercisesData exercise(
        String id, {
        required String name,
        String trackingType = 'reps',
      }) => v10.ExercisesData(
        id: id,
        createdAt: 0,
        updatedAt: 0,
        name: name,
        nameNormalized: name.toLowerCase(),
        equipment: 'bodyweight',
        bodyPart: 'chest',
        trackingType: trackingType,
        weightUnit: 'kg',
        secondaryMuscles: '',
        isCustom: 0,
      );
      const chestDipId = '5190e591-346d-4944-85aa-1204579521d0';
      const tricepDipId = '5871b2cb-cb62-4433-af1d-69da2e1d3c4d';
      const otherId = 'other-exercise';

      await verifier.testWithDataIntegrity(
        oldVersion: 10,
        newVersion: 11,
        createOld: v10.DatabaseAtV10.new,
        createNew: v11.DatabaseAtV11.new,
        openTestedDatabase: AppDatabase.new,
        createItems: (batch, oldDb) {
          batch.insertAll(oldDb.exercises, [
            exercise(chestDipId, name: 'Chest Dip'),
            exercise(tricepDipId, name: 'Tricep Dip'),
            // Un exercice « reps » qui n'est pas concerné ne bouge pas.
            exercise(otherId, name: 'Push-Up'),
          ]);
        },
        validateItems: (newDb) async {
          final rows = {
            for (final row in await newDb.select(newDb.exercises).get())
              row.id: row,
          };
          expect(rows[chestDipId]!.trackingType, 'weightReps');
          expect(rows[tricepDipId]!.trackingType, 'weightReps');
          expect(rows[otherId]!.trackingType, 'reps');
        },
      );
    },
  );

  test('v11 → v12 : Trapèzes scindé en haut et milieu/bas (D29)', () async {
    v11.ExercisesData exercise(
      String id, {
      required String name,
      String bodyPart = 'chest',
      String secondaryMuscles = '',
    }) => v11.ExercisesData(
      id: id,
      createdAt: 0,
      updatedAt: 0,
      name: name,
      nameNormalized: name.toLowerCase(),
      equipment: 'bodyweight',
      bodyPart: bodyPart,
      trackingType: 'weightReps',
      weightUnit: 'kg',
      secondaryMuscles: secondaryMuscles,
      isCustom: 0,
    );
    const shrugId = 'f60801a4-8ec9-47bb-83ff-bbf9666388b7';
    const facePullId = '75458925-1deb-4d8f-9e4d-acc867a239c3';
    const rearDeltFlyId = 'b9a7bb05-91e6-4d93-a091-8ed7f960ef2b';
    const customId = 'custom-exercise';

    await verifier.testWithDataIntegrity(
      oldVersion: 11,
      newVersion: 12,
      createOld: v11.DatabaseAtV11.new,
      createNew: v12.DatabaseAtV12.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch.insertAll(oldDb.exercises, [
          exercise(shrugId, name: 'Shrug (Dumbbell)', bodyPart: 'trapezius'),
          exercise(
            facePullId,
            name: 'Face Pull (Cable)',
            bodyPart: 'trapezius',
          ),
          exercise(
            rearDeltFlyId,
            name: 'Rear Delt Fly (Dumbbell)',
            bodyPart: 'shoulders',
            secondaryMuscles: 'trapezius',
          ),
          // Exercice perso : bascule par défaut vers le haut.
          exercise(
            customId,
            name: 'Mon exercice perso',
            bodyPart: 'trapezius',
            secondaryMuscles: 'shoulders,trapezius',
          ),
        ]);
      },
      validateItems: (newDb) async {
        final rows = {
          for (final row in await newDb.select(newDb.exercises).get())
            row.id: row,
        };
        expect(rows[shrugId]!.bodyPart, 'trapeziusUpper');
        expect(rows[facePullId]!.bodyPart, 'trapeziusLower');
        expect(rows[rearDeltFlyId]!.secondaryMuscles, 'trapeziusLower');
        expect(rows[customId]!.bodyPart, 'trapeziusUpper');
        expect(rows[customId]!.secondaryMuscles, 'shoulders,trapeziusUpper');
      },
    );
  });

  test('v12 → v13 : la bibliothèque reçoit 445 exercices de plus (D30), sans '
      'toucher aux exercices déjà en base', () async {
    v12.ExercisesData custom() => v12.ExercisesData(
      id: 'custom-hip-thrust',
      createdAt: 0,
      updatedAt: 0,
      name: 'Hip thrust perso',
      nameNormalized: 'hip thrust perso',
      equipment: 'barbell',
      bodyPart: 'glutes',
      trackingType: 'weightReps',
      weightUnit: 'kg',
      secondaryMuscles: 'hamstrings',
      isCustom: 1,
    );

    await verifier.testWithDataIntegrity(
      oldVersion: 12,
      newVersion: 13,
      createOld: v12.DatabaseAtV12.new,
      createNew: v13.DatabaseAtV13.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch.insertAll(oldDb.exercises, [custom()]);
      },
      validateItems: (newDb) async {
        final all = await newDb.select(newDb.exercises).get();
        // L'exercice perso déjà en base + les 445 nouveaux (la base de
        // test part vide : les exercices déjà intégrés ne sont insérés
        // qu'à la création d'une vraie base, via `onCreate`).
        expect(all, hasLength(1 + 445));
        expect(
          all.where((e) => e.id == 'custom-hip-thrust').single.name,
          'Hip thrust perso',
        );
        final names = all.map((e) => e.name).toSet();
        expect(names, contains('Sumo Deadlift'));
        expect(names, contains('Front Squat'));
        expect(names, contains('Dead Bug'));
      },
    );
  });

  test('v17 → v18 : Chest-Supported Row (Machine) gagne le trapèze '
      'milieu/bas en muscle secondaire (D67)', () async {
    v17.ExercisesData exercise(
      String id, {
      required String name,
      String secondaryMuscles = 'biceps',
      int isCustom = 0,
    }) => v17.ExercisesData(
      id: id,
      createdAt: 0,
      updatedAt: 0,
      name: name,
      nameNormalized: name.toLowerCase(),
      equipment: 'machine',
      bodyPart: 'lats',
      trackingType: 'weightReps',
      weightUnit: 'kg',
      secondaryMuscles: secondaryMuscles,
      isCustom: isCustom,
    );
    const rowId = '301363f4-72bb-444e-8d4f-d8b88d6335b5';
    const otherId = 'other-row';

    await verifier.testWithDataIntegrity(
      oldVersion: 17,
      newVersion: 18,
      createOld: v17.DatabaseAtV17.new,
      createNew: v18.DatabaseAtV18.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch.insertAll(oldDb.exercises, [
          exercise(rowId, name: 'Chest-Supported Row (Machine)'),
          // Un exercice perso n'est jamais modifié.
          exercise(otherId, name: 'Mon rowing', isCustom: 1),
        ]);
      },
      validateItems: (newDb) async {
        final rows = {
          for (final row in await newDb.select(newDb.exercises).get())
            row.id: row,
        };
        expect(rows[rowId]!.secondaryMuscles, 'biceps,trapeziusLower');
        expect(rows[otherId]!.secondaryMuscles, 'biceps');
      },
    );
  });

  test('v18 → v19 : Close Grip et V-Bar Lat Pulldown ont les mêmes muscles '
      'secondaires (D68)', () async {
    v18.ExercisesData exercise(
      String id, {
      required String name,
      required String secondaryMuscles,
      int isCustom = 0,
    }) => v18.ExercisesData(
      id: id,
      createdAt: 0,
      updatedAt: 0,
      name: name,
      nameNormalized: name.toLowerCase(),
      equipment: 'cable',
      bodyPart: 'lats',
      trackingType: 'weightReps',
      weightUnit: 'kg',
      secondaryMuscles: secondaryMuscles,
      isCustom: isCustom,
    );
    const closeId = '7323de34-2cd7-4f0f-b736-b638276ae075';
    const vBarId = 'caaa25f3-7fec-4461-ae66-98848e9c3c9e';
    const otherId = 'other-pulldown';

    await verifier.testWithDataIntegrity(
      oldVersion: 18,
      newVersion: 19,
      createOld: v18.DatabaseAtV18.new,
      createNew: v19.DatabaseAtV19.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch.insertAll(oldDb.exercises, [
          exercise(
            closeId,
            name: 'Close Grip Lat Pulldown',
            secondaryMuscles: 'biceps,shoulders,trapeziusUpper',
          ),
          exercise(
            vBarId,
            name: 'V-Bar Lat Pulldown',
            secondaryMuscles: 'biceps,trapeziusUpper',
          ),
          // Un exercice perso n'est jamais modifié.
          exercise(
            otherId,
            name: 'Mon tirage',
            secondaryMuscles: 'biceps',
            isCustom: 1,
          ),
        ]);
      },
      validateItems: (newDb) async {
        final rows = {
          for (final row in await newDb.select(newDb.exercises).get())
            row.id: row,
        };
        const expected = 'biceps,shoulders,trapeziusLower';
        expect(rows[closeId]!.secondaryMuscles, expected);
        expect(rows[vBarId]!.secondaryMuscles, expected);
        expect(rows[otherId]!.secondaryMuscles, 'biceps');
      },
    );
  });

  test('v19 → v20 : muscles pondérés, doublons fusionnés, familles '
      '(D69, D72, D76)', () async {
    v19.ExercisesData exercise(
      String id, {
      required String name,
      String bodyPart = 'biceps',
      String secondaryMuscles = '',
      String? note,
      int isCustom = 0,
    }) => v19.ExercisesData(
      id: id,
      createdAt: 0,
      updatedAt: 0,
      name: name,
      nameNormalized: name.toLowerCase(),
      equipment: 'barbell',
      bodyPart: bodyPart,
      trackingType: 'weightReps',
      weightUnit: 'kg',
      secondaryMuscles: secondaryMuscles,
      note: note,
      isCustom: isCustom,
    );
    // Preacher Curl (Barbell) est un doublon de Preacher Curl.
    const customId = 'perso';
    final keep = builtInMergedDuplicates.entries.first;

    await verifier.testWithDataIntegrity(
      oldVersion: 19,
      newVersion: 20,
      createOld: v19.DatabaseAtV19.new,
      createNew: v20.DatabaseAtV20.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch.insertAll(oldDb.exercises, [
          exercise(keep.value, name: 'Gardé', secondaryMuscles: 'forearms'),
          exercise(keep.key, name: 'Doublon', note: 'Siège cran 4'),
          exercise(
            customId,
            name: 'Mon développé',
            bodyPart: 'chest',
            secondaryMuscles: 'triceps,shoulders',
            isCustom: 1,
          ),
        ]);
        batch.insert(
          oldDb.workouts,
          const v19.WorkoutsData(
            id: 'w',
            createdAt: 0,
            updatedAt: 0,
            name: 'Séance',
            startedAt: 0,
          ),
        );
        batch.insert(
          oldDb.workoutExercises,
          v19.WorkoutExercisesData(
            id: 'we',
            workoutId: 'w',
            exerciseId: keep.key,
            position: 0,
          ),
        );
        batch.insert(
          oldDb.templates,
          const v19.TemplatesData(
            id: 't',
            createdAt: 0,
            updatedAt: 0,
            name: 'Modèle',
            position: 0,
          ),
        );
        batch.insert(
          oldDb.templateExercises,
          v19.TemplateExercisesData(
            id: 'te',
            templateId: 't',
            exerciseId: keep.key,
            position: 0,
          ),
        );
      },
      validateItems: (newDb) async {
        final rows = {
          for (final row in await newDb.select(newDb.exercises).get())
            row.id: row,
        };
        // Doublon supprimé, son historique et sa note repris par l'autre.
        expect(rows.containsKey(keep.key), isFalse);
        expect(rows[keep.value]!.note, 'Siège cran 4');
        final we = await newDb.select(newDb.workoutExercises).getSingle();
        expect(we.exerciseId, keep.value);
        final te = await newDb.select(newDb.templateExercises).getSingle();
        expect(te.exerciseId, keep.value);
        // Muscles pondérés : principal 100 %, secondaires 50 %.
        expect(rows[keep.value]!.muscleWeights, 'biceps:100,forearms:50');
        expect(
          rows[customId]!.muscleWeights,
          'chest:100,shoulders:50,triceps:50',
        );
        // Familles : toutes créées ; l'exercice intégré rattaché, le perso non.
        final families = await newDb.select(newDb.exerciseFamilies).get();
        expect(families, hasLength(builtInFamilies.length));
        expect(rows[keep.value]!.familyId, builtInExerciseFamily[keep.value]);
        expect(rows[customId]!.familyId, equals(null));
      },
    );
  });

  test('v20 → v21 : libellé court des variantes intégrées (D77)', () async {
    final benchId = builtInVariantLabel.keys.first;
    v20.ExercisesData exercise(String id, {int isCustom = 0}) =>
        v20.ExercisesData(
          id: id,
          createdAt: 0,
          updatedAt: 0,
          name: id,
          nameNormalized: id,
          equipment: 'barbell',
          bodyPart: 'chest',
          trackingType: 'weightReps',
          weightUnit: 'kg',
          secondaryMuscles: '',
          muscleWeights: 'chest:100',
          isCustom: isCustom,
        );

    await verifier.testWithDataIntegrity(
      oldVersion: 20,
      newVersion: 21,
      createOld: v20.DatabaseAtV20.new,
      createNew: v21.DatabaseAtV21.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch.insertAll(oldDb.exercises, [
          exercise(benchId),
          exercise('perso', isCustom: 1),
        ]);
      },
      validateItems: (newDb) async {
        final rows = {
          for (final row in await newDb.select(newDb.exercises).get())
            row.id: row,
        };
        expect(rows[benchId]!.variantLabel, builtInVariantLabel[benchId]);
        expect(rows['perso']!.variantLabel, equals(null));
      },
    );
  });

  test('v21 → v22 : exercices faits un côté à la fois, libellés « Poulie » '
      '(D73)', () async {
    final oneArm = builtInUnilateral.first;
    final cableLabel = builtInVariantLabel.entries.firstWhere(
      (e) => e.value == 'Poulie',
    );
    v21.ExercisesData exercise(String id, {String? label, int isCustom = 0}) =>
        v21.ExercisesData(
          id: id,
          createdAt: 0,
          updatedAt: 0,
          name: id,
          nameNormalized: id,
          equipment: 'dumbbell',
          bodyPart: 'lats',
          trackingType: 'weightReps',
          weightUnit: 'kg',
          secondaryMuscles: '',
          muscleWeights: 'lats:100',
          variantLabel: label,
          isCustom: isCustom,
        );

    await verifier.testWithDataIntegrity(
      oldVersion: 21,
      newVersion: 22,
      createOld: v21.DatabaseAtV21.new,
      createNew: v22.DatabaseAtV22.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch.insertAll(oldDb.exercises, [
          exercise(oneArm),
          exercise(cableLabel.key, label: 'Câble'),
          exercise('perso', isCustom: 1),
        ]);
      },
      validateItems: (newDb) async {
        final rows = {
          for (final row in await newDb.select(newDb.exercises).get())
            row.id: row,
        };
        expect(rows[oneArm]!.isUnilateral, 1);
        expect(rows['perso']!.isUnilateral, 0);
        expect(rows[cableLabel.key]!.variantLabel, 'Poulie');
      },
    );
  });

  test('v22 → v23 : reps prévues du côté droit (D73)', () async {
    await verifier.testWithDataIntegrity(
      oldVersion: 22,
      newVersion: 23,
      createOld: v22.DatabaseAtV22.new,
      createNew: v23.DatabaseAtV23.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {},
      validateItems: (newDb) async {
        expect(await newDb.select(newDb.templateSets).get(), isEmpty);
      },
    );
  });

  test('v23 → v24 : fiche Back Lever corrigée (D78)', () async {
    v23.ExercisesData exercise(
      String id, {
      required String name,
      int isCustom = 0,
    }) => v23.ExercisesData(
      id: id,
      createdAt: 0,
      updatedAt: 0,
      name: name,
      nameNormalized: name.toLowerCase(),
      equipment: 'bodyweight',
      bodyPart: 'lowerBack',
      trackingType: 'weightReps',
      weightUnit: 'kg',
      secondaryMuscles: 'shoulders,glutes,abs',
      muscleWeights: 'lowerBack:100,shoulders:50,glutes:50,abs:50',
      isCustom: isCustom,
      isUnilateral: 0,
      instructions: 'dos vers le sol',
    );
    const leverId = 'c933a066-df8f-4161-89be-acaaed331864';
    const customId = 'my-lever';
    await verifier.testWithDataIntegrity(
      oldVersion: 23,
      newVersion: 24,
      createOld: v23.DatabaseAtV23.new,
      createNew: v24.DatabaseAtV24.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch.insertAll(oldDb.exercises, [
          exercise(leverId, name: 'Back Lever'),
          // Un exercice perso n'est jamais modifié.
          exercise(customId, name: 'Mon levier', isCustom: 1),
        ]);
      },
      validateItems: (newDb) async {
        final rows = {
          for (final row in await newDb.select(newDb.exercises).get())
            row.id: row,
        };
        final lever = rows[leverId]!;
        expect(lever.bodyPart, 'lats');
        expect(lever.muscleWeights, contains('lats:100'));
        expect(lever.muscleWeights, contains('biceps:50'));
        expect(lever.muscleWeights, isNot(contains('lowerBack')));
        expect(lever.instructions, contains('ventre vers le sol'));
        expect(rows[customId]!.bodyPart, 'lowerBack');
        expect(rows[customId]!.instructions, 'dos vers le sol');
      },
    );
  });

  test('v24 → v25 : fiche Ball Pike corrigée (D78)', () async {
    const pikeId = '77ada746-1af8-444d-9cf6-4a7d566740ff';
    await verifier.testWithDataIntegrity(
      oldVersion: 24,
      newVersion: 25,
      createOld: v24.DatabaseAtV24.new,
      createNew: v25.DatabaseAtV25.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch.insertAll(oldDb.exercises, [
          const v24.ExercisesData(
            id: pikeId,
            createdAt: 0,
            updatedAt: 0,
            name: 'Ball Pike',
            nameNormalized: 'ball pike',
            equipment: 'other',
            bodyPart: 'obliques',
            trackingType: 'weightReps',
            weightUnit: 'kg',
            secondaryMuscles: 'shoulders,quads,chest',
            muscleWeights: 'obliques:100,shoulders:50,quads:50,chest:50',
            isCustom: 0,
            isUnilateral: 0,
          ),
        ]);
      },
      validateItems: (newDb) async {
        final pike = await (newDb.select(
          newDb.exercises,
        )..where((e) => e.id.equals(pikeId))).getSingle();
        expect(pike.bodyPart, 'abs');
        expect(pike.muscleWeights, contains('abs:100'));
        expect(pike.muscleWeights, contains('obliques:50'));
        expect(pike.muscleWeights, isNot(contains('chest')));
      },
    );
  });

  test('v25 → v26 : muscles de six fiches complétés (D78)', () async {
    const frontSquatId = '6af7e57a-e809-49a2-96f4-5a7d89993955';
    const reverseGripId = '5e60f560-44f2-4f4f-944d-815d61ed3089';
    const twistId = '240276c4-0816-4eeb-816a-d9eb6232c3ed';
    const customId = 'my-squat';
    v25.ExercisesData exercise(
      String id,
      String name,
      String bodyPart,
      String secondaryMuscles,
      String muscleWeights, {
      int isCustom = 0,
    }) => v25.ExercisesData(
      id: id,
      createdAt: 0,
      updatedAt: 0,
      name: name,
      nameNormalized: name.toLowerCase(),
      equipment: 'barbell',
      bodyPart: bodyPart,
      trackingType: 'weightReps',
      weightUnit: 'kg',
      secondaryMuscles: secondaryMuscles,
      muscleWeights: muscleWeights,
      isCustom: isCustom,
      isUnilateral: 0,
    );
    await verifier.testWithDataIntegrity(
      oldVersion: 25,
      newVersion: 26,
      createOld: v25.DatabaseAtV25.new,
      createNew: v26.DatabaseAtV26.new,
      openTestedDatabase: AppDatabase.new,
      createItems: (batch, oldDb) {
        batch.insertAll(oldDb.exercises, [
          exercise(
            frontSquatId,
            'Front Squat',
            'glutes',
            'lowerBack,hamstrings',
            'glutes:100,lowerBack:50,hamstrings:50',
          ),
          exercise(
            reverseGripId,
            'Reverse Grip Lat Pulldown',
            'biceps',
            'shoulders,trapeziusUpper',
            'biceps:100,shoulders:50,trapeziusUpper:50',
          ),
          exercise(
            twistId,
            'Russian Twist',
            'obliques',
            'quads',
            'obliques:100,quads:50',
          ),
          // Un exercice perso n'est jamais modifié.
          exercise(
            customId,
            'Mon squat',
            'glutes',
            'hamstrings',
            'glutes:100,hamstrings:50',
            isCustom: 1,
          ),
        ]);
      },
      validateItems: (newDb) async {
        final rows = {
          for (final row in await newDb.select(newDb.exercises).get())
            row.id: row,
        };
        expect(rows[frontSquatId]!.bodyPart, 'glutes');
        expect(rows[frontSquatId]!.muscleWeights, contains('quads:50'));
        expect(rows[reverseGripId]!.bodyPart, 'lats');
        expect(rows[reverseGripId]!.muscleWeights, contains('lats:100'));
        expect(rows[reverseGripId]!.muscleWeights, contains('biceps:50'));
        expect(rows[twistId]!.muscleWeights, contains('abs:50'));
        expect(rows[customId]!.muscleWeights, 'glutes:100,hamstrings:50');
      },
    );
  });
}
