import 'package:clock/clock.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/database/app_database.dart';
import '../../../core/utils/relative_date_format.dart';
import '../../../core/widgets/confirm_dialog.dart';
import '../../../core/widgets/empty_state.dart';
import '../../../core/widgets/pro_lock.dart';
import '../../../core/widgets/reorder_list.dart';
import '../../../l10n/generated/app_localizations.dart';
import '../../rest_timer/presentation/rest_timer_providers.dart';
import '../../settings/data/settings_repository.dart';
import '../../workout/data/workout_repository.dart';
import '../../workout/presentation/workout_providers.dart';
import '../data/template_repository.dart';
import '../domain/template_preview.dart';
import 'template_providers.dart';

/// Les modèles de l'onglet Séance (TP-02) : une carte par modèle et un
/// bouton pour en créer un. Un appui long sur une carte (ou ⋯ →
/// « Réorganiser ») permet de les réordonner (TP-08).
class TemplateList extends ConsumerStatefulWidget {
  const TemplateList({super.key});

  @override
  ConsumerState<TemplateList> createState() => _TemplateListState();
}

class _TemplateListState extends ConsumerState<TemplateList> {
  /// Mode « réorganiser » : ordre affiché pendant le glisser-déposer, sans
  /// attendre que la base confirme. `null` = affichage normal.
  List<String>? _order;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final templates = ref.watch(templateListProvider).value;
    final order = _order;
    if (order != null && templates != null) {
      return _reorderList(context, templates, order);
    }

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                l10n.templatesTitle,
                style: Theme.of(context).textTheme.titleMedium,
              ),
            ),
            TextButton.icon(
              icon: const Icon(Icons.add),
              label: Text(l10n.newTemplate),
              onPressed: () => _createTemplate(context, templates ?? const []),
            ),
          ],
        ),
        const SizedBox(height: 8),
        ...switch (templates) {
          null => const <Widget>[], // chargement
          [] => [
            EmptyState(
              icon: Icons.list_alt,
              title: l10n.noTemplatesTitle,
              message: l10n.noTemplatesMessage,
            ),
          ],
          final templates => [
            for (final details in templates)
              _TemplateCard(
                details,
                key: ValueKey(details.template.id),
                onReorder: templates.length < 2
                    ? null
                    : () => setState(
                        () => _order = [
                          for (final item in templates) item.template.id,
                        ],
                      ),
              ),
          ],
        },
      ],
    );
  }

  Widget _reorderList(
    BuildContext context,
    List<TemplateDetails> templates,
    List<String> order,
  ) {
    final byId = {for (final item in templates) item.template.id: item};
    final ids = [
      for (final id in order)
        if (byId.containsKey(id)) id,
    ];
    return ReorderList(
      hint: AppLocalizations.of(context)!.reorderTemplatesHint,
      items: [
        for (final id in ids)
          (key: ValueKey(id), name: byId[id]!.template.name),
      ],
      onMove: (from, to) {
        ids.insert(to, ids.removeAt(from));
        setState(() => _order = ids);
        ref.read(templateRepositoryProvider).reorderTemplates(ids);
      },
      onDone: () => setState(() => _order = null),
    );
  }

  /// Au-delà de 3 modèles perso, la version Pro est nécessaire (D63).
  static const _freeTemplateLimit = 3;

  Future<void> _createTemplate(
    BuildContext context,
    List<TemplateDetails> templates,
  ) async {
    final isPro = await ref.read(settingsRepositoryProvider).readIsPro();
    if (!isPro && templates.length >= _freeTemplateLimit) {
      if (!context.mounted) return;
      final unlocked = await showProUpsell(
        context,
        ref,
        message: AppLocalizations.of(context)!
            .templateLimitMessage(_freeTemplateLimit),
      );
      if (!unlocked || !context.mounted) return;
    }
    if (context.mounted) context.push('/seance/modeles/nouveau');
  }
}

/// « Jamais utilisé », « Hier », « Il y a 3 jours »…
///
/// Le jour relatif (« Hier »…) reste en français pour l'instant
/// (`formatRelativeDay`, fonction pure sans accès au contexte) : seul
/// « Jamais utilisé », défini ici, est déjà traduit (D64).
String _lastUsedLabel(BuildContext context, TemplateDetails details) {
  final lastUsed = details.lastUsedAt;
  return lastUsed == null
      ? AppLocalizations.of(context)!.neverUsed
      : formatRelativeDay(lastUsed, clock.now());
}

enum _TemplateAction { edit, duplicate, reorder, delete }

/// Carte d'un modèle : nom, aperçu des exercices, dernière utilisation.
/// La toucher ouvre l'aperçu ; le menu ⋯ permet de le modifier, le
/// dupliquer, réorganiser les modèles ou le supprimer.
class _TemplateCard extends ConsumerWidget {
  const _TemplateCard(this.details, {super.key, this.onReorder});

  final TemplateDetails details;

