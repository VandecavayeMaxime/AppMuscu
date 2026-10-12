import 'package:clock/clock.dart';
import 'package:drift/drift.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/database/app_database.dart';
import '../../../core/database/database_provider.dart';
import '../../../core/utils/text_normalizer.dart';

final foodRepositoryProvider = Provider<FoodRepository>(
  (ref) => FoodRepository(ref.watch(appDatabaseProvider)),
);

/// Accès à la bibliothèque d'aliments (NU-02).
class FoodRepository {
  FoodRepository(this._db);

  final AppDatabase _db;

  /// Aliments actifs triés par nom, avec recherche par nom (comme EX-02) —
  /// les siens et ceux de Ciqual (D53/D54), sans distinction.
  Stream<List<Food>> watchFoods({String search = ''}) {
    final normalized = normalizeForSearch(search);
    final query = _db.select(_db.foods)
      ..where((f) => f.deletedAt.isNull())
      ..orderBy([(f) => OrderingTerm.asc(f.name)]);
    if (normalized.isNotEmpty) {
      query.where((f) => f.nameNormalized.contains(normalized));
    }
    return query.watch();
  }

  Future<Food?> findById(String id) =>
      (_db.select(_db.foods)..where((f) => f.id.equals(id))).getSingleOrNull();

  /// L'aliment déjà créé pour ce code-barre (NU-08), ou `null` s'il est
  /// encore inconnu.
  Future<Food?> findByBarcode(String barcode) =>
      (_db.select(_db.foods)
            ..where((f) => f.barcode.equals(barcode) & f.deletedAt.isNull()))
          .getSingleOrNull();

  Future<Food> create({
    required String name,
    required String portionLabel,
    required double kcal,
    required double proteinG,
    required double carbsG,
    required double fatG,
    String? barcode,
  }) => _db
      .into(_db.foods)
      .insertReturning(
        FoodsCompanion.insert(
          name: name.trim(),
          nameNormalized: normalizeForSearch(name),
          portionLabel: portionLabel.trim(),
          kcal: kcal,
          proteinG: proteinG,
          carbsG: carbsG,
          fatG: fatG,
          barcode: Value(barcode),
        ),
      );

  Future<void> update(
    String id, {
    required String name,
    required String portionLabel,
    required double kcal,
    required double proteinG,
    required double carbsG,
    required double fatG,
    String? barcode,
  }) => (_db.update(_db.foods)..where((f) => f.id.equals(id))).write(
    FoodsCompanion(
      name: Value(name.trim()),
      nameNormalized: Value(normalizeForSearch(name)),
      portionLabel: Value(portionLabel.trim()),
      kcal: Value(kcal),
      proteinG: Value(proteinG),
      carbsG: Value(carbsG),
      fatG: Value(fatG),
      barcode: Value(barcode),
      updatedAt: Value(clock.now()),
    ),
  );

  /// Archive un aliment (NU-02) : il disparaît de la bibliothèque mais reste
  /// en base, lié aux repas du journal qui l'utilisent déjà (comme un
  /// exercice perso, EX-05). [restore] l'y ramène (appui long, comme une
  /// séance, SA-03).
  Future<void> archive(String id) async {
    final now = clock.now();
    await (_db.update(_db.foods)..where((f) => f.id.equals(id))).write(
      FoodsCompanion(deletedAt: Value(now), updatedAt: Value(now)),
    );
  }

  Future<void> restore(String id) =>
      (_db.update(_db.foods)..where((f) => f.id.equals(id))).write(
        FoodsCompanion(
          deletedAt: const Value(null),
          updatedAt: Value(clock.now()),
        ),
      );
}
