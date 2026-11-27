import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/database/app_database.dart';
import '../../../core/database/seed/exercise_media.dart';
import '../../../core/utils/duration_format.dart';
import '../../../core/widgets/empty_state.dart';
import '../../../core/widgets/section_title.dart';
import '../../../l10n/generated/app_localizations.dart';
import '../../stats/presentation/exercise_stats_tab.dart';
import '../../workout/data/workout_repository.dart';
import '../../workout/domain/best_set.dart';
import '../../workout/domain/set_numbering.dart';
import '../../workout/presentation/set_format.dart';
import '../data/exercise_repository.dart';
import '../domain/exercise_enums.dart';
import 'exercise_enum_labels.dart';
import 'exercise_media_view.dart';
import 'exercise_muscles_view.dart';
import 'exercise_providers.dart';
import 'exercise_note.dart';

/// Temps de repos proposés en secondes ; 0 = minuteur désactivé (RT-01).
const _restChoices = [0, 30, 45, 60, 90, 120, 150, 180, 240, 300];

/// Fiche d'un exercice : onglets « À propos », « Historique » et
/// « Statistiques » (EX-07). Pour une famille, les puces des variantes
/// changent l'exercice affiché dans la même page (D77).
class ExerciseDetailScreen extends ConsumerStatefulWidget {
  const ExerciseDetailScreen({
    super.key,
    required this.exerciseId,
    this.allowEditing = true,
  });

  final String exerciseId;

  /// `false` quand la fiche est ouverte depuis une séance (WO-22) : pas de
  /// menu Modifier / Supprimer, pour ne pas quitter la séance par erreur.
  final bool allowEditing;

  @override
  ConsumerState<ExerciseDetailScreen> createState() =>
      _ExerciseDetailScreenState();
}

class _ExerciseDetailScreenState extends ConsumerState<ExerciseDetailScreen> {
  /// Exercice affiché : celui de la route, puis la variante choisie.
  late String _id = widget.exerciseId;

  /// Passe à la variante [id] dans la même page, sans changer de route :
  /// l'onglet affiché reste le même. Ses données (fiche, historique) sont
  /// lues avant de l'afficher, pour ne pas faire clignoter la page.
  Future<void> _showVariant(String id) async {
    if (id == _id) return;
    final providers = [exerciseProvider(id), exerciseHistoryProvider(id)];
    // Écoutés le temps de la lecture : sinon (`.autoDispose`), ils seraient
    // libérés aussitôt lus, et relus une fois affichés.
    final subscriptions = [
      for (final provider in providers) ref.listenManual(provider, (_, _) {}),
    ];
    try {
      await ref.read(exerciseProvider(id).future);
      await ref.read(exerciseHistoryProvider(id).future);
      if (mounted) setState(() => _id = id);
    } finally {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        for (final subscription in subscriptions) {
          subscription.close();
        }
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return ref
        .watch(exerciseProvider(_id))
        .when(
          skipLoadingOnReload: true,
          data: (exercise) => exercise == null
              ? Scaffold(
                  appBar: AppBar(),
                  body: EmptyState(
                    icon: Icons.error_outline,
                    title: l10n.exerciseNotFoundTitle,
                  ),
                )
              : _ExerciseDetail(
                  exercise,
                  allowEditing: widget.allowEditing,
                  onShowVariant: _showVariant,
                ),
          loading: () =>
              const Scaffold(body: Center(child: CircularProgressIndicator())),
          error: (error, _) => Scaffold(
            appBar: AppBar(),
            body: EmptyState(
              icon: Icons.error_outline,
              title: l10n.genericErrorTitle,
              message: '$error',
            ),
          ),
        );
  }
}

enum _MenuAction { edit, delete }

class _ExerciseDetail extends ConsumerWidget {
  const _ExerciseDetail(
    this.exercise, {
    required this.allowEditing,
    required this.onShowVariant,
  });

  /// Affiche une autre variante de la famille dans la même page.
  final ValueChanged<String> onShowVariant;

