// Structure de la base de données (docs/ARCHITECTURE.md §3).
//
// Chaque classe décrit une table SQLite. Drift génère à partir d'elles le code
// d'accès (fichier app_database.g.dart) : `dart run build_runner build`.
// Les noms Dart en camelCase deviennent des colonnes en snake_case
// (`startedAt` → `started_at`).
//
// ⚠️ Drift recopie les valeurs par défaut (`clientDefault(...)`) dans le code
// généré, qui fait partie de app_database.dart : tout ce qu'elles utilisent
// doit être public et importé là-bas aussi.

import 'package:clock/clock.dart';
import 'package:drift/drift.dart';
import 'package:uuid/uuid.dart';

import '../../features/exercises/domain/exercise_enums.dart';
import '../../features/workout/domain/set_type.dart';

const _uuid = Uuid();

/// Nouvel identifiant unique (UUID v4), généré sur l'appareil.
String newId() => _uuid.v4();

/// Stocke une liste de [BodyPart] dans une colonne texte, séparés par des
/// virgules (`'triceps,shoulders'`). Sert aux muscles secondaires d'un
/// exercice (EX-04, EX-09), *ajoutée en v5*.
class BodyPartListConverter extends TypeConverter<List<BodyPart>, String> {
  const BodyPartListConverter();

  @override
  List<BodyPart> fromSql(String fromDb) => fromDb.isEmpty
      ? const []
      : [for (final name in fromDb.split(',')) BodyPart.values.byName(name)];

  @override
  String toSql(List<BodyPart> value) =>
      value.map((part) => part.name).join(',');
}

/// Muscles pondérés d'un exercice (D76) : implication de chaque muscle en
/// pourcentage (25, 50, 75 ou 100 ; un muscle absent vaut 0). Stocké
/// « chest:100,triceps:50 », du plus au moins sollicité.
class MuscleWeightsConverter extends TypeConverter<Map<BodyPart, int>, String> {
  const MuscleWeightsConverter();

  @override
  Map<BodyPart, int> fromSql(String fromDb) => {
    if (fromDb.isNotEmpty)
      for (final pair in fromDb.split(','))
        BodyPart.values.byName(pair.split(':')[0]): int.parse(
          pair.split(':')[1],
        ),
  };

  @override
  String toSql(Map<BodyPart, int> value) {
    final entries = value.entries.where((e) => e.value > 0).toList()
      ..sort((a, b) {
        final byWeight = b.value.compareTo(a.value);
        return byWeight != 0 ? byWeight : a.key.index.compareTo(b.key.index);
      });
    return entries.map((e) => '${e.key.name}:${e.value}').join(',');
  }
}

/// Clé primaire : un UUID généré sur l'appareil (NF-07, prêt pour la sync).
mixin UuidPrimaryKey on Table {
  TextColumn get id => text().clientDefault(newId)();

  @override
  Set<Column> get primaryKey => {id};
}

/// Horodatages et suppression douce (RG-10), pour les racines d'agrégat :
/// exercices, modèles, séances.
mixin Timestamps on Table {
  DateTimeColumn get createdAt => dateTime().clientDefault(clock.now)();
  DateTimeColumn get updatedAt => dateTime().clientDefault(clock.now)();

  /// Renseignée = supprimé (ou archivé) aux yeux de l'utilisateur.
  DateTimeColumn get deletedAt => dateTime().nullable()();
}

// ─── Bibliothèque ────────────────────────────────────────────────────────────

/// Deux exercices actifs ne peuvent pas porter le même nom (EX-06).
@TableIndex.sql(
  'CREATE UNIQUE INDEX exercises_active_name ON exercises (name_normalized) '
  'WHERE deleted_at IS NULL',
)
class Exercises extends Table with UuidPrimaryKey, Timestamps {
  TextColumn get name => text().withLength(min: 1, max: 100)();

  /// Nom en minuscules sans accents, pour la recherche (EX-02).
  TextColumn get nameNormalized => text()();
  TextColumn get equipment => textEnum<Equipment>()();
  TextColumn get bodyPart => textEnum<BodyPart>()();
  TextColumn get trackingType => textEnum<TrackingType>()();

