import '../../../core/database/app_database.dart';
import '../../../core/utils/weight_format.dart';
import 'portion_amount.dart';

/// Quantité d'un repas du journal, affichée dans l'unité de la portion
/// (« 80 g ») plutôt qu'un multiplicateur abstrait quand c'est possible
/// (NU-02, NU-03).
String formatFoodQuantity(Food food, double quantity) {
  final portion = parsePortionAmount(food.portionLabel);
  if (portion == null) {
    return '${formatNumber(quantity)} × ${food.portionLabel}';
  }
  return '${formatNumber(quantity * portion.amount)} ${portion.unit}';
}
