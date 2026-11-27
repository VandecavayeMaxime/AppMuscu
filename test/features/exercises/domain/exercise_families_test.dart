import 'package:app_muscu/core/database/app_database.dart';
import 'package:app_muscu/features/exercises/domain/exercise_enums.dart';
import 'package:app_muscu/features/exercises/domain/exercise_families.dart';
import 'package:flutter_test/flutter_test.dart';

final _day = DateTime(2026, 11, 27);

Exercise _exercise(String name, {String? family, String? label}) => Exercise(
  id: name,
  createdAt: _day,
  updatedAt: _day,
  name: name,
  nameNormalized: name.toLowerCase(),
  equipment: Equipment.barbell,
  bodyPart: BodyPart.chest,
  secondaryMuscles: const [],
  muscleWeights: const {BodyPart.chest: 100},
  familyId: family,
  variantLabel: label,
  trackingType: TrackingType.weightReps,
  weightUnit: WeightUnit.kg,
  isUnilateral: false,
  isCustom: true,
);

ExerciseFamily _family(String id, String name) => ExerciseFamily(
  id: id,
  createdAt: _day,
  updatedAt: _day,
  name: name,
  nameNormalized: name.toLowerCase(),
  isCustom: true,
);

void main() {
  final families = {'bp': _family('bp', 'Bench Press')};
  final exercises = [
    _exercise('Arnold Press'),
    _exercise('Bench Press (Dumbbell)', family: 'bp', label: 'Haltères'),
    _exercise('Bench Press (Barbell)', family: 'bp', label: 'Barre'),
    _exercise('Push-Up'),
  ];

  group('libraryRows (D69)', () {
    test('une ligne par famille, en ordre alphabétique', () {
      final rows = libraryRows(exercises, families);

      expect(rows.map((r) => r.title), [
        'Arnold Press',
        'Bench Press',
        'Push-Up',
      ]);
      final bench = rows[1] as FamilyRow;
      expect(bench.variants, hasLength(2));
    });

    test('la recherche trouve aussi le nom de la famille et le libellé', () {
      expect(
        libraryRows(exercises, families, search: 'bench').map((r) => r.title),
        ['Bench Press'],
      );
      final dumbbell = libraryRows(exercises, families, search: 'HALTERES');
      expect(dumbbell.map((r) => r.title), ['Bench Press']);
      expect(
        (dumbbell.single as FamilyRow).variants.map((v) => v.variantLabel),
        ['Haltères'],
      );
      expect(
        libraryRows(exercises, families, search: 'push').map((r) => r.title),
        ['Push-Up'],
      );
    });
  });

  test('exerciseTitle : « Famille · Libellé » pour une variante (D77)', () {
    final names = {'bp': 'Bench Press'};
    expect(exerciseTitle(exercises[1], names), 'Bench Press · Haltères');
    expect(exerciseTitle(exercises[0], names), 'Arnold Press');
    // Familles pas encore lues : le nom complet.
    expect(exerciseTitle(exercises[1], const {}), 'Bench Press (Dumbbell)');
  });
}