  /// Préférence : temps de repos ; `null` → réglage global (RG-09).
  IntColumn get defaultRestSeconds => integer().nullable()();

  /// Préférence : unité des poids (RG-14).
  TextColumn get weightUnit =>
      textEnum<WeightUnit>().withDefault(const Constant('kg'))();

  /// Consignes d'exécution, affichées dans la fiche (EX-09).
  TextColumn get instructions => text().nullable()();

  /// Note personnelle (réglage de la machine…), attachée à l'exercice où
  /// qu'on la saisisse : fiche, séance, modèle (EX-11). *Ajoutée en v4.*
  TextColumn get note => text().nullable()();

  /// Plus utilisée depuis la v20 : remplacée par [muscleWeights], où la
  /// migration a converti ces muscles (50 %). *Ajoutée en v5.*
  TextColumn get secondaryMuscles => text()
      .map(const BodyPartListConverter())
      .withDefault(const Constant(''))();

  /// Muscles pondérés (D76, RG-17) : implication de chaque muscle, le groupe
  /// [bodyPart] compris (100 % pour le principal). Source de vérité des
  /// muscles d'un exercice. *Ajoutée en v20.*
  TextColumn get muscleWeights => text()
      .map(const MuscleWeightsConverter())
      .withDefault(const Constant(''))();

  /// Famille de l'exercice (D69) : `null` s'il n'en a pas. Les variantes d'une
  /// famille ne diffèrent que par la prise et/ou le matériel (D74).
  /// *Ajoutée en v20.*
  TextColumn get familyId =>
      text().nullable().references(ExerciseFamilies, #id)();

  /// Libellé court de la variante dans sa famille (D77) : ce qui la distingue
  /// (matériel, prise), ex. « Haltères ». Affiché « Famille · Libellé ».
  /// `null` hors famille. *Ajoutée en v21.*
  TextColumn get variantLabel => text().nullable()();

  /// Un côté à la fois (un bras, une jambe) : les séries se saisissent
  /// « poids | reps G | reps D » (D73). *Ajoutée en v22.*
  BoolColumn get isUnilateral => boolean().withDefault(const Constant(false))();

  /// `false` pour les exercices livrés avec l'app.
  BoolColumn get isCustom => boolean().withDefault(const Constant(false))();

  /// Photo prise par l'utilisateur pour un exercice perso (EX-04, EX-05),
  /// à la place de l'image générique. Chemin d'un fichier sur l'appareil,
  /// `null` si aucune photo. *Ajoutée en v17.*
  TextColumn get photoPath => text().nullable()();
}

/// Famille d'exercices (D69) : regroupe à l'affichage des variantes qui ne
/// diffèrent que par la prise et/ou le matériel (D74). Chaque variante reste
/// un exercice à part (historique, records, vidéo, muscles). *Ajoutée en v20.*
class ExerciseFamilies extends Table with UuidPrimaryKey, Timestamps {
  TextColumn get name => text().withLength(min: 1, max: 100)();

  /// Nom en minuscules sans accents, pour la recherche (EX-02).
  TextColumn get nameNormalized => text()();

  /// `false` pour les familles livrées avec l'app (D71 : l'utilisateur peut
  /// créer les siennes).
  BoolColumn get isCustom => boolean().withDefault(const Constant(false))();
}

// ─── Modèles ─────────────────────────────────────────────────────────────────

class Templates extends Table with UuidPrimaryKey, Timestamps {
  TextColumn get name => text()();
  TextColumn get notes => text().nullable()();

