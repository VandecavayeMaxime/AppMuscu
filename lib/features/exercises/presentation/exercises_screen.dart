import 'dart:io';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/database/app_database.dart';
import '../../../core/database/seed/exercise_media.dart';
import '../../../core/widgets/empty_state.dart';
import '../../../core/widgets/settings_button.dart';
import '../../../l10n/generated/app_localizations.dart';
import '../domain/exercise_enums.dart';
import '../domain/exercise_families.dart';
import 'exercise_enum_labels.dart';
import 'exercise_providers.dart';

/// Onglet « Exercices » : bibliothèque, recherche et filtres (EX-02, EX-03).
///
/// Le même écran sert de sélecteur d'exercices (WO-04), pour la séance et
/// pour les modèles : ainsi, les deux évoluent ensemble.
class ExercisesScreen extends ConsumerStatefulWidget {
  /// L'onglet Exercices : toucher un exercice ouvre sa fiche.
  const ExercisesScreen({super.key}) : pickerOwnerPath = null;

  /// Le sélecteur, ouvert par-dessus l'écran situé à [ownerPath] (séance en
  /// cours ou éditeur de modèle). Toucher une ligne la sélectionne (coche à
  /// gauche, fond teinté) ; un appui long ouvre sa fiche. « Ajouter » renvoie
  /// les identifiants choisis, dans l'ordre de sélection. Un exercice créé
  /// depuis le sélecteur est sélectionné d'office.
  const ExercisesScreen.picker({super.key, required String ownerPath})
    : pickerOwnerPath = ownerPath;

  /// Chemin de l'écran qui a ouvert le sélecteur ; `null` pour l'onglet.
  final String? pickerOwnerPath;

  @override
  ConsumerState<ExercisesScreen> createState() => _ExercisesScreenState();
}

class _ExercisesScreenState extends ConsumerState<ExercisesScreen> {
  late final _searchController = TextEditingController(
    text: ref.read(exerciseFilterProvider(_mode)).search,
  );

  /// Sélection en cours (sélecteur uniquement), dans l'ordre des coches.
  final _selected = <String>[];

  String? get _ownerPath => widget.pickerOwnerPath;
  ExerciseListMode get _mode =>
      _ownerPath == null ? ExerciseListMode.library : ExerciseListMode.picker;

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final filter = ref.watch(exerciseFilterProvider(_mode));
    final filterNotifier = ref.read(exerciseFilterProvider(_mode).notifier);
    final exercises = ref.watch(exerciseListProvider(_mode));
    final usageCounts =
        ref.watch(exerciseUsageCountsProvider).value ?? const {};
    final ownerPath = _ownerPath;

