import 'package:clock/clock.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/utils/date_format.dart';
import '../../../core/utils/weight_format.dart';
import '../../../core/widgets/settings_button.dart';
import '../../../core/widgets/undo_snack_bar.dart';
import '../../activity/domain/activity_summary.dart';
import '../../activity/presentation/activity_providers.dart';
import '../../settings/data/settings_repository.dart';
import '../data/food_log_repository.dart';
import '../domain/food_quantity.dart';
import '../domain/meal_label.dart';
import '../domain/nutrition_totals.dart';
import 'quantity_dialog.dart';
import 'summary_card.dart';

enum _EntryAction { delete }

/// Les repas d'un jour donné (D50) : une requête par jour affiché ou
/// prévisualisé (jour courant, précédent, suivant pendant un glissement).
final _dayEntriesProvider = StreamProvider.autoDispose
    .family<List<FoodEntryWithFood>, DateTime>(
      (ref, day) => ref.watch(foodLogRepositoryProvider).watchDay(day),
    );

/// Une icône par repas, purement décorative (D48).
IconData _iconOf(MealLabel meal) => switch (meal) {
  MealLabel.breakfast => Icons.free_breakfast,
  MealLabel.lunch => Icons.lunch_dining,
  MealLabel.snack => Icons.cookie,
  MealLabel.dinner => Icons.ramen_dining,
};

/// Onglet « Nutrition » (D46) : un résumé du jour (mangé, restant, macros,
/// brûlées, D48 — comme Yazio) puis le journal, groupé par repas (NU-03).
class NutritionTab extends ConsumerStatefulWidget {
  const NutritionTab({super.key});

  @override
  ConsumerState<NutritionTab> createState() => _NutritionTabState();
}

