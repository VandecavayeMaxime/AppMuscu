import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/database/app_database.dart';
import '../../../core/utils/weight_format.dart';
import '../../../core/widgets/undo_snack_bar.dart';
import '../data/food_repository.dart';

enum _FoodAction { delete }

/// Bibliothèque d'aliments (NU-02) : recherche, création, modification, et
/// suppression par appui long (comme une séance, SA-03).
class FoodLibraryScreen extends ConsumerStatefulWidget {
  const FoodLibraryScreen({super.key});

  @override
  ConsumerState<FoodLibraryScreen> createState() => _FoodLibraryScreenState();
}

class _FoodLibraryScreenState extends ConsumerState<FoodLibraryScreen> {
  final _searchController = TextEditingController();

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  /// Menu de l'appui long sur un aliment (comme une séance, SA-03).
  Future<void> _showFoodMenu(Food food, Offset position) async {
    final overlay =
        Overlay.of(context).context.findRenderObject()! as RenderBox;
    final action = await showMenu<_FoodAction>(
      context: context,
      position: RelativeRect.fromRect(
        position & Size.zero,
        Offset.zero & overlay.size,
      ),
      items: const [
        PopupMenuItem(value: _FoodAction.delete, child: Text('Supprimer')),
      ],
    );
    if (action != _FoodAction.delete || !mounted) return;

    final repository = ref.read(foodRepositoryProvider);
    await repository.archive(food.id);
    if (!mounted) return;
    showUndoSnackBar(
      context,
      message: 'Aliment supprimé',
      onUndo: () => repository.restore(food.id),
    );
  }

  @override
  Widget build(BuildContext context) {
    final foods = ref.watch(_foodsProvider(_searchController.text));

    return Scaffold(
      appBar: AppBar(title: const Text('Aliments')),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: TextField(
              controller: _searchController,
              decoration: const InputDecoration(
                labelText: 'Rechercher',
                prefixIcon: Icon(Icons.search),
              ),
              onChanged: (_) => setState(() {}),
            ),
          ),
          Expanded(
            child: foods.when(
              skipLoadingOnReload: true,
              data: (items) => items.isEmpty
                  ? const Center(child: Text('Aucun aliment pour le moment.'))
                  : ListView(
                      children: [
                        for (final food in items)
                          GestureDetector(
                            onLongPressStart: (details) =>
                                _showFoodMenu(food, details.globalPosition),
                            child: ListTile(
                              title: Text(food.name),
                              subtitle: Text(food.portionLabel),
                              trailing: Text(
                                '${formatNumber(food.kcal)} kcal',
                                style: Theme.of(context).textTheme.titleMedium,
                              ),
                              onTap: () => context.push(
                                '/nutrition/aliments/${food.id}/modifier',
                              ),
                            ),
                          ),
                      ],
                    ),
              loading: () => const Center(child: CircularProgressIndicator()),
              error: (error, stack) => Center(child: Text('$error')),
            ),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () => context.push('/nutrition/aliments/nouveau'),
        child: const Icon(Icons.add),
      ),
    );
  }
}

final _foodsProvider = StreamProvider.autoDispose.family<List<Food>, String>(
  (ref, search) => ref.watch(foodRepositoryProvider).watchFoods(search: search),
);
