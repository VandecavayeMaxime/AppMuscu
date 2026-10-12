import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/utils/weight_format.dart';
import '../../settings/data/settings_repository.dart';
import '../data/food_log_repository.dart';
import '../domain/food_quantity.dart';
import '../domain/meal_label.dart';
import '../domain/nutrition_totals.dart';
import 'summary_card.dart';

/// Page d'un seul repas (D55) : son total et ses macros, puis ses aliments.
/// [mealLabel] `null` = la section « Autre ».
class MealDetailScreen extends ConsumerWidget {
  const MealDetailScreen({super.key, required this.day, this.mealLabel});

  final DateTime day;
  final MealLabel? mealLabel;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final entries = ref.watch(
      _mealEntriesProvider((day: day, mealLabel: mealLabel)),
    );

    return Scaffold(
      appBar: AppBar(title: Text(mealLabel?.label ?? 'Autre')),
      body: entries.when(
        skipLoadingOnReload: true,
        data: (items) => ListView(
          children: [
            _MealSummary(items: items),
            if (items.isEmpty)
              const Padding(
                padding: EdgeInsets.all(24),
                child: Center(child: Text('Aucun aliment dans ce repas.')),
              ),
            for (final item in items)
              ListTile(
                title: Text(item.food.name),
                subtitle: Text(
                  formatFoodQuantity(item.food, item.entry.quantity),
                ),
                trailing: Text(
                  '${formatNumber(totalsOf(item.food, item.entry.quantity).kcal)} kcal',
                ),
              ),
          ],
        ),
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, stack) => Center(child: Text('$error')),
      ),
    );
  }
}

class _MealSummary extends ConsumerWidget {
  const _MealSummary({required this.items});

  final List<FoodEntryWithFood> items;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final goal =
        ref.watch(dailyCalorieGoalProvider).value ??
        SettingsRepository.fallbackDailyCalorieGoal;
    final carbsGoal =
        ref.watch(carbsGoalProvider).value ??
        SettingsRepository.fallbackCarbsGoal;
    final proteinGoal =
        ref.watch(proteinGoalProvider).value ??
        SettingsRepository.fallbackProteinGoal;
    final fatGoal =
        ref.watch(fatGoalProvider).value ?? SettingsRepository.fallbackFatGoal;
    final totals = sumTotals([
      for (final item in items) (item.food, item.entry.quantity),
    ]);
    final share = goal <= 0 ? 0.0 : totals.kcal / goal;

    return NutritionSummaryCard(
      totals: totals,
      carbsGoal: carbsGoal,
      proteinGoal: proteinGoal,
      fatGoal: fatGoal,
      leftLabel: 'Objectif du jour',
      leftValue: formatNumber(goal.toDouble()),
      ringValue: formatNumber(totals.kcal),
      ringCaption: 'Ce repas',
      ringUsed: share,
      rightLabel: 'Part du jour',
      rightValue: '${(share * 100).round()} %',
    );
  }
}

/// Les aliments d'un repas pour un jour (D55) : le même flux que l'onglet,
/// filtré sur le repas.
final _mealEntriesProvider = StreamProvider.autoDispose
    .family<List<FoodEntryWithFood>, ({DateTime day, MealLabel? mealLabel})>(
      (ref, key) => ref
          .watch(foodLogRepositoryProvider)
          .watchDay(key.day)
          .map(
            (all) => [
              for (final item in all)
                if (item.entry.mealLabel == key.mealLabel?.name) item,
            ],
          ),
    );
