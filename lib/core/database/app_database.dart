import 'package:clock/clock.dart'; // utilisé par le code généré (dates par défaut)
import 'package:drift/drift.dart';
import 'package:drift_flutter/drift_flutter.dart';

import '../../features/exercises/domain/exercise_enums.dart';
import '../../features/exercises/domain/muscle_weights.dart';
import '../../features/workout/domain/set_type.dart';
import '../utils/text_normalizer.dart';
import 'app_database.steps.dart';
import 'seed/built_in_exercises.dart';
import 'seed/built_in_foods.dart';
import 'seed/exercise_families.dart';
import 'seed/foods_removed_in_v16.dart';
import 'tables.dart';

// Code généré par Drift à partir des tables (ne pas modifier à la main).
part 'app_database.g.dart';

@DriftDatabase(
  tables: [
    ExerciseFamilies,
    Exercises,
    Templates,
    TemplateExercises,
    TemplateSets,
    Workouts,
    WorkoutExercises,
    WorkoutSets,
    BodyMeasurements,
    Settings,
    Foods,
    FoodEntries,
  ],
)
class AppDatabase extends _$AppDatabase {
  /// Ouvre la base `appmuscu.sqlite` dans le dossier de l'app.
  /// Les tests passent un [executor] en mémoire à la place.
  AppDatabase([QueryExecutor? executor])
    : super(executor ?? driftDatabase(name: 'appmuscu'));

  /// Version de la structure (NF-08). Pour la changer :
  /// 1. modifier tables.dart et incrémenter ce numéro ;
  /// 2. `dart run build_runner build` puis `dart run drift_dev make-migrations` ;
  /// 3. écrire l'étape `fromXToY` ci-dessous et compléter test/drift/.
  @override
  int get schemaVersion => 26;

