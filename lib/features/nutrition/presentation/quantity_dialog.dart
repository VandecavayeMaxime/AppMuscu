import 'package:material_ui/material_ui.dart';

import '../../../core/database/app_database.dart';
import '../../../core/utils/input_parsing.dart';
import '../../../core/utils/weight_format.dart';
import '../domain/portion_amount.dart';

/// Quantité d'un repas du journal (NU-03), saisie à l'ajout d'un aliment ou
/// modifiée depuis le journal du jour — seul le repas d'origine (celui dont
/// on a touché le « + », ou celui où l'aliment est déjà) détermine le repas :
/// plus la peine de le choisir ici, un glisser-déposer permet d'en changer
/// ensuite (D49). Si la portion de référence commence par un nombre
/// (« 100 g », « 1 œuf », NU-02), la quantité se saisit directement dans
/// cette unité (ex. 80 g) plutôt que comme un multiplicateur abstrait de la
/// portion entière.
Future<double?> showQuantityDialog(
  BuildContext context, {
  required Food food,
  double initialQuantity = 1,
}) {
  final portion = parsePortionAmount(food.portionLabel);
  final label = portion == null
      ? 'Quantité (portions de ${food.portionLabel})'
      : 'Quantité (${portion.unit})';
  final initialAmount = portion == null
      ? initialQuantity
      : initialQuantity * portion.amount;
  final controller = TextEditingController(text: formatNumber(initialAmount));
  return showDialog<double>(
    context: context,
    builder: (context) => AlertDialog(
      title: Text(food.name),
      content: TextField(
        controller: controller,
        autofocus: true,
        keyboardType: const TextInputType.numberWithOptions(decimal: true),
        decoration: InputDecoration(labelText: label),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Annuler'),
        ),
        FilledButton(
          onPressed: () {
            final amount = parseDecimal(controller.text);
            if (amount != null && amount > 0) {
              final quantity = portion == null
                  ? amount
                  : amount / portion.amount;
              Navigator.pop(context, quantity);
            }
          },
          child: const Text('Enregistrer'),
        ),
      ],
    ),
  );
}
