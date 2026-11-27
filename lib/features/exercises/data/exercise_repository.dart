import 'package:clock/clock.dart';
import 'package:drift/drift.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/database/app_database.dart';
import '../../../core/database/database_provider.dart';
import '../../../core/utils/text_normalizer.dart';
import '../domain/exercise_enums.dart';
import '../domain/muscle_weights.dart';

final exerciseRepositoryProvider = Provider<ExerciseRepository>(
  (ref) => ExerciseRepository(ref.watch(appDatabaseProvider)),
);

/// Accès à la bibliothèque d'exercices (docs/SPEC.md §5.1).
class ExerciseRepository {
  ExerciseRepository(this._db);

  final AppDatabase _db;

  /// Exercices actifs triés par nom, avec recherche (EX-02) et filtres (EX-03).
  ///
  /// Renvoie un `Stream` : la liste est renvoyée à nouveau à chaque
  /// modification de la table, l'écran se met donc à jour tout seul.
  Stream<List<Exercise>> watchExercises({
    String search = '',
    Set<BodyPart> bodyParts = const {},
    Set<Equipment> equipment = const {},
  }) {
    final normalized = normalizeForSearch(search);
    final query = _db.select(_db.exercises)
      ..where((e) => e.deletedAt.isNull())
      ..orderBy([(e) => OrderingTerm.asc(e.nameNormalized)]);
    if (normalized.isNotEmpty) {
      query.where((e) => e.nameNormalized.contains(normalized));
    }
    if (bodyParts.isNotEmpty) {
      query.where((e) => e.bodyPart.isInValues(bodyParts));
    }
    if (equipment.isNotEmpty) {
      query.where((e) => e.equipment.isInValues(equipment));
    }
    return query.watch();
  }

  /// Familles d'exercices actives (D69), par identifiant.
  Stream<Map<String, ExerciseFamily>> watchFamilies() =>
      (_db.select(_db.exerciseFamilies)..where((f) => f.deletedAt.isNull()))
          .watch()
          .map((families) => {for (final f in families) f.id: f});

  /// Variantes actives de la famille [familyId] (D69), dans le désordre
  /// (`sortVariants` les range).
  Stream<List<Exercise>> watchFamilyVariants(String familyId) => (_db.select(
    _db.exercises,
  )..where((e) => e.familyId.equals(familyId) & e.deletedAt.isNull())).watch();

  /// L'exercice [id], y compris s'il est archivé ; `null` s'il n'existe pas.
  Future<Exercise?> findById(String id) => _byId(id).getSingleOrNull();

  /// Comme [findById], mais renvoyé à nouveau à chaque modification (fiche).
  Stream<Exercise?> watchExercise(String id) => _byId(id).watchSingleOrNull();

  SimpleSelectStatement<$ExercisesTable, Exercise> _byId(String id) =>
      _db.select(_db.exercises)..where((e) => e.id.equals(id));

  /// Crée un exercice perso (EX-04).
  ///
  /// Lève [DuplicateExerciseNameException] si le nom est déjà pris (EX-06).
  Future<Exercise> createCustom({
    required String name,
    required Equipment equipment,
    required BodyPart bodyPart,
    List<BodyPart> secondaryMuscles = const [],
    required TrackingType trackingType,
    String? instructions,
    bool isUnilateral = false,
  }) async {
    final cleanName = _cleanName(name);
    await _ensureNameAvailable(cleanName);
    return _db
        .into(_db.exercises)
        .insertReturning(
          ExercisesCompanion.insert(
            name: cleanName,
            nameNormalized: normalizeForSearch(cleanName),
            equipment: equipment,
            bodyPart: bodyPart,
            muscleWeights: Value(
              weightsFromMainAndSecondary(bodyPart, secondaryMuscles),
            ),
            trackingType: trackingType,
            instructions: Value(instructions),
            isUnilateral: Value(isUnilateral),
            isCustom: const Value(true),
          ),
        );
  }