  final Exercise exercise;
  final bool allowEditing;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context)!;
    final familyId = exercise.familyId;
    final familyName = ref.watch(familyNamesProvider)[familyId];
    final tabBar = TabBar(
      tabs: [
        Tab(text: l10n.aboutTab),
        Tab(text: l10n.historyTab),
        Tab(text: l10n.statsTab),
      ],
    );
    return DefaultTabController(
      length: 3,
      child: Scaffold(
        appBar: AppBar(
          // Variante d'une famille (D77) : le nom de la famille en titre, la
          // variante se choisit juste dessous.
          title: Text(familyName ?? exercise.name),
          actions: [
            // Modifier / supprimer : exercices perso uniquement (EX-05).
            if (exercise.isCustom && allowEditing)
              PopupMenuButton<_MenuAction>(
                tooltip: l10n.moreOptionsTooltip,
                onSelected: (action) {
                  switch (action) {
                    case _MenuAction.edit:
                      context.go('/exercices/${exercise.id}/modifier');
                    case _MenuAction.delete:
                      _confirmDelete(context, ref);
                  }
                },
                itemBuilder: (context) => [
                  PopupMenuItem(
                    value: _MenuAction.edit,
                    child: Text(l10n.editAction),
                  ),
                  PopupMenuItem(
                    value: _MenuAction.delete,
                    child: Text(l10n.deleteAction),
                  ),
                ],
              ),
          ],
          // Rangée des variantes : pour une famille, et pour un exercice seul
          // dans l'onglet Exercices (sa puce « + » lui ajoute une variante).
          bottom: (familyId == null || familyName == null) && !allowEditing
              ? tabBar
              : PreferredSize(
                  preferredSize: Size.fromHeight(
                    _VariantChips.height + tabBar.preferredSize.height,
                  ),
                  child: Column(
                    children: [
                      _VariantChips(
                        familyId: familyName == null ? null : familyId,
                        current: exercise,
                        allowAdding: allowEditing,
                        onShowVariant: onShowVariant,
                      ),
                      tabBar,
                    ],
                  ),
                ),
        ),
        body: TabBarView(
          children: [
            _AboutTab(exercise),
            _HistoryTab(exercise),
            ExerciseStatsTab(exercise),
          ],
        ),
      ),
    );
  }

  Future<void> _confirmDelete(BuildContext context, WidgetRef ref) async {
    final l10n = AppLocalizations.of(context)!;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(l10n.deleteExerciseTitle(exercise.name)),
        content: Text(l10n.deleteExerciseMessage),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: Text(l10n.cancelAction),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(l10n.deleteAction),
          ),
        ],
      ),
    );
    if (confirmed != true || !context.mounted) return;

    await ref.read(exerciseRepositoryProvider).archiveCustom(exercise.id);
    if (context.mounted) context.go('/exercices');
  }
}

/// Les variantes de la famille (D77), une puce chacune : en toucher une
/// affiche sa fiche à la place (même écran, autre exercice). Un exercice seul
/// a sa propre puce (son matériel). La puce « + » ajoute une variante (D71).
class _VariantChips extends ConsumerWidget {
  const _VariantChips({
    required this.familyId,
    required this.current,
    required this.allowAdding,
    required this.onShowVariant,
  });

  static const height = 52.0;

  /// `null` pour un exercice seul.
  final String? familyId;
  final Exercise current;
  final bool allowAdding;
  final ValueChanged<String> onShowVariant;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final familyId = this.familyId;
    final variants = familyId == null
        ? [current]
        : ref.watch(familyVariantsProvider(familyId)).value ?? [current];
    return SizedBox(
      height: height,
      child: ListView(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
        children: [
          for (final variant in variants)
            Padding(
              padding: const EdgeInsets.only(right: 8),
              child: ChoiceChip(
                label: Text(variant.variantChipLabel(context)),
                selected: variant.id == current.id,
                onSelected: (_) => onShowVariant(variant.id),
              ),
            ),
          if (allowAdding)
            ActionChip(
              label: const Icon(Icons.add, size: 18),
              tooltip: AppLocalizations.of(context)!.addVariantTooltip,
              onPressed: () async {
                final id = await context.push<String>(
                  '/exercices/${current.id}/variante',
                );
                // La nouvelle variante s'affiche à la place.
                if (id != null) onShowVariant(id);
              },
            ),
        ],
      ),
    );
  }
}

// ─── Onglet « À propos » ─────────────────────────────────────────────────────

class _AboutTab extends ConsumerWidget {
  const _AboutTab(this.exercise);

  final Exercise exercise;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = Theme.of(context);
    final l10n = AppLocalizations.of(context)!;
    final instructions = exercise.instructions ?? '';