  /// Ordre d'affichage dans l'onglet Séance.
  IntColumn get position => integer().withDefault(const Constant(0))();
}

class TemplateExercises extends Table with UuidPrimaryKey {
  TextColumn get templateId =>
      text().references(Templates, #id, onDelete: KeyAction.cascade)();
  TextColumn get exerciseId => text().references(Exercises, #id)();
  IntColumn get position => integer()();
  TextColumn get notes => text().nullable()();
}

class TemplateSets extends Table with UuidPrimaryKey {
  TextColumn get templateExerciseId =>
      text().references(TemplateExercises, #id, onDelete: KeyAction.cascade)();
  IntColumn get position => integer()();
  TextColumn get setType =>
      textEnum<SetType>().withDefault(const Constant('normal'))();
  RealColumn get weightKg => real().nullable()();

  IntColumn get reps => integer().nullable()();

  /// Reps prévues du côté droit, pour un exercice fait un côté à la fois
  /// (D73) : [reps] est alors le côté gauche. *Ajoutée en v23.*
  IntColumn get repsRight => integer().nullable()();
  IntColumn get durationSeconds => integer().nullable()();

  /// Temps de repos propre à la série ; `null` → RG-09.
  IntColumn get restSeconds => integer().nullable()();
}

// ─── Séances ─────────────────────────────────────────────────────────────────

@TableIndex(name: 'workouts_started_at', columns: {#startedAt})
/// Une seule séance en cours à la fois (WO-02) : toutes les séances en cours
/// ont la même valeur indexée (1), l'unicité empêche d'en avoir deux.
@TableIndex.sql(
  'CREATE UNIQUE INDEX one_active_workout ON workouts ((1)) '
  'WHERE ended_at IS NULL AND deleted_at IS NULL',
)
class Workouts extends Table with UuidPrimaryKey, Timestamps {
  TextColumn get name => text()();

  /// Modèle d'origine, s'il y en a un (TP-05, TP-07).
  TextColumn get templateId => text().nullable().references(
    Templates,
    #id,
    onDelete: KeyAction.setNull,
  )();
  DateTimeColumn get startedAt => dateTime().clientDefault(clock.now)();

  /// `null` = séance en cours.
  DateTimeColumn get endedAt => dateTime().nullable()();
  TextColumn get notes => text().nullable()();
}

@TableIndex(name: 'workout_exercises_workout', columns: {#workoutId})
@TableIndex(name: 'workout_exercises_exercise', columns: {#exerciseId})
class WorkoutExercises extends Table with UuidPrimaryKey {
  TextColumn get workoutId =>
      text().references(Workouts, #id, onDelete: KeyAction.cascade)();
  TextColumn get exerciseId => text().references(Exercises, #id)();
  IntColumn get position => integer()();

  /// Plus utilisée depuis la v4 : la note est désormais celle de l'exercice
  /// (`exercises.note`), où la migration a recopié la plus récente.
  TextColumn get notes => text().nullable()();
}

@TableIndex(
  name: 'workout_sets_workout_exercise',
  columns: {#workoutExerciseId},
)
class WorkoutSets extends Table with UuidPrimaryKey {
  TextColumn get workoutExerciseId =>
      text().references(WorkoutExercises, #id, onDelete: KeyAction.cascade)();
  IntColumn get position => integer()();
  TextColumn get setType =>
      textEnum<SetType>().withDefault(const Constant('normal'))();
  RealColumn get weightKg => real().nullable()();

  /// Reps ; pour un exercice fait un côté à la fois (D73), celles du côté
  /// gauche.
  IntColumn get reps => integer().nullable()();

  /// Reps du côté droit, pour un exercice fait un côté à la fois (D73) ;
  /// `null` sinon. *Ajoutée en v22.*
  IntColumn get repsRight => integer().nullable()();
  IntColumn get durationSeconds => integer().nullable()();

  /// Temps de repos propre à la série ; `null` → RG-09.
  IntColumn get restSeconds => integer().nullable()();

  /// `null` = série pas encore validée.
  DateTimeColumn get completedAt => dateTime().nullable()();

  // Valeurs prévues par le modèle d'origine (TP-05), copiées au démarrage :
  // elles s'affichent en gris dans les champs vides (RG-11). Modifier ou
  // supprimer le modèle ensuite ne change donc pas la séance.
  RealColumn get plannedWeightKg => real().nullable()();
  IntColumn get plannedReps => integer().nullable()();

  /// Reps prévues du côté droit (D73), copiées du modèle. *Ajoutée en v23.*
  IntColumn get plannedRepsRight => integer().nullable()();
  IntColumn get plannedDurationSeconds => integer().nullable()();
}

// ─── Mesures ─────────────────────────────────────────────────────────────────

/// Une mesure par jour (RG-22) : tous les champs sont facultatifs, mais il
/// en faut au moins un. En saisir une autre le même jour remplace seulement
/// les champs fournis (les autres restent tels quels). *Ajoutée en v9.*
@TableIndex.sql(
  'CREATE UNIQUE INDEX body_measurements_day ON body_measurements '
  '(measured_at)',
)
class BodyMeasurements extends Table with UuidPrimaryKey {
  DateTimeColumn get measuredAt => dateTime()();

  RealColumn get weightKg => real().nullable()();
  RealColumn get bodyFatPercent => real().nullable()();
  RealColumn get muscleMassKg => real().nullable()();
  RealColumn get neckCm => real().nullable()();
  RealColumn get chestCm => real().nullable()();
  RealColumn get armCm => real().nullable()();

  /// *Ajoutée en v10.*
  RealColumn get forearmCm => real().nullable()();
  RealColumn get waistCm => real().nullable()();
  RealColumn get hipsCm => real().nullable()();

  /// *Ajoutée en v10.*
  RealColumn get glutesCm => real().nullable()();
  RealColumn get thighCm => real().nullable()();
  RealColumn get calfCm => real().nullable()();
}

// ─── Nutrition ───────────────────────────────────────────────────────────────

/// Un aliment de la bibliothèque personnelle (NU-02), avec sa propre portion
/// de référence (libellé libre : « 100 g », « 1 œuf »…). Archivé (`deletedAt`)
/// plutôt que supprimé s'il est déjà utilisé dans le journal, comme un
/// exercice perso (EX-05). *Ajoutée en v14.*
@TableIndex.sql(
  'CREATE UNIQUE INDEX foods_active_barcode ON foods (barcode) '
  'WHERE deleted_at IS NULL AND barcode IS NOT NULL',
)
class Foods extends Table with UuidPrimaryKey, Timestamps {
  // Les intitulés CIQUAL très descriptifs dépassent parfois 100 caractères.
  TextColumn get name => text().withLength(min: 1, max: 200)();

  /// Nom en minuscules sans accents, pour la recherche (comme EX-02).
  TextColumn get nameNormalized => text()();
  TextColumn get portionLabel => text()();
  RealColumn get kcal => real()();
  RealColumn get proteinG => real()();
  RealColumn get carbsG => real()();
  RealColumn get fatG => real()();

  /// Code-barre scanné (NU-07, NU-08) ; `null` si créé à la main.
  TextColumn get barcode => text().nullable()();

  /// Aliment générique livré avec l'app (table Ciqual, D53), par opposition à
  /// un aliment ajouté par l'utilisateur. Sert à ne pas noyer « Aliments »
  /// sous ~3000 entrées : la bibliothèque n'affiche que les siens par défaut,
  /// la recherche porte sur les deux. *Ajoutée en v15.*
  BoolColumn get isBuiltIn => boolean().withDefault(const Constant(false))();
}

/// Un repas du journal (NU-03) : un aliment, une quantité (multiplicateur de
/// sa portion de référence), un jour. *Ajoutée en v14.*
@TableIndex(name: 'food_entries_day', columns: {#day})
class FoodEntries extends Table with UuidPrimaryKey {
  TextColumn get foodId => text().references(Foods, #id)();
  DateTimeColumn get day => dateTime()();
  RealColumn get quantity => real()();
  TextColumn get mealLabel => text().nullable()();
  DateTimeColumn get createdAt => dateTime().clientDefault(clock.now)();
}

// ─── Réglages ────────────────────────────────────────────────────────────────

/// Réglages (ST-*) et état du minuteur de repos, sous forme clé → valeur.
class Settings extends Table {
  TextColumn get key => text()();
  TextColumn get value => text()();

  @override
  Set<Column> get primaryKey => {key};
}