  /// Ajoute une variante perso à [source] (D71, D77), avec le libellé
  /// [label] (« Câble ») : rangée dans la famille de [source], créée à ce
  /// moment-là si [source] était seul (nommée comme lui, et [source] y prend
  /// le libellé [sourceLabel], d'ordinaire son matériel). Marche aussi pour un
  /// exercice intégré. La variante est nommée « Famille (Libellé) ».
  ///
  /// Lève [DuplicateVariantLabelException] si la famille a déjà ce libellé,
  /// [DuplicateExerciseNameException] si le nom est déjà pris.
  Future<Exercise> createVariant({
    required Exercise source,
    required String sourceLabel,
    required String label,
    required Equipment equipment,
    required BodyPart bodyPart,
    List<BodyPart> secondaryMuscles = const [],
    required TrackingType trackingType,
    String? instructions,
    bool isUnilateral = false,
  }) => _db.transaction(() async {
    final cleanLabel = _cleanName(label);
    var familyId = source.familyId;
    final String familyName;
    if (familyId == null) {
      familyName = source.name;
      final family = await _db
          .into(_db.exerciseFamilies)
          .insertReturning(
            ExerciseFamiliesCompanion.insert(
              name: familyName,
              nameNormalized: normalizeForSearch(familyName),
              isCustom: const Value(true),
            ),
          );
      familyId = family.id;
      await (_db.update(
        _db.exercises,
      )..where((e) => e.id.equals(source.id))).write(
        ExercisesCompanion(
          familyId: Value(familyId),
          variantLabel: Value(_cleanName(sourceLabel)),
          updatedAt: Value(clock.now()),
        ),
      );
    } else {
      final id = familyId;
      familyName = (await (_db.select(
        _db.exerciseFamilies,
      )..where((f) => f.id.equals(id))).getSingle()).name;
    }
    await _ensureLabelAvailable(familyId, cleanLabel);
    final name = '$familyName ($cleanLabel)';
    await _ensureNameAvailable(name);
    return _db
        .into(_db.exercises)
        .insertReturning(
          ExercisesCompanion.insert(
            name: name,
            nameNormalized: normalizeForSearch(name),
            equipment: equipment,
            bodyPart: bodyPart,
            muscleWeights: Value(
              weightsFromMainAndSecondary(bodyPart, secondaryMuscles),
            ),
            familyId: Value(familyId),
            variantLabel: Value(cleanLabel),
            trackingType: trackingType,
            instructions: Value(instructions),
            isUnilateral: Value(isUnilateral),
            isCustom: const Value(true),
          ),
        );
  });

  /// Change le libellé d'une variante perso (D77) et son nom en conséquence.
  ///
  /// Mêmes exceptions que [createVariant].
  Future<void> renameVariant(Exercise variant, String label) =>
      _db.transaction(() async {
        final familyId = variant.familyId!;
        final cleanLabel = _cleanName(label);
        await _ensureLabelAvailable(familyId, cleanLabel, exceptId: variant.id);
        final familyName = (await (_db.select(
          _db.exerciseFamilies,
        )..where((f) => f.id.equals(familyId))).getSingle()).name;
        final name = '$familyName ($cleanLabel)';
        await _ensureNameAvailable(name, exceptId: variant.id);
        await (_db.update(_db.exercises)
              ..where((e) => e.id.equals(variant.id) & e.isCustom.equals(true)))
            .write(
              ExercisesCompanion(
                name: Value(name),
                nameNormalized: Value(normalizeForSearch(name)),
                variantLabel: Value(cleanLabel),
                updatedAt: Value(clock.now()),
              ),
            );
      });

  Future<void> _ensureLabelAvailable(
    String familyId,
    String label, {
    String? exceptId,
  }) async {
    final siblings = await (_db.select(
      _db.exercises,
    )..where((e) => e.familyId.equals(familyId) & e.deletedAt.isNull())).get();
    final wanted = normalizeForSearch(label);
    if (siblings.any(
      (e) =>
          e.id != exceptId &&
          normalizeForSearch(e.variantLabel ?? '') == wanted,
    )) {
      throw DuplicateVariantLabelException(label);
    }
  }