    return ListView(
      padding: const EdgeInsets.symmetric(vertical: 16),
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: ExerciseMediaView(
            exerciseMediaFor(exercise.id),
            photoPath: exercise.photoPath,
          ),
        ),
        const SizedBox(height: 8),
        // Muscles pondérés (D76) : silhouettes coloriées selon
        // l'implication, puis la liste avec les pourcentages.
        SectionTitle(l10n.musclesSectionTitle),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: ExerciseMusclesView(exercise.muscleWeights),
        ),
        const SizedBox(height: 8),
        ListTile(
          title: Text(l10n.equipmentFieldLabel),
          trailing: Text(exercise.equipment.label(context)),
        ),
        // Note personnelle, modifiable même pour un exercice intégré, et
        // même depuis une séance (EX-11).
        SectionTitle(l10n.noteSectionTitle),
        ListTile(
          title: Text(
            exercise.note ?? l10n.noNote,
            style: exercise.note == null
                ? theme.textTheme.bodyMedium?.copyWith(
                    color: theme.colorScheme.onSurfaceVariant,
                  )
                : null,
          ),
          trailing: const Icon(Icons.edit_outlined),
          onTap: () => editExerciseNote(context, ref, exercise),
        ),
        SectionTitle(l10n.instructionsSectionTitle),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: Text(
            instructions.isEmpty ? l10n.noInstructions : instructions,
            style: theme.textTheme.bodyMedium?.copyWith(height: 1.5),
          ),
        ),
        SectionTitle(l10n.preferencesSectionTitle),
        if (exercise.trackingType == TrackingType.weightReps)
          ListTile(
            title: Text(l10n.unitLabel),
            trailing: SegmentedButton<WeightUnit>(
              showSelectedIcon: false,
              segments: [
                for (final unit in WeightUnit.values)
                  ButtonSegment(value: unit, label: Text(unit.label)),
              ],
              selected: {exercise.weightUnit},
              onSelectionChanged: (selection) => _savePreferences(
                ref,
                weightUnit: selection.single,
                defaultRestSeconds: exercise.defaultRestSeconds,
              ),
            ),
          ),
        ListTile(
          title: Text(l10n.restTimerLabel),
          trailing: Text(_restLabel(context, exercise.defaultRestSeconds)),
          onTap: () => _chooseRest(context, ref),
        ),
      ],
    );
  }

  Future<void> _savePreferences(
    WidgetRef ref, {
    required WeightUnit weightUnit,
    required int? defaultRestSeconds,
  }) {
    return ref
        .read(exerciseRepositoryProvider)
        .updatePreferences(
          exercise.id,
          weightUnit: weightUnit,
          defaultRestSeconds: defaultRestSeconds,
        );
  }

  Future<void> _chooseRest(BuildContext context, WidgetRef ref) async {
    // Enveloppé dans un record pour distinguer « Réglage global » (null)
    // de « feuille fermée sans choix » (résultat null).
    final choice = await showModalBottomSheet<({int? seconds})>(
      context: context,
      showDragHandle: true,
      builder: (context) => SafeArea(
        child: ListView(
          shrinkWrap: true,
          children: [
            for (final seconds in <int?>[null, ..._restChoices])
              ListTile(
                title: Text(_restLabel(context, seconds)),
                trailing: seconds == exercise.defaultRestSeconds
                    ? const Icon(Icons.check)
                    : null,
                onTap: () => Navigator.pop(context, (seconds: seconds)),
              ),
          ],
        ),
      ),
    );
    if (choice == null) return;
    await _savePreferences(
      ref,
      weightUnit: exercise.weightUnit,
      defaultRestSeconds: choice.seconds,
    );
  }
}

String _restLabel(BuildContext context, int? seconds) => switch (seconds) {
  null => AppLocalizations.of(context)!.globalSetting,
  0 => AppLocalizations.of(context)!.disabledLabel,
  _ => formatDuration(seconds),
};

// ─── Onglet « Historique » ───────────────────────────────────────────────────

class _HistoryTab extends ConsumerWidget {
  const _HistoryTab(this.exercise);

  final Exercise exercise;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context)!;
    return ref
        .watch(exerciseHistoryProvider(exercise.id))
        .when(
          skipLoadingOnReload: true,
          data: (sessions) => sessions.isEmpty
              ? EmptyState(
                  icon: Icons.history,
                  title: l10n.noHistoryTitle,
                  message: l10n.noHistoryMessage,
                )
              : ListView.separated(
                  padding: const EdgeInsets.all(16),
                  itemCount: sessions.length,
                  separatorBuilder: (context, index) =>
                      const SizedBox(height: 12),
                  itemBuilder: (context, index) => _SessionCard(
                    session: sessions[index],
                    exercise: exercise,
                  ),
                ),
          loading: () => const Center(child: CircularProgressIndicator()),
          error: (error, _) => EmptyState(
            icon: Icons.error_outline,
            title: l10n.historyLoadErrorTitle,
            message: '$error',
          ),
        );
  }
}

/// Un bloc de l'historique : nom de la séance, date, séries (★ = meilleure).
class _SessionCard extends StatelessWidget {
  const _SessionCard({required this.session, required this.exercise});

  final ExerciseSession session;
  final Exercise exercise;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final labels = setLabels([for (final set in session.sets) set.setType]);
    final best = bestSetIndex(session.sets, exercise.trackingType);

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(session.workoutName, style: theme.textTheme.titleMedium),
            Text(
              MaterialLocalizations.of(context).formatFullDate(session.date),
              style: theme.textTheme.bodySmall?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
            ),
            const SizedBox(height: 12),
            for (final (index, set) in session.sets.indexed)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 2),
                child: Row(
                  children: [
                    SizedBox(
                      width: 32,
                      child: Text(
                        labels[index],
                        style: theme.textTheme.labelLarge?.copyWith(
                          color: theme.colorScheme.onSurfaceVariant,
                        ),
                      ),
                    ),
                    Expanded(
                      child: Text(
                        formatSetValue(
                          context,
                          set,
                          exercise.trackingType,
                          exercise.weightUnit,
                        ),
                      ),
                    ),
                    if (index == best)
                      Icon(
                        Icons.star,
                        size: 18,
                        color: theme.colorScheme.primary,
                        semanticLabel: AppLocalizations.of(context)!
                            .bestSetSemanticLabel,
                      ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}