    return Scaffold(
      appBar: ownerPath == null
          ? AppBar(
              title: Text(l10n.exercisesTab),
              actions: const [SettingsButton()],
            )
          : AppBar(
              title: Text(l10n.addExercisesTitle),
              actions: [
                TextButton(
                  onPressed: _selected.isEmpty
                      ? null
                      : () => context.pop(_selected),
                  child: Text(
                    _selected.isEmpty
                        ? l10n.addAction
                        : l10n.addCountAction(_selected.length),
                  ),
                ),
              ],
            ),
      floatingActionButton: FloatingActionButton(
        tooltip: l10n.newExerciseTooltip,
        onPressed: _createExercise,
        child: const Icon(Icons.add),
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 0, 16, 8),
            child: SearchBar(
              controller: _searchController,
              hintText: l10n.searchExercisePlaceholder,
              leading: const Icon(Icons.search),
              trailing: [
                if (filter.search.isNotEmpty)
                  IconButton(
                    tooltip: l10n.clearSearchTooltip,
                    icon: const Icon(Icons.clear),
                    onPressed: () {
                      _searchController.clear();
                      filterNotifier.search('');
                    },
                  ),
              ],
              onChanged: filterNotifier.search,
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 0, 16, 8),
            child: Align(
              alignment: Alignment.centerLeft,
              child: _FilterButton(mode: _mode),
            ),
          ),
          Expanded(
            // Un AsyncValue a trois états : données, chargement, erreur.
            // skipLoadingOnReload : pendant une nouvelle recherche, on garde
            // la liste précédente affichée plutôt qu'un indicateur de chargement.
            child: exercises.when(
              skipLoadingOnReload: true,
              data: (list) => list.isEmpty
                  ? EmptyState(
                      icon: Icons.search_off,
                      title: l10n.noExerciseFoundTitle,
                      message: l10n.noExerciseFoundMessage,
                    )
                  // Barre verticale toujours visible : la bibliothèque est
                  // grande (83 exercices), pour voir où on en est.
                  : Scrollbar(
                      thumbVisibility: true,
                      child: ListView.builder(
                        padding: const EdgeInsets.only(
                          bottom: 88,
                        ), // place du bouton +
                        itemCount: list.length,
                        itemBuilder: (context, index) => switch (list[index]) {
                          ExerciseRow(:final exercise) => _tile(
                            exercise,
                            usageCounts,
                          ),
                          final FamilyRow row => _familyTile(row, usageCounts),
                        },
                      ),
                    ),
              loading: () => const Center(child: CircularProgressIndicator()),
              error: (error, _) => EmptyState(
                icon: Icons.error_outline,
                title: l10n.exercisesLoadErrorTitle,
                message: '$error',
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _tile(Exercise exercise, Map<String, int> usageCounts) {
    final ownerPath = _ownerPath;
    final selected = ownerPath != null && _selected.contains(exercise.id);
    final theme = Theme.of(context);

    // Sélectionné (sélecteur) : coche, à la place de la photo/illustration.
    // Sinon, photo perso (EX-04, EX-05) avant l'illustration intégrée (RepDB).
    final Widget leading;
    if (selected) {
      leading = CircleAvatar(
        backgroundColor: theme.colorScheme.primary,
        child: Icon(Icons.check, color: theme.colorScheme.onPrimary),
      );
    } else {
      final photoPath = exercise.photoPath;
      final imageAsset = exerciseMediaFor(exercise.id)?.imageAsset;
      final backgroundImage = photoPath != null
          ? FileImage(File(photoPath))
          : imageAsset != null
          ? AssetImage(imageAsset) as ImageProvider
          : null;
      leading = CircleAvatar(
        backgroundImage: backgroundImage,
        child: backgroundImage != null
            ? null
            : Text(exercise.name.characters.first.toUpperCase()),
      );
    }

    return ListTile(
      tileColor: selected ? theme.colorScheme.primaryContainer : null,
      leading: leading,
      title: Text(exercise.name),
      subtitle: Text(
        '${exercise.bodyPart.label(context)} · '
        '${exercise.equipment.label(context)}',
      ),
      // Nombre de fois fait (EX-02, WO-04) : dans la bibliothèque comme dans
      // le sélecteur, là où était la case à cocher. Rien n'est affiché pour
      // un exercice jamais fait, plutôt qu'un zéro.
      trailing: switch (usageCounts[exercise.id]) {
        null => null,
        final count => Text('$count', style: theme.textTheme.bodyLarge),
      },
      onTap: () => ownerPath == null
          ? context.go('/exercices/${exercise.id}')
          : _toggleSelection(exercise.id),
      onLongPress: ownerPath == null
          ? null
          : () => context.push('$ownerPath/exercice/${exercise.id}'),
    );
  }

  /// Une famille (D69) : son nom, ses variantes en sous-titre. Dans
  /// l'onglet, la toucher ouvre la fiche de sa variante la plus faite (la
  /// principale si aucune) ; dans le sélecteur, une feuille propose de cocher
  /// les variantes.
  Widget _familyTile(FamilyRow row, Map<String, int> usageCounts) {
    final ownerPath = _ownerPath;
    final theme = Theme.of(context);
    final picked = [
      for (final v in row.variants)
        if (_selected.contains(v.id)) v,
    ];
    final first = row.variants.first;
    final Widget leading;
    if (picked.isNotEmpty) {
      leading = CircleAvatar(
        backgroundColor: theme.colorScheme.primary,
        child: Icon(Icons.check, color: theme.colorScheme.onPrimary),
      );
    } else {
      final imageAsset = row.variants
          .map((v) => exerciseMediaFor(v.id)?.imageAsset)
          .nonNulls
          .firstOrNull;
      leading = CircleAvatar(
        backgroundImage: imageAsset == null ? null : AssetImage(imageAsset),
        child: imageAsset != null
            ? null
            : Text(row.family.name.characters.first.toUpperCase()),
      );
    }
    final used = row.variants.fold<int>(
      0,
      (sum, v) => sum + (usageCounts[v.id] ?? 0),
    );
    String labels(Iterable<Exercise> variants) =>
        variants.map((v) => v.variantLabel ?? v.name).join(', ');
    return ListTile(
      tileColor: picked.isNotEmpty ? theme.colorScheme.primaryContainer : null,
      leading: leading,
      title: Text(row.family.name),
      subtitle: Text(
        '${first.bodyPart.label(context)} · '
        '${labels(picked.isNotEmpty ? picked : row.variants)}',
        maxLines: 1,
        overflow: TextOverflow.ellipsis,
      ),
      // Comme un exercice seul : rien pour une famille jamais faite. Pas de
      // flèche : le sous-titre liste déjà les variantes (demandé).
      trailing: used == 0
          ? null
          : Text('$used', style: theme.textTheme.bodyLarge),
      onTap: () {
        if (ownerPath == null) {
          final mostUsed = row.variants.reduce(
            (a, b) =>
                (usageCounts[b.id] ?? 0) > (usageCounts[a.id] ?? 0) ? b : a,
          );
          context.go('/exercices/${mostUsed.id}');
        } else {
          _pickVariants(row);
        }
      },
      // Sélecteur : un appui long ouvre la fiche de la variante principale,
      // dont les puces mènent aux autres (comme pour un exercice seul).
      onLongPress: ownerPath == null
          ? null
          : () => context.push('$ownerPath/exercice/${first.id}'),
    );
  }

  /// Sélecteur : coche une ou plusieurs variantes d'une famille.
  Future<void> _pickVariants(FamilyRow row) => showModalBottomSheet<void>(
    context: context,
    showDragHandle: true,
    builder: (context) => StatefulBuilder(
      // La feuille a sa propre construction : on la redessine aussi quand
      // une case change.
      builder: (context, setSheetState) => SafeArea(
        child: ListView(
          shrinkWrap: true,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 0, 16, 8),
              child: Text(
                row.family.name,
                style: Theme.of(context).textTheme.titleMedium,
              ),
            ),
            for (final variant in row.variants)
              CheckboxListTile(
                title: Text(variant.variantLabel ?? variant.name),
                value: _selected.contains(variant.id),
                onChanged: (_) {
                  _toggleSelection(variant.id);
                  setSheetState(() {});
                },
              ),
          ],
        ),
      ),
    ),
  );