  /// Modifie la définition d'un exercice perso (EX-05). Celle des exercices
  /// intégrés n'est pas modifiable.
  Future<void> updateCustom(
    String id, {
    required String name,
    required Equipment equipment,
    required BodyPart bodyPart,
    List<BodyPart> secondaryMuscles = const [],
    required TrackingType trackingType,
    String? instructions,
    bool isUnilateral = false,
  }) async {
    final cleanName = _cleanName(name);
    await _ensureNameAvailable(cleanName, exceptId: id);
    await (_db.update(
      _db.exercises,
    )..where((e) => e.id.equals(id) & e.isCustom.equals(true))).write(
      ExercisesCompanion(
        name: Value(cleanName),
        nameNormalized: Value(normalizeForSearch(cleanName)),
        equipment: Value(equipment),
        bodyPart: Value(bodyPart),
        muscleWeights: Value(
          weightsFromMainAndSecondary(bodyPart, secondaryMuscles),
        ),
        trackingType: Value(trackingType),
        instructions: Value(instructions),
        isUnilateral: Value(isUnilateral),
        updatedAt: Value(clock.now()),
      ),
    );
  }

  /// Modifie les préférences d'un exercice, intégré ou perso (EX-08).
  Future<void> updatePreferences(
    String id, {
    required WeightUnit weightUnit,
    required int? defaultRestSeconds,
  }) async {
    await (_db.update(_db.exercises)..where((e) => e.id.equals(id))).write(
      ExercisesCompanion(
        weightUnit: Value(weightUnit),
        defaultRestSeconds: Value(defaultRestSeconds),
        updatedAt: Value(clock.now()),
      ),
    );
  }

  /// Temps de repos par défaut d'un exercice (EX-08), réglé depuis une
  /// ligne de repos (RT-09).
  Future<void> updateDefaultRest(String id, int seconds) async {
    await (_db.update(_db.exercises)..where((e) => e.id.equals(id))).write(
      ExercisesCompanion(
        defaultRestSeconds: Value(seconds),
        updatedAt: Value(clock.now()),
      ),
    );
  }

  /// Note personnelle d'un exercice, intégré ou perso (EX-11) ; vide = aucune.
  Future<void> updateNote(String id, String? note) async {
    final text = note?.trim() ?? '';
    await (_db.update(_db.exercises)..where((e) => e.id.equals(id))).write(
      ExercisesCompanion(
        note: Value(text.isEmpty ? null : text),
        updatedAt: Value(clock.now()),
      ),
    );
  }

  /// Règle (ou retire, si `null`) la photo d'un exercice perso (EX-04,
  /// EX-05), à la place de l'image générique. Le fichier lui-même est géré
  /// par l'appelant (`ExercisePhotoStorage`) : ici, on ne touche qu'au
  /// chemin enregistré.
  Future<void> setPhotoPath(String id, String? photoPath) async {
    await (_db.update(
      _db.exercises,
    )..where((e) => e.id.equals(id) & e.isCustom.equals(true))).write(
      ExercisesCompanion(
        photoPath: Value(photoPath),
        updatedAt: Value(clock.now()),
      ),
    );
  }

  /// Archive un exercice perso (EX-05) : il disparaît de la bibliothèque mais
  /// reste en base, lié aux séances et modèles qui l'utilisent. Son nom
  /// redevient disponible.
  Future<void> archiveCustom(String id) async {
    final now = clock.now();
    await (_db.update(
      _db.exercises,
    )..where((e) => e.id.equals(id) & e.isCustom.equals(true))).write(
      ExercisesCompanion(deletedAt: Value(now), updatedAt: Value(now)),
    );
  }

  String _cleanName(String name) {
    final clean = name.trim().replaceAll(RegExp(r'\s+'), ' ');
    if (clean.isEmpty) {
      throw ArgumentError.value(name, 'name', 'Le nom est obligatoire');
    }
    return clean;
  }

  Future<void> _ensureNameAvailable(String name, {String? exceptId}) async {
    final query = _db.select(_db.exercises)
      ..where(
        (e) =>
            e.nameNormalized.equals(normalizeForSearch(name)) &
            e.deletedAt.isNull(),
      );
    if (exceptId != null) {
      query.where((e) => e.id.equals(exceptId).not());
    }
    if (await query.getSingleOrNull() != null) {
      throw DuplicateExerciseNameException(name);
    }
  }
}

/// Un exercice actif porte déjà ce nom (EX-06).
class DuplicateExerciseNameException implements Exception {
  DuplicateExerciseNameException(this.name);

  final String name;

  @override
  String toString() => 'Un exercice nommé « $name » existe déjà.';
}

/// Une variante de ce libellé existe déjà dans la famille (D77).
class DuplicateVariantLabelException implements Exception {
  DuplicateVariantLabelException(this.label);

  final String label;

  @override
  String toString() => 'La famille a déjà une variante « $label ».';
}
