import 'package:drift/drift.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/database/app_database.dart';
import '../../../core/database/database_provider.dart';

final foodLogRepositoryProvider = Provider<FoodLogRepository>(
  (ref) => FoodLogRepository(ref.watch(appDatabaseProvider)),
);

/// Un repas du journal (NU-03), avec son aliment déjà chargé.
typedef FoodEntryWithFood = ({FoodEntry entry, Food food});

/// Accès au journal du jour (NU-03, NU-04).
class FoodLogRepository {
  FoodLogRepository(this._db);

  final AppDatabase _db;

  /// Les repas de [day], du plus ancien au plus récent.
  Stream<List<FoodEntryWithFood>> watchDay(DateTime day) {
    final start = DateTime(day.year, day.month, day.day);
    final end = start.add(const Duration(days: 1));
    final query =
        _db.select(_db.foodEntries).join([
            innerJoin(
              _db.foods,
              _db.foods.id.equalsExp(_db.foodEntries.foodId),
            ),
          ])
          ..where(
            _db.foodEntries.day.isBiggerOrEqualValue(start) &
                _db.foodEntries.day.isSmallerThanValue(end),
          )
          ..orderBy([OrderingTerm.asc(_db.foodEntries.createdAt)]);
    return query.watch().map(
      (rows) => [
        for (final row in rows)
          (
            entry: row.readTable(_db.foodEntries),
            food: row.readTable(_db.foods),
          ),
      ],
    );
  }

  Future<void> addEntry({
    required String foodId,
    required DateTime day,
    required double quantity,
    String? mealLabel,
  }) => _db
      .into(_db.foodEntries)
      .insert(
        FoodEntriesCompanion.insert(
          foodId: foodId,
          day: DateTime(day.year, day.month, day.day),
          quantity: quantity,
          mealLabel: Value(mealLabel),
        ),
      );

  Future<void> updateEntry(
    String id, {
    required double quantity,
    String? mealLabel,
  }) => (_db.update(_db.foodEntries)..where((e) => e.id.equals(id))).write(
    FoodEntriesCompanion(
      quantity: Value(quantity),
      mealLabel: Value(mealLabel),
    ),
  );

  Future<void> deleteEntry(String id) =>
      (_db.delete(_db.foodEntries)..where((e) => e.id.equals(id))).go();
}