  void _toggleSelection(String id) => setState(() {
    _selected.contains(id) ? _selected.remove(id) : _selected.add(id);
  });

  Future<void> _createExercise() async {
    final ownerPath = _ownerPath;
    if (ownerPath == null) {
      final id = await context.push<String>('/exercices/nouveau');
      if (id != null && mounted) _makeVisible();
      return;
    }
    final id = await context.push<String>('$ownerPath/nouvel-exercice');
    if (id != null && mounted) {
      _makeVisible();
      setState(() => _selected.add(id));
    }
  }

  /// Après une création, efface recherche et filtres (EX-02, EX-03) : sinon
  /// le nouvel exercice reste invisible s'ils ne lui correspondent pas, sans
  /// que ce soit évident pourquoi (signalé par l'utilisateur).
  void _makeVisible() {
    _searchController.clear();
    final notifier = ref.read(exerciseFilterProvider(_mode).notifier);
    notifier.search('');
    notifier.clearFilters();
  }
}

/// Un seul bouton pour les deux filtres (groupe musculaire, équipement),
/// plutôt qu'une puce par catégorie : ouvre une feuille avec les deux à la
/// fois, comme Strong. Son compte de filtres actifs se coche; une croix les
/// retire tous.
class _FilterButton extends ConsumerWidget {
  const _FilterButton({required this.mode});

  final ExerciseListMode mode;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context)!;
    final filter = ref.watch(exerciseFilterProvider(mode));
    final count = filter.bodyParts.length + filter.equipment.length;
    if (count == 0) {
      return ActionChip(
        avatar: const Icon(Icons.filter_list),
        label: Text(l10n.filtersLabel),
        onPressed: () => _openFilters(context),
      );
    }
    return InputChip(
      avatar: const Icon(Icons.filter_list),
      label: Text(l10n.filtersCountLabel(count)),
      selected: true,
      onPressed: () => _openFilters(context),
      onDeleted: () =>
          ref.read(exerciseFilterProvider(mode).notifier).clearFilters(),
      deleteButtonTooltipMessage: l10n.clearAllFiltersTooltip,
    );
  }

  void _openFilters(BuildContext context) => showModalBottomSheet<void>(
    context: context,
    showDragHandle: true,
    builder: (context) => _FilterSheet(mode: mode),
  );
}

/// Les deux catégories de filtres l'une sous l'autre, chacune en puces à
/// cocher (plusieurs valeurs possibles à la fois, comme Strong) plutôt
/// qu'une liste à choix unique.
class _FilterSheet extends ConsumerWidget {
  const _FilterSheet({required this.mode});

  final ExerciseListMode mode;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context)!;
    final filter = ref.watch(exerciseFilterProvider(mode));
    final notifier = ref.read(exerciseFilterProvider(mode).notifier);
    final theme = Theme.of(context);
    final hasFilters =
        filter.bodyParts.isNotEmpty || filter.equipment.isNotEmpty;

    // Compact (densité, espacements et puces réduits) pour que tout tienne
    // sans défiler, même avec les 19 groupes musculaires et les 8
    // équipements : l'idéal est de tout voir d'un coup.
    Widget section(String title, List<Widget> chips) => Padding(
      padding: const EdgeInsets.only(bottom: 4),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: theme.textTheme.labelLarge),
          const SizedBox(height: 4),
          Wrap(spacing: 4, runSpacing: 4, children: chips),
        ],
      ),
    );

    return SafeArea(
      child: ListView(
        shrinkWrap: true,
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 8),
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(l10n.filtersLabel, style: theme.textTheme.titleMedium),
              TextButton(
                onPressed: hasFilters ? notifier.clearFilters : null,
                child: Text(l10n.clearAllAction),
              ),
            ],
          ),
          section(l10n.bodyPartFieldLabel, [
            for (final part in BodyPart.values)
              FilterChip(
                visualDensity: VisualDensity.compact,
                label: Text(part.label(context)),
                selected: filter.bodyParts.contains(part),
                onSelected: (_) => notifier.toggleBodyPart(part),
              ),
          ]),
          section(l10n.equipmentSectionTitle, [
            for (final value in Equipment.values)
              FilterChip(
                visualDensity: VisualDensity.compact,
                label: Text(value.label(context)),
                selected: filter.equipment.contains(value),
                onSelected: (_) => notifier.toggleEquipment(value),
              ),
          ]),
        ],
      ),
    );
  }
}
