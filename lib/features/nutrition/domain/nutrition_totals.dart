// Calculs purs du bilan calorique (NU-04, NU-06), sans dépendance à Flutter
// ni à la base : juste des additions sur des totaux.

import '../../../core/database/app_database.dart';

/// Calories et macros (NU-04), additionnées repas par repas.
typedef NutritionTotals = ({
  double kcal,
  double proteinG,
  double carbsG,
  double fatG,
});

const zeroTotals = (kcal: 0.0, proteinG: 0.0, carbsG: 0.0, fatG: 0.0);

/// Totaux d'un [Food] pour une [quantity] (multiplicateur de sa portion de
/// référence, NU-03).
NutritionTotals totalsOf(Food food, double quantity) => (
  kcal: food.kcal * quantity,
  proteinG: food.proteinG * quantity,
  carbsG: food.carbsG * quantity,
  fatG: food.fatG * quantity,
);

NutritionTotals addTotals(NutritionTotals a, NutritionTotals b) => (
  kcal: a.kcal + b.kcal,
  proteinG: a.proteinG + b.proteinG,
  carbsG: a.carbsG + b.carbsG,
  fatG: a.fatG + b.fatG,
);

/// Somme des totaux d'une liste de repas (aliment + quantité).
NutritionTotals sumTotals(Iterable<(Food food, double quantity)> entries) {
  var total = zeroTotals;
  for (final (food, quantity) in entries) {
    total = addTotals(total, totalsOf(food, quantity));
  }
  return total;
}

/// Bilan du jour (NU-06) : calories consommées moins calories actives
/// brûlées (lues dans l'onglet Activité, D36 ; `null` si l'onglet Activité
/// n'a rien ce jour-là — permission refusée ou simplement pas de donnée),
/// comparé à l'objectif (NU-05).
({double balance, double remaining}) dailyBalance({
  required double consumedKcal,
  required double? burnedKcal,
  required double goalKcal,
}) {
  final balance = consumedKcal - (burnedKcal ?? 0);
  return (balance: balance, remaining: goalKcal - balance);
}
