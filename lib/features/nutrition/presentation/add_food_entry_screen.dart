import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/database/app_database.dart';
import '../../../core/utils/weight_format.dart';
import '../data/food_log_repository.dart';
import '../data/food_repository.dart';
import '../domain/meal_label.dart';
import 'quantity_dialog.dart';

/// « + » d'un repas (D48) : choisir un aliment de la bibliothèque et une
/// quantité, ou créer l'aliment s'il n'existe pas encore. [mealLabel] est
/// celui de la section d'où on vient (Petit-déjeuner, Déjeuner…) ; un
/// glisser-déposer permet de changer un aliment de repas ensuite (D49).
class AddFoodEntryScreen extends ConsumerStatefulWidget {
  const AddFoodEntryScreen({super.key, required this.day, this.mealLabel});

  final DateTime day;
  final MealLabel? mealLabel;

  @override
  ConsumerState<AddFoodEntryScreen> createState() => _AddFoodEntryScreenState();
}

class _AddFoodEntryScreenState extends ConsumerState<AddFoodEntryScreen> {
  final _searchController = TextEditingController();

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _pickFood(Food food) async {
    final quantity = await showQuantityDialog(context, food: food);
    if (quantity == null || !mounted) return;
    await ref
        .read(foodLogRepositoryProvider)
        .addEntry(
          foodId: food.id,
          day: widget.day,
          quantity: quantity,
          mealLabel: widget.mealLabel?.name,
        );
    if (mounted) context.pop();
  }

  Future<void> _createFood() async {
    final foodId = await context.push<String>('/nutrition/aliments/nouveau');
    if (foodId == null || !mounted) return;
    final food = await ref.read(foodRepositoryProvider).findById(foodId);
    if (food != null && mounted) await _pickFood(food);
  }

  @override
  Widget build(BuildContext context) {
    final foods = ref.watch(_foodsProvider(_searchController.text));

    return Scaffold(
      appBar: AppBar(
        title: Text(
          widget.mealLabel == null
              ? 'Ajouter un aliment'
              : widget.mealLabel!.label,
        ),
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: TextField(
              controller: _searchController,
              decoration: const InputDecoration(
                labelText: 'Rechercher un aliment',
                prefixIcon: Icon(Icons.search),
              ),
              onChanged: (_) => setState(() {}),
            ),
          ),
          Expanded(
            child: foods.when(
              skipLoadingOnReload: true,
              data: (items) => ListView(
                children: [
                  for (final food in items)
                    ListTile(
                      title: Text(food.name),
                      subtitle: Text(food.portionLabel),
                      trailing: Text('${formatNumber(food.kcal)} kcal'),
                      onTap: () => _pickFood(food),
                    ),
                  ListTile(
                    leading: const Icon(Icons.add),
                    title: const Text('Nouvel aliment'),
                    onTap: _createFood,
                  ),
                ],
              ),
              loading: () => const Center(child: CircularProgressIndicator()),
              error: (error, stack) => Center(child: Text('$error')),
            ),
          ),
        ],
      ),
    );
  }
}

final _foodsProvider = StreamProvider.autoDispose.family<List<Food>, String>(
  (ref, search) => ref.watch(foodRepositoryProvider).watchFoods(search: search),
);
