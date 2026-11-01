@Skip('Nutrition retirée de l’app pour le moment (D62)')
library;

import 'package:app_muscu/core/database/app_database.dart';
import 'package:app_muscu/features/nutrition/domain/nutrition_totals.dart';
import 'package:flutter_test/flutter_test.dart';

Food _food({
  double kcal = 100,
  double proteinG = 10,
  double carbsG = 20,
  double fatG = 5,
}) => Food(
  id: 'f1',
  name: 'Aliment',
  nameNormalized: 'aliment',
  portionLabel: '100 g',
  kcal: kcal,
  proteinG: proteinG,
  carbsG: carbsG,
  fatG: fatG,
  createdAt: DateTime(2026),
  updatedAt: DateTime(2026),
  isBuiltIn: false,
);

void main() {
  test('totalsOf multiplie par la quantité (NU-04)', () {
    final totals = totalsOf(_food(kcal: 100, proteinG: 10), 1.5);
    expect(totals.kcal, 150);
    expect(totals.proteinG, 15);
  });

  test('sumTotals additionne plusieurs repas', () {
    final totals = sumTotals([
      (_food(kcal: 100, proteinG: 10, carbsG: 20, fatG: 5), 1.0),
      (_food(kcal: 200, proteinG: 20, carbsG: 40, fatG: 10), 2.0),
    ]);
    expect(totals.kcal, 500);
    expect(totals.proteinG, 50);
    expect(totals.carbsG, 100);
    expect(totals.fatG, 25);
  });

  test('sumTotals sans repas : tout à zéro', () {
    expect(sumTotals(const []), zeroTotals);
  });

  group('dailyBalance (NU-06)', () {
    test('calories brûlées connues : réduisent le bilan', () {
      final result = dailyBalance(
        consumedKcal: 2000,
        burnedKcal: 300,
        goalKcal: 2200,
      );
      expect(result.balance, 1700);
      expect(result.remaining, 500);
    });

    test('calories brûlées inconnues (Activité sans donnée) : ignorées', () {
      final result = dailyBalance(
        consumedKcal: 2000,
        burnedKcal: null,
        goalKcal: 2200,
      );
      expect(result.balance, 2000);
      expect(result.remaining, 200);
    });
  });
}