  @override
  MigrationStrategy get migration => MigrationStrategy(
    // Premier lancement : création des tables puis de la bibliothèque (EX-01).
    onCreate: (m) async {
      await m.createAll();
      await batch((b) => b.insertAll(exerciseFamilies, builtInFamilyRows));
      await batch((b) => b.insertAll(exercises, builtInExercises));
      await batch((b) => b.insertAll(foods, builtInFoods));
    },
    // Base existante plus ancienne : on applique les étapes une par une.
    onUpgrade: stepByStep(
      // v2 : fiche exercice — « notes » devient « instructions », unité par
      // exercice, consignes pour les exercices intégrés.
      from1To2: (m, schema) async {
        await m.renameColumn(
          schema.exercises,
          'notes',
          schema.exercises.instructions,
        );
        await m.addColumn(schema.exercises, schema.exercises.weightUnit);
        for (final MapEntry(key: id, value: text)
            in builtInInstructions.entries) {
          await customUpdate(
            'UPDATE exercises SET instructions = ? WHERE id = ?',
            variables: [Variable(text), Variable(id)],
          );
        }
      },
      // v3 : modèles — valeurs prévues copiées dans les séries de la séance.
      from2To3: (m, schema) async {
        final sets = schema.workoutSets;
        await m.addColumn(sets, sets.plannedWeightKg);
        await m.addColumn(sets, sets.plannedReps);
        await m.addColumn(sets, sets.plannedDurationSeconds);
      },
      // v4 : la note est attachée à l'exercice, et non plus à la séance.
      // Chaque exercice reprend la dernière note prise pendant une séance.
      from3To4: (m, schema) async {
        await m.addColumn(schema.exercises, schema.exercises.note);
        await customStatement('''
          UPDATE exercises SET note = (
            SELECT we.notes FROM workout_exercises we
            JOIN workouts w ON w.id = we.workout_id
            WHERE we.exercise_id = exercises.id AND we.notes <> ''
            ORDER BY w.started_at DESC
            LIMIT 1
          )
        ''');
      },
      // v5 : muscles secondaires (carte des muscles, SA-04). Les exercices
      // intégrés reçoivent d'office ceux du tableau de la bibliothèque.
      from4To5: (m, schema) async {
        await m.addColumn(schema.exercises, schema.exercises.secondaryMuscles);
        for (final MapEntry(key: id, value: muscles)
            in builtInSecondaryMuscles.entries) {
          await customUpdate(
            'UPDATE exercises SET secondary_muscles = ? WHERE id = ?',
            variables: [
              Variable(muscles.map((part) => part.name).join(',')),
              Variable(id),
            ],
          );
        }
      },
      // v6 : découpage plus fin des groupes musculaires (D20) : « Dos »
      // devient trapèzes / dorsaux / lombaires, « Abdos » gagne les
      // obliques, « Quadriceps » gagne les adducteurs. La structure ne
      // change pas (aucune colonne ajoutée) : seules les valeurs stockées
      // sont corrigées, sur `body_part` et dans les listes de
      // `secondary_muscles`.
      from5To6: (m, schema) async {
        // Par défaut, un exercice perso « Dos » devient « Dorsaux » (le
        // sens le plus courant). Puis on précise les 3 exercices intégrés
        // qui utilisaient « Dos » (Rowing, Tractions, Soulevé de terre).
        await customStatement(
          "UPDATE exercises SET body_part = 'lats' WHERE body_part = 'back'",
        );
        for (final MapEntry(key: id, value: bodyPart)
            in builtInBodyParts.entries) {
          await customUpdate(
            'UPDATE exercises SET body_part = ? WHERE id = ?',
            variables: [Variable(bodyPart.name), Variable(id)],
          );
        }
        // Aucun exercice intégré n'avait « Dos » en muscle secondaire, mais
        // un exercice perso aurait pu : même bascule vers « dorsaux ». Sans
        // risque de confusion : aucune autre valeur ne contient « back »
        // (« lowerBack » s'écrit avec un B majuscule).
        await customStatement(
          "UPDATE exercises SET secondary_muscles = "
          "REPLACE(secondary_muscles, 'back', 'lats')",
        );
      },
      // v7 : bibliothèque élargie (D21) — 73 exercices de plus, pour que
      // chaque groupe musculaire de la carte des muscles ait au moins un
      // exercice. Aucune colonne ajoutée : la structure ne change pas, donc
      // on écrit avec la table réelle (`exercices`), pas `schema.exercises`.
      from6To7: (m, schema) async {
        await batch((b) => b.insertAll(exercises, builtInExercisesAddedInV7));
      },
      // v8 : les exercices intégrés reprennent leur nom d'usage en salle, en
      // anglais (D22), plutôt qu'une traduction française.
      from7To8: (m, schema) async {
        for (final MapEntry(key: id, value: name) in builtInNames.entries) {
          await customUpdate(
            'UPDATE exercises SET name = ?, name_normalized = ? WHERE id = ?',
            variables: [
              Variable(name),
              Variable(normalizeForSearch(name)),
              Variable(id),
            ],
          );
        }
      },
      // v9 : poids et mensurations (SA-06 à SA-08).
      from8To9: (m, schema) async {
        await m.createTable(schema.bodyMeasurements);
        await m.createIndex(schema.bodyMeasurementsDay);
      },
      // v10 : tours de fesses et d'avant-bras en plus (SA-06).
      from9To10: (m, schema) async {
        final measurements = schema.bodyMeasurements;
        await m.addColumn(measurements, measurements.forearmCm);
        await m.addColumn(measurements, measurements.glutesCm);
      },
      // v11 : Chest Dip et Tricep Dip passent en poids + reps, pour suivre
      // une charge ajoutée à la ceinture (D28).
      from10To11: (m, schema) async {
        for (final id in builtInWeightRepsInV11) {
          await customUpdate(
            "UPDATE exercises SET tracking_type = 'weightReps' WHERE id = ?",
            variables: [Variable(id)],
          );
        }
      },
      // v12 : « Trapèzes » scindé en haut et milieu/bas (D29), sans rien
      // structurel (même colonne texte). Les exercices intégrés concernés
      // sont réattribués ; un exercice perso avec « trapezius » (groupe
      // principal ou secondaire) bascule par défaut vers le haut.
      from11To12: (m, schema) async {
        await customStatement(
          "UPDATE exercises SET body_part = 'trapeziusUpper' "
          "WHERE body_part = 'trapezius'",
        );
        await customStatement(
          "UPDATE exercises SET secondary_muscles = "
          "REPLACE(secondary_muscles, 'trapezius', 'trapeziusUpper') "
          "WHERE secondary_muscles LIKE '%trapezius%'",
        );
        for (final id in builtInTrapeziusUpperInV12) {
          await customUpdate(
            "UPDATE exercises SET body_part = 'trapeziusUpper' WHERE id = ?",
            variables: [Variable(id)],
          );
        }
        for (final id in builtInTrapeziusLowerInV12) {
          await customUpdate(
            "UPDATE exercises SET body_part = 'trapeziusLower' WHERE id = ?",
            variables: [Variable(id)],
          );
        }
        for (final id in builtInTrapeziusLowerSecondaryInV12) {
          await customUpdate(
            "UPDATE exercises SET secondary_muscles = 'trapeziusLower' "
            'WHERE id = ?',
            variables: [Variable(id)],
          );
        }
      },
      // v13 : bibliothèque très largement élargie (D30) — 445 exercices de
      // plus, à partir du jeu de données ouvert RepDB (illustrations
      // cohérentes, voir docs/ARCHITECTURE.md §4). Aucune colonne ajoutée.
      from12To13: (m, schema) async {
        await batch((b) => b.insertAll(exercises, builtInExercisesAddedInV13));
      },
      // v14 : bibliothèque d'aliments et journal (NU, D46/D47).
      from13To14: (m, schema) async {
        await m.createTable(schema.foods);
        await m.createIndex(schema.foodsActiveBarcode);
        await m.createTable(schema.foodEntries);
        await m.createIndex(schema.foodEntriesDay);
      },
      // v15 : bibliothèque d'aliments génériques Ciqual (D53).
      from14To15: (m, schema) async {
        await m.addColumn(schema.foods, schema.foods.isBuiltIn);
        await batch((b) => b.insertAll(foods, builtInFoods));
      },
      // v16 : la liste Ciqual gardait une entrée par découpe/variante (D54,
      // ex. 24 pour l'agneau) — ne reste que l'« aliment moyen » le plus
      // générique par sous-groupe (ex. agneau cru/cuit). Aucune colonne
      // ajoutée : purge des aliments intégrés devenus inutiles.
      from15To16: (m, schema) async {
        await (delete(foods)..where(
              (f) => f.isBuiltIn.equals(true) & f.id.isIn(foodsRemovedInV16),
            ))
            .go();
      },
      // v17 : photo pour un exercice perso, à la place de l'image générique.
      from16To17: (m, schema) async {
        await m.addColumn(schema.exercises, schema.exercises.photoPath);
      },
      // v18 : muscles secondaires d'exercices intégrés corrigés (D67), sans
      // rien de structurel (Chest-Supported Row : + trapèze milieu/bas).
      from17To18: (m, schema) async {
        for (final id in builtInSecondaryMusclesFixedInV18) {
          await customUpdate(
            'UPDATE exercises SET secondary_muscles = ? '
            'WHERE id = ? AND is_custom = 0',
            variables: [
              Variable(
                const BodyPartListConverter().toSql(
                  builtInSecondaryMuscles[id]!,
                ),
              ),
              Variable(id),
            ],
          );
        }
      },
      // v19 : Close Grip et V-Bar Lat Pulldown, même geste, mêmes muscles
      // secondaires (D68), sans rien de structurel.
      from18To19: (m, schema) async {
        for (final id in builtInSecondaryMusclesFixedInV19) {
          await customUpdate(
            'UPDATE exercises SET secondary_muscles = ? '
            'WHERE id = ? AND is_custom = 0',
            variables: [
              Variable(
                const BodyPartListConverter().toSql(
                  builtInSecondaryMuscles[id]!,
                ),
              ),
              Variable(id),
            ],
          );
        }
      },
      // v20 : familles d'exercices (D69), muscles pondérés (D76), doublons de
      // la bibliothèque fusionnés (D72).
      from19To20: (m, schema) async {
        await m.createTable(schema.exerciseFamilies);
        await m.addColumn(schema.exercises, schema.exercises.muscleWeights);
        await m.addColumn(schema.exercises, schema.exercises.familyId);
        // Muscles pondérés : le groupe principal à 100 %, les secondaires à
        // 50 % (exactement ce que comptait RG-17), exercices perso compris.
        final rows = await customSelect(
          'SELECT id, body_part, secondary_muscles FROM exercises',
        ).get();
        for (final row in rows) {
          final weights = weightsFromMainAndSecondary(
            BodyPart.values.byName(row.read<String>('body_part')),
            const BodyPartListConverter().fromSql(
              row.read<String>('secondary_muscles'),
            ),
          );
          await customUpdate(
            'UPDATE exercises SET muscle_weights = ? WHERE id = ?',
            variables: [
              Variable(const MuscleWeightsConverter().toSql(weights)),
              Variable(row.read<String>('id')),
            ],
          );
        }
        // Doublons : séances et modèles rattachés à l'exercice gardé, la note
        // reprise si l'exercice gardé n'en a pas, puis le doublon supprimé.
        for (final MapEntry(key: dup, value: keep)
            in builtInMergedDuplicates.entries) {
          final exists = await customSelect(
            'SELECT COUNT(*) AS n FROM exercises WHERE id IN (?, ?)',
            variables: [Variable(dup), Variable(keep)],
          ).getSingle();
          if (exists.read<int>('n') < 2) continue;
          for (final table in ['workout_exercises', 'template_exercises']) {
            await customUpdate(
              'UPDATE $table SET exercise_id = ? WHERE exercise_id = ?',
              variables: [Variable(keep), Variable(dup)],
            );
          }
          await customUpdate(
            'UPDATE exercises SET note = '
            '(SELECT note FROM exercises WHERE id = ?) '
            "WHERE id = ? AND (note IS NULL OR note = '')",
            variables: [Variable(dup), Variable(keep)],
          );
          await customUpdate(
            'DELETE FROM exercises WHERE id = ?',
            variables: [Variable(dup)],
          );
        }
        // Familles intégrées et rattachement des exercices intégrés.
        final now = clock.now();
        for (final family in builtInFamilies) {
          await customInsert(
            'INSERT INTO exercise_families '
            '(id, name, name_normalized, is_custom, created_at, updated_at) '
            'VALUES (?, ?, ?, 0, ?, ?)',
            variables: [
              Variable(family.id),
              Variable(family.name),
              Variable(normalizeForSearch(family.name)),
              Variable(now),
              Variable(now),
            ],
          );
        }
        for (final MapEntry(key: exercise, value: family)
            in builtInExerciseFamily.entries) {
          await customUpdate(
            'UPDATE exercises SET family_id = ? '
            'WHERE id = ? AND is_custom = 0',
            variables: [Variable(family), Variable(exercise)],
          );
        }
      },
      // v21 : libellé court de chaque variante dans sa famille (D77).
      from20To21: (m, schema) async {
        await m.addColumn(schema.exercises, schema.exercises.variantLabel);
        for (final MapEntry(key: id, value: label)
            in builtInVariantLabel.entries) {
          await customUpdate(
            'UPDATE exercises SET variant_label = ? '
            'WHERE id = ? AND is_custom = 0',
            variables: [Variable(label), Variable(id)],
          );
        }
      },
      // v22 : un côté à la fois (D73) — exercices unilatéraux et reps du
      // côté droit ; libellés des variantes intégrées « Câble » → « Poulie ».
      from21To22: (m, schema) async {
        await m.addColumn(schema.exercises, schema.exercises.isUnilateral);
        await m.addColumn(schema.workoutSets, schema.workoutSets.repsRight);
        for (final id in builtInUnilateral) {
          await customUpdate(
            'UPDATE exercises SET is_unilateral = 1 '
            'WHERE id = ? AND is_custom = 0',
            variables: [Variable(id)],
          );
        }
        for (final MapEntry(key: id, value: label)
            in builtInVariantLabel.entries) {
          await customUpdate(
            'UPDATE exercises SET variant_label = ? '
            'WHERE id = ? AND is_custom = 0',
            variables: [Variable(label), Variable(id)],
          );
        }
      },
      // v23 : un modèle prévoit aussi les reps de chaque côté (D73).
      from22To23: (m, schema) async {
        await m.addColumn(schema.templateSets, schema.templateSets.repsRight);
        await m.addColumn(
          schema.workoutSets,
          schema.workoutSets.plannedRepsRight,
        );
      },
      // v24 : fiches intégrées corrigées (D78) — groupe principal, muscles
      // pondérés et consignes repris de la bibliothèque (Back Lever).
      from23To24: (m, schema) async {
        await _refreshBuiltIns(builtInExercisesFixedInV24);
      },
      // v25 : fiche Ball Pike corrigée (D78), même principe.
      from24To25: (m, schema) async {
        await _refreshBuiltIns(builtInExercisesFixedInV25);
      },
      // v26 : six fiches complétées (D78) — quadriceps des squats et fentes,
      // abdos des rotations, dorsaux du tirage prise inversée.
      from25To26: (m, schema) async {
        await _refreshBuiltIns(builtInExercisesFixedInV26);
      },
    ),
    // À chaque ouverture : SQLite n'applique les clés étrangères que si on le demande.
    beforeOpen: (details) async {
      await customStatement('PRAGMA foreign_keys = ON');
    },
  );

  /// Fiches intégrées corrigées (D78) : groupe principal, muscles pondérés et
  /// consignes repris de la bibliothèque ; les exercices perso ne sont jamais
  /// modifiés.
  Future<void> _refreshBuiltIns(Iterable<String> ids) async {
    for (final id in ids) {
      await customUpdate(
        'UPDATE exercises SET body_part = ?, secondary_muscles = ?, '
        'muscle_weights = ?, instructions = ? '
        'WHERE id = ? AND is_custom = 0',
        variables: [
          Variable(builtInBodyParts[id]!.name),
          Variable(
            const BodyPartListConverter().toSql(
              builtInSecondaryMuscles[id] ?? const [],
            ),
          ),
          Variable(
            const MuscleWeightsConverter().toSql(builtInMuscleWeights[id]!),
          ),
          Variable(builtInInstructions[id]),
          Variable(id),
        ],
      );
    }
  }
}