  /// Passe en mode « réorganiser » ; `null` s'il n'y a qu'un modèle.
  final VoidCallback? onReorder;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = Theme.of(context);
    final secondaryColor = theme.colorScheme.onSurfaceVariant;
    final l10n = AppLocalizations.of(context)!;

    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => _preview(context, ref),
        onLongPress: onReorder,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 4, 4, 16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      details.template.name,
                      style: theme.textTheme.titleMedium,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  PopupMenuButton<_TemplateAction>(
                    tooltip: l10n.templateOptionsTooltip,
                    icon: const Icon(Icons.more_horiz),
                    onSelected: (action) => _onAction(context, ref, action),
                    itemBuilder: (context) => [
                      PopupMenuItem(
                        value: _TemplateAction.edit,
                        child: Text(l10n.editAction),
                      ),
                      PopupMenuItem(
                        value: _TemplateAction.duplicate,
                        child: Text(l10n.duplicateAction),
                      ),
                      if (onReorder != null)
                        PopupMenuItem(
                          value: _TemplateAction.reorder,
                          child: Text(l10n.reorderAction),
                        ),
                      PopupMenuItem(
                        value: _TemplateAction.delete,
                        child: Text(l10n.deleteAction),
                      ),
                    ],
                  ),
                ],
              ),
              for (final line in templatePreview(details))
                Padding(
                  padding: const EdgeInsets.only(right: 12),
                  child: Text(
                    line,
                    overflow: TextOverflow.ellipsis,
                    style: theme.textTheme.bodyMedium?.copyWith(
                      color: secondaryColor,
                    ),
                  ),
                ),
              const SizedBox(height: 4),
              Text(
                _lastUsedLabel(context, details),
                style: theme.textTheme.bodySmall?.copyWith(
                  color: secondaryColor,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _preview(BuildContext context, WidgetRef ref) async {
    final start = await showModalBottomSheet<bool>(
      context: context,
      // Par-dessus la barre des onglets, et non en dessous.
      useRootNavigator: true,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (context) => _TemplatePreview(details),
    );
    if (start == true && context.mounted) {
      await _startWorkout(context, ref, details.template);
    }
  }

  Future<void> _onAction(
    BuildContext context,
    WidgetRef ref,
    _TemplateAction action,
  ) async {
    final repository = ref.read(templateRepositoryProvider);
    final template = details.template;
    switch (action) {
      case _TemplateAction.edit:
        await context.push('/seance/modeles/${template.id}');
      case _TemplateAction.duplicate:
        await repository.duplicateTemplate(template.id);
      case _TemplateAction.reorder:
        onReorder?.call();
      case _TemplateAction.delete:
        final l10n = AppLocalizations.of(context)!;
        final confirmed = await showConfirmDialog(
          context,
          title: l10n.deleteTemplateTitle(template.name),
          message: l10n.deleteTemplateMessage,
          confirm: l10n.deleteAction,
        );
        if (confirmed) await repository.deleteTemplate(template.id);
    }
  }
}

/// Aperçu d'un modèle, en bas de l'écran : ses exercices et le bouton
/// « Démarrer la séance ». Renvoie `true` si on veut démarrer.
class _TemplatePreview extends StatelessWidget {
  const _TemplatePreview(this.details);

  final TemplateDetails details;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(24, 0, 24, 16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(details.template.name, style: theme.textTheme.headlineSmall),
            Text(
              _lastUsedLabel(context, details),
              style: theme.textTheme.bodyMedium?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
            ),
            const SizedBox(height: 16),
            Flexible(
              child: ListView(
                shrinkWrap: true,
                children: [
                  for (final item in details.exercises)
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 4),
                      child: Row(
                        children: [
                          SizedBox(
                            width: 40,
                            child: Text(
                              '${item.sets.length} ×',
                              style: theme.textTheme.titleSmall,
                            ),
                          ),
                          Expanded(child: Text(item.exercise.name)),
                        ],
                      ),
                    ),
                ],
              ),
            ),
            const SizedBox(height: 24),
            FilledButton.icon(
              icon: const Icon(Icons.play_arrow),
              label: Text(AppLocalizations.of(context)!.startWorkoutButton),
              onPressed: () => Navigator.pop(context, true),
            ),
          ],
        ),
      ),
    );
  }
}

enum _ActiveWorkoutChoice { resume, discard }

/// Démarre une séance depuis le modèle (TP-05). S'il y a déjà une séance en
/// cours, propose de la reprendre ou de l'abandonner (WO-02).
Future<void> _startWorkout(
  BuildContext context,
  WidgetRef ref,
  Template template,
) async {
  final repository = ref.read(workoutRepositoryProvider);
  final active = ref.read(activeWorkoutProvider).value;

  if (active != null) {
    final l10n = AppLocalizations.of(context)!;
    final choice = await showDialog<_ActiveWorkoutChoice>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(l10n.workoutAlreadyActiveTitle),
        content: Text(l10n.workoutAlreadyActiveMessage(active.name)),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(l10n.cancelAction),
          ),
          TextButton(
            onPressed: () =>
                Navigator.pop(context, _ActiveWorkoutChoice.discard),
            child: Text(l10n.discardAndStart),
          ),
          TextButton(
            onPressed: () =>
                Navigator.pop(context, _ActiveWorkoutChoice.resume),
            child: Text(l10n.resumeActiveWorkout),
          ),
        ],
      ),
    );
    if (choice == null || !context.mounted) return;
    if (choice == _ActiveWorkoutChoice.resume) {
      await context.push('/seance-en-cours');
      return;
    }
    await ref.read(restTimerControllerProvider).stop();
    await repository.discardWorkout(active.id);
  }

  await repository.startWorkout(template.id);
  if (context.mounted) await context.push('/seance-en-cours');
}