class _NutritionTabState extends ConsumerState<NutritionTab>
    with SingleTickerProviderStateMixin {
  late DateTime _day;

  /// Repas dont la liste d'aliments est repliée (titre du repas, ou
  /// `'Autre'`) : tous dépliés par défaut.
  final _collapsed = <String>{};

  /// Décalage horizontal (en pixels) du résumé pendant un glissement (comme
  /// la silhouette de l'onglet Muscles, SA-04) : suit le doigt dès le
  /// premier geste, puis s'anime jusqu'à 0 (on reste sur le jour) ou ± la
  /// largeur (on change de jour).
  double _dragExtent = 0;

  late final AnimationController _dragController = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 220),
  );

  @override
  void initState() {
    super.initState();
    _day = _today;
  }

  @override
  void dispose() {
    _dragController.dispose();
    super.dispose();
  }

  void _openMeal(MealLabel? meal) => context.push(
    '/nutrition/journal/repas',
    extra: (day: _day, mealLabel: meal),
  );

  void _toggleCollapsed(String title) => setState(() {
    if (!_collapsed.remove(title)) _collapsed.add(title);
  });

  DateTime get _today {
    final now = clock.now();
    return DateTime(now.year, now.month, now.day);
  }

  void _changeDay(int deltaDays) => setState(() {
    _day = _day.add(Duration(days: deltaDays));
    _collapsed.clear();
  });

  void _goToToday() => setState(() {
    _day = _today;
    _collapsed.clear();
  });

  /// Suit le doigt dès le début du geste (pas seulement une fois relâché) :
  /// vers la droite pour prévisualiser le jour précédent, vers la gauche
  /// pour le suivant — y compris dans le futur (D51).
  void _onDragUpdate(DragUpdateDetails details) =>
      setState(() => _dragExtent += details.delta.dx);

  Future<void> _onDragEnd(DragEndDetails details, double width) async {
    final velocity = details.primaryVelocity ?? 0;
    final threshold = width / 3;
    var dayDelta = 0;
    if (_dragExtent > threshold || velocity > 700) {
      dayDelta = -1;
    } else if (_dragExtent < -threshold || velocity < -700) {
      dayDelta = 1;
    }
    final target = dayDelta == 0 ? 0.0 : width * -dayDelta;
    await _animateDragTo(target);
    if (dayDelta != 0) _changeDay(dayDelta);
    setState(() => _dragExtent = 0);
  }

  /// Termine le geste par une petite animation, que le jour change ou que le
  /// résumé revienne simplement à sa place.
  Future<void> _animateDragTo(double target) async {
    final tween = Tween<double>(begin: _dragExtent, end: target);
    _dragController.value = 0;
    void listener() =>
        setState(() => _dragExtent = tween.evaluate(_dragController));
    _dragController.addListener(listener);
    try {
      await _dragController.forward();
    } finally {
      _dragController.removeListener(listener);
    }
  }

  /// Les calories actives brûlées un jour donné (D36), ou `null` si l'onglet
  /// Activité n'a rien pour ce jour (pas encore chargé, permission refusée,
  /// ou simplement aucune donnée).
  ActivitySummary? _summaryOf(List<ActivitySummary>? summaries, DateTime day) {
    if (summaries == null) return null;
    for (final summary in summaries) {
      if (summary.date == day) return summary;
    }
    return null;
  }

  void _addTo(MealLabel? meal) => context.push(
    '/nutrition/journal/ajouter',
    extra: (day: _day, mealLabel: meal),
  );

  /// Touche un aliment du journal : seule sa quantité se modifie (D49).
  Future<void> _editQuantity(FoodEntryWithFood item) async {
    final quantity = await showQuantityDialog(
      context,
      food: item.food,
      initialQuantity: item.entry.quantity,
    );
    if (quantity != null) {
      await ref
          .read(foodLogRepositoryProvider)
          .updateEntry(
            item.entry.id,
            quantity: quantity,
            mealLabel: item.entry.mealLabel,
          );
    }
  }

  /// Appui long sur un aliment (D49, comme une séance, SA-03) : propose de
  /// le supprimer, avec une façon de revenir en arrière.
  Future<void> _showEntryMenu(FoodEntryWithFood item, Offset position) async {
    final overlay =
        Overlay.of(context).context.findRenderObject()! as RenderBox;
    final action = await showMenu<_EntryAction>(
      context: context,
      position: RelativeRect.fromRect(
        position & Size.zero,
        Offset.zero & overlay.size,
      ),
      items: const [
        PopupMenuItem(value: _EntryAction.delete, child: Text('Supprimer')),
      ],
    );
    if (action != _EntryAction.delete || !mounted) return;

    final repository = ref.read(foodLogRepositoryProvider);
    await repository.deleteEntry(item.entry.id);
    if (!mounted) return;
    showUndoSnackBar(
      context,
      message: 'Aliment supprimé',
      onUndo: () => repository.addEntry(
        foodId: item.food.id,
        day: item.entry.day,
        quantity: item.entry.quantity,
        mealLabel: item.entry.mealLabel,
      ),
    );
  }

  /// Le résumé du jour [day], à partir de ses propres repas (D50) : sert
  /// aussi bien au jour affiché qu'aux jours voisins prévisualisés pendant
  /// un glissement.
  Widget _summaryCardFor(
    DateTime day, {
    required int goal,
    required int carbsGoal,
    required int proteinGoal,
    required int fatGoal,
    required List<ActivitySummary>? activity,
  }) {
    final items = ref.watch(_dayEntriesProvider(day)).value ?? const [];
    final totals = sumTotals([
      for (final item in items) (item.food, item.entry.quantity),
    ]);
    final burnedKcal = _summaryOf(activity, day)?.activeCalories;
    final balance = dailyBalance(
      consumedKcal: totals.kcal,
      burnedKcal: burnedKcal,
      goalKcal: goal.toDouble(),
    );
    return NutritionSummaryCard(
      totals: totals,
      carbsGoal: carbsGoal,
      proteinGoal: proteinGoal,
      fatGoal: fatGoal,
      leftLabel: 'Mangées',
      leftValue: formatNumber(totals.kcal),
      ringValue: formatNumber(balance.remaining),
      ringCaption: 'Restantes',
      ringUsed: goal <= 0 ? 0 : (goal - balance.remaining) / goal,
      rightLabel: 'Brûlées',
      rightValue: formatNumber(burnedKcal ?? 0),
    );
  }

  @override
  Widget build(BuildContext context) {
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
    final activity = ref.watch(activityHistoryProvider).value;
    final isToday = _day == _today;
    final previousDay = _day.subtract(const Duration(days: 1));
    final nextDay = _day.add(const Duration(days: 1));

    return Scaffold(
      appBar: AppBar(
        title: const Text('Nutrition'),
        actions: const [SettingsButton()],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: Column(
              children: [
                Text(
                  isToday ? "Aujourd'hui" : formatFullDate(_day),
                  style: Theme.of(context).textTheme.headlineSmall,
                ),
                if (!isToday)
                  TextButton(
                    onPressed: _goToToday,
                    child: const Text("Revenir à aujourd'hui"),
                  ),
              ],
            ),
          ),
          // Glisser ici change de jour (comme les semaines de la carte des
          // muscles, SA-04) : le résumé suit le doigt dès le début du geste.
          LayoutBuilder(
            builder: (context, constraints) {
              final width = constraints.maxWidth;
              return GestureDetector(
                onHorizontalDragUpdate: _onDragUpdate,
                onHorizontalDragEnd: (details) => _onDragEnd(details, width),
                child: ClipRect(
                  child: Stack(
                    children: [
                      Transform.translate(
                        offset: Offset(_dragExtent - width, 0),
                        child: SizedBox(
                          width: width,
                          child: _summaryCardFor(
                            previousDay,
                            goal: goal,
                            carbsGoal: carbsGoal,
                            proteinGoal: proteinGoal,
                            fatGoal: fatGoal,
                            activity: activity,
                          ),
                        ),
                      ),
                      Transform.translate(
                        offset: Offset(_dragExtent, 0),
                        child: SizedBox(
                          key: const ValueKey('current-day-summary'),
                          width: width,
                          child: _summaryCardFor(
                            _day,
                            goal: goal,
                            carbsGoal: carbsGoal,
                            proteinGoal: proteinGoal,
                            fatGoal: fatGoal,
                            activity: activity,
                          ),
                        ),
                      ),
                      Transform.translate(
                        offset: Offset(_dragExtent + width, 0),
                        child: SizedBox(
                          width: width,
                          child: _summaryCardFor(
                            nextDay,
                            goal: goal,
                            carbsGoal: carbsGoal,
                            proteinGoal: proteinGoal,
                            fatGoal: fatGoal,
                            activity: activity,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
          Expanded(
            child: ref
                .watch(_dayEntriesProvider(_day))
                .when(
                  skipLoadingOnReload: true,
                  loading: () =>
                      const Center(child: CircularProgressIndicator()),
                  error: (error, _) => Center(child: Text('$error')),
                  data: (items) {
                    final byMeal = <MealLabel?, List<FoodEntryWithFood>>{};
                    for (final item in items) {
                      final meal = MealLabel.fromName(item.entry.mealLabel);
                      byMeal.putIfAbsent(meal, () => []).add(item);
                    }

                    return ListView(
                      children: [
                        Padding(
                          padding: const EdgeInsets.fromLTRB(16, 24, 16, 8),
                          child: Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Text(
                                'Alimentation',
                                style: Theme.of(context).textTheme.titleSmall
                                    ?.copyWith(
                                      color: Theme.of(context)
                                          .colorScheme
                                          .primary,
                                    ),
                              ),
                              TextButton(
                                onPressed: () =>
                                    context.push('/nutrition/aliments'),
                                child: const Text('Plus'),
                              ),
                            ],
                          ),
                        ),
                        for (final meal in MealLabel.values)
                          _MealCard(
                            title: meal.label,
                            icon: _iconOf(meal),
                            entries: byMeal[meal] ?? const [],
                            collapsed: _collapsed.contains(meal.label),
                            onToggleCollapsed: () =>
                                _toggleCollapsed(meal.label),
                            onOpen: () => _openMeal(meal),
                            onAdd: () => _addTo(meal),
                            onTapEntry: _editQuantity,
                            onLongPressEntry: _showEntryMenu,
                          ),
                        if (byMeal[null] case final others?
                            when others.isNotEmpty)
                          _MealCard(
                            title: 'Autre',
                            icon: Icons.restaurant,
                            entries: others,
                            collapsed: _collapsed.contains('Autre'),
                            onToggleCollapsed: () => _toggleCollapsed('Autre'),
                            onOpen: () => _openMeal(null),
                            onAdd: () => _addTo(null),
                            onTapEntry: _editQuantity,
                            onLongPressEntry: _showEntryMenu,
                          ),
                      ],
                    );
                  },
                ),
          ),
        ],
      ),
    );
  }
}

/// Résumé du jour (D48, comme Yazio) : mangé, restant (dans un anneau) et
/// brûlées en avant, macros (avec leur objectif, ST-06) en dessous.
/// Un repas (Petit-déjeuner, Déjeuner…) de la section « Alimentation »
/// (D48) : son total, ses aliments, et un bouton pour y ajouter un aliment.
class _MealCard extends StatelessWidget {
  const _MealCard({
    required this.title,
    required this.icon,
    required this.entries,
    required this.collapsed,
    required this.onToggleCollapsed,
    required this.onOpen,
    required this.onAdd,
    required this.onTapEntry,
    required this.onLongPressEntry,
  });

  final String title;
  final IconData icon;
  final List<FoodEntryWithFood> entries;

  /// Replié = la liste d'aliments ci-dessous est cachée (touché le repas la
  /// déplie à nouveau).
  final bool collapsed;
  final VoidCallback onToggleCollapsed;
  final VoidCallback onOpen;
  final VoidCallback onAdd;
  final ValueChanged<FoodEntryWithFood> onTapEntry;
  final void Function(FoodEntryWithFood item, Offset position) onLongPressEntry;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final kcal = sumTotals([
      for (final item in entries) (item.food, item.entry.quantity),
    ]).kcal;

    return Card(
      margin: const EdgeInsets.fromLTRB(16, 0, 16, 12),
      child: Column(
        children: [
          ListTile(
            onTap: onOpen,
            leading: CircleAvatar(
              backgroundColor: theme.colorScheme.secondaryContainer,
              foregroundColor: theme.colorScheme.onSecondaryContainer,
              child: Icon(icon),
            ),
            title: Text(title),
            subtitle: entries.isEmpty
                ? null
                : Text('${formatNumber(kcal)} kcal'),
            trailing: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                IconButton(
                  onPressed: onToggleCollapsed,
                  icon: Icon(collapsed ? Icons.expand_more : Icons.expand_less),
                ),
                IconButton.filled(
                  onPressed: onAdd,
                  icon: const Icon(Icons.add),
                ),
              ],
            ),
          ),
          if (!collapsed)
            for (final item in entries)
              GestureDetector(
                onLongPressStart: (details) =>
                    onLongPressEntry(item, details.globalPosition),
                child: _EntryTile(item: item, onTap: () => onTapEntry(item)),
              ),
        ],
      ),
    );
  }
}

/// Ligne d'un aliment du journal : nom, quantité et calories.
class _EntryTile extends StatelessWidget {
  const _EntryTile({required this.item, this.onTap});

  final FoodEntryWithFood item;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return ListTile(
      title: Text(item.food.name),
      subtitle: Text(formatFoodQuantity(item.food, item.entry.quantity)),
      trailing: Text(
        '${formatNumber(totalsOf(item.food, item.entry.quantity).kcal)} kcal',
      ),
      onTap: onTap,
    );
  }
}
