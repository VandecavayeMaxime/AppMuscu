import 'package:drift/drift.dart' show Value;
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/database/app_database.dart';
import '../../../core/utils/duration_format.dart';
import '../../../core/utils/input_parsing.dart';
import '../../../core/utils/weight_format.dart';
import '../../../l10n/generated/app_localizations.dart';
import '../../exercises/domain/exercise_enums.dart';
import '../../rest_timer/domain/rest_timer.dart';
import '../../rest_timer/presentation/rest_timer_providers.dart';
import '../../settings/data/settings_repository.dart';
import '../data/workout_repository.dart';
import '../domain/set_rules.dart';
import '../../exercises/presentation/exercise_providers.dart';
import '../../exercises/domain/exercise_families.dart';

/// Fond d'une série validée (WO-08), repris par sa ligne de repos une fois
/// le repos terminé : les deux forment un seul bloc coloré.
Color completedSetColor(ColorScheme colors) =>
    colors.primaryContainer.withValues(alpha: 0.6);

/// Colonnes du tableau des séries (WO-05), partagées par l'en-tête et les
/// lignes pour qu'elles restent alignées. Dans un modèle, il n'y a ni
/// « Précédent » ni case de validation : [previous] et [check] sont absents.
class SetColumns extends StatelessWidget {
  const SetColumns({
    super.key,
    required this.label,
    this.previous,
    required this.inputs,
    this.check,
  });

  final Widget label;
  final Widget? previous;
  final List<Widget> inputs;
  final Widget? check;

  @override
  Widget build(BuildContext context) {
    final previous = this.previous;
    final check = this.check;
    return Row(
      children: [
        SizedBox(width: 44, child: Center(child: label)),
        if (previous != null) Expanded(flex: 3, child: previous),
        for (final input in inputs)
          Expanded(
            flex: 2,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 4),
              child: input,
            ),
          ),
        if (check != null)
          SizedBox(width: 56, child: Center(child: check))
        else
          const SizedBox(width: 12),
      ],
    );
  }
}

/// Un champ de saisie d'une série, avec son clavier et ses caractères
/// autorisés (WO-07).
enum SetField {
  weight(TextInputType.numberWithOptions(decimal: true), '[0-9.,]'),
  reps(TextInputType.number, '[0-9]'),

  /// Reps du côté droit (D73) ; [reps] est alors le côté gauche.
  repsRight(TextInputType.number, '[0-9]'),
  duration(TextInputType.datetime, '[0-9:]');

  const SetField(this.keyboard, this.allowedCharacters);

  final TextInputType keyboard;
  final String allowedCharacters;
}

/// Champs de saisie selon le type de suivi. [bySide] : un côté à la fois
/// (D73), des reps pour chaque côté (gauche puis droite).
List<SetField> setFieldsOf(TrackingType type, {bool bySide = false}) =>
    switch (type) {
      TrackingType.weightReps => [
        SetField.weight,
        SetField.reps,
        if (bySide) SetField.repsRight,
      ],
      TrackingType.reps => [SetField.reps, if (bySide) SetField.repsRight],
      TrackingType.duration => [SetField.duration],
    };

/// Titres des colonnes de saisie selon le type de suivi : « G » et « D »
/// à la place de « reps » si [bySide] (D73).
List<String> inputTitles(
  BuildContext context,
  Exercise exercise, {
  bool bySide = false,
}) {
  final l10n = AppLocalizations.of(context)!;
  return [
    for (final field in setFieldsOf(exercise.trackingType, bySide: bySide))
      switch (field) {
        SetField.weight => exercise.weightUnit.label,
        SetField.reps => bySide ? l10n.leftSideShort : l10n.repsUnit,
        SetField.repsRight => l10n.rightSideShort,
        SetField.duration => l10n.durationColumnHeader,
      },
  ];
}

/// Champ de saisie d'une valeur de série, avec un placeholder grisé
/// ([hint]). Partagé par la séance et l'éditeur de modèle.
class SetInputField extends StatelessWidget {
  const SetInputField({
    super.key,
    required this.field,
    required this.controller,
    this.focusNode,
    this.hint,
    required this.onChanged,
  });

  final SetField field;
  final TextEditingController controller;
  final FocusNode? focusNode;
  final String? hint;
  final ValueChanged<String> onChanged;

  @override
  Widget build(BuildContext context) {
    return TextField(
      controller: controller,
      focusNode: focusNode,
      keyboardType: field.keyboard,
      inputFormatters: [
        FilteringTextInputFormatter.allow(RegExp(field.allowedCharacters)),
      ],
      textAlign: TextAlign.center,
      onChanged: onChanged,
      // Sélectionne tout au toucher : le champ centre son texte, donc un
      // appui au milieu placerait sinon le curseur au milieu du nombre —
      // écrire remplacerait une partie plutôt que tout (D34).
      onTap: () => controller.selection = TextSelection(
        baseOffset: 0,
        extentOffset: controller.text.length,
      ),
      decoration: InputDecoration(
        hintText: hint,
        isDense: true,
        filled: true,
        contentPadding: const EdgeInsets.symmetric(vertical: 10),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(8),
          borderSide: BorderSide.none,
        ),
      ),
    );
  }
}

/// Une ligne du tableau : numéro, Précédent, champs de saisie, bouton ✓.
///
/// Chaque saisie est enregistrée en base immédiatement (WO-21).
class SetRow extends ConsumerStatefulWidget {
  const SetRow({
    super.key,
    required this.set,
    required this.label,
    required this.exercise,
    required this.placeholders,
    this.previous,
  });

  final WorkoutSet set;

  /// Libellé de la colonne « Série » : 1, 2, W… (RG-02).
  final String label;
  final Exercise exercise;

  /// Série de même rang lors de la dernière séance (RG-03), s'il y en a une.
  final WorkoutSet? previous;

  /// Valeurs grisées de cette série (RG-11), déjà calculées pour tout
  /// l'exercice par `placeholdersOfAll` (repli en chaîne sur la séance en
  /// cours, WO-10).
  final SetPlaceholders placeholders;

  @override
  ConsumerState<SetRow> createState() => _SetRowState();
}

class _SetRowState extends ConsumerState<SetRow> {
  final _weight = TextEditingController();
  final _reps = TextEditingController();
  final _repsRight = TextEditingController();
  final _duration = TextEditingController();
  final _weightFocus = FocusNode();
  final _repsFocus = FocusNode();
  final _repsRightFocus = FocusNode();
  final _durationFocus = FocusNode();

  /// Un côté à la fois (D73) : reps gauche et droite.
  bool get _bySide => widget.exercise.isUnilateral;

  WeightUnit get _unit => widget.exercise.weightUnit;
  WorkoutRepository get _repository => ref.read(workoutRepositoryProvider);

  @override
  void initState() {
    super.initState();
    _syncFields();
  }

  @override
  void didUpdateWidget(SetRow oldWidget) {
    super.didUpdateWidget(oldWidget);
    _syncFields();
  }

  @override
  void dispose() {
    for (final controller in [_weight, _reps, _repsRight, _duration]) {
      controller.dispose();
    }
    for (final focus in [
      _weightFocus,
      _repsFocus,
      _repsRightFocus,
      _durationFocus,
    ]) {
      focus.dispose();
    }
    super.dispose();
  }

  /// Recopie les valeurs de la base dans les champs… sauf dans celui en cours
  /// de saisie : sinon le texte changerait sous les doigts de l'utilisateur.
  void _syncFields() {
    final set = widget.set;
    void sync(TextEditingController controller, FocusNode focus, String text) {
      if (!focus.hasFocus && controller.text != text) controller.text = text;
    }

    sync(
      _weight,
      _weightFocus,
      set.weightKg == null ? '' : formatWeight(set.weightKg!, _unit),
    );
    sync(_reps, _repsFocus, set.reps?.toString() ?? '');
    sync(_repsRight, _repsRightFocus, set.repsRight?.toString() ?? '');
    sync(
      _duration,
      _durationFocus,
      set.durationSeconds == null ? '' : formatDuration(set.durationSeconds!),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final theme = Theme.of(context);
    final completed = widget.set.completedAt != null;
    final previous = widget.previous;
    // Placeholders grisés : valeurs reprises si on valide sans saisir (RG-11).
    final placeholders = widget.placeholders;

    return Container(
      color: completed ? completedSetColor(theme.colorScheme) : null,
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: SetColumns(
        label: Text(widget.label, style: theme.textTheme.labelLarge),
        previous: InkWell(
          onTap: previous == null ? null : _copyPrevious,
          borderRadius: BorderRadius.circular(8),
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 10),
            child: Text(
              previous == null ? '—' : _previousText(previous),
              textAlign: TextAlign.center,
              style: theme.textTheme.bodyMedium?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
            ),
          ),
        ),
        inputs: [
          for (final field in setFieldsOf(
            widget.exercise.trackingType,
            bySide: _bySide,
          ))
            switch (field) {
              SetField.weight => SetInputField(
                field: field,
                controller: _weight,
                focusNode: _weightFocus,
                hint: placeholders.weightKg == null
                    ? null
                    : formatWeight(placeholders.weightKg!, _unit),
                onChanged: (text) {
                  final value = parseDecimal(text);
                  _repository.updateSet(
                    widget.set.id,
                    weightKg: Value(value == null ? null : _unit.toKg(value)),
                  );
                },
              ),
              SetField.reps => SetInputField(
                field: field,
                controller: _reps,
                focusNode: _repsFocus,
                hint: placeholders.reps?.toString(),
                onChanged: (text) => _repository.updateSet(
                  widget.set.id,
                  reps: Value(parseInteger(text)),
                ),
              ),
              SetField.repsRight => SetInputField(
                field: field,
                controller: _repsRight,
                focusNode: _repsRightFocus,
                hint: placeholders.repsRight?.toString(),
                onChanged: (text) => _repository.updateSet(
                  widget.set.id,
                  repsRight: Value(parseInteger(text)),
                ),
              ),
              SetField.duration => SetInputField(
                field: field,
                controller: _duration,
                focusNode: _durationFocus,
                hint: placeholders.durationSeconds == null
                    ? null
                    : formatDuration(placeholders.durationSeconds!),
                onChanged: (text) => _repository.updateSet(
                  widget.set.id,
                  durationSeconds: Value(parseDuration(text)),
                ),
              ),
            },
        ],
        check: IconButton(
          tooltip: completed
              ? l10n.cancelCompletionTooltip
              : l10n.completeSetTooltip,
          onPressed: _toggleCompleted,
          style: IconButton.styleFrom(
            backgroundColor: completed
                ? theme.colorScheme.primary
                : theme.colorScheme.surfaceContainerHighest,
            foregroundColor: completed
                ? theme.colorScheme.onPrimary
                : theme.colorScheme.onSurfaceVariant,
          ),
          icon: const Icon(Icons.check),
        ),
      ),
    );
  }

  String _previousText(WorkoutSet previous) {
    // Un côté à la fois (D73) : « 20 × 10/9 » (gauche/droite).
    final right = previous.repsRight;
    final reps = right == null
        ? '${previous.reps ?? 0}'
        : '${previous.reps ?? 0}/$right';
    return switch (widget.exercise.trackingType) {
      TrackingType.weightReps =>
        '${formatWeight(previous.weightKg ?? 0, _unit)} × $reps',
      TrackingType.reps => reps,
      TrackingType.duration => formatDuration(previous.durationSeconds ?? 0),
    };
  }

  /// Taper sur « Précédent » recopie ses valeurs dans la série (WO-06).
  void _copyPrevious() {
    final previous = widget.previous!;
    FocusScope.of(context).unfocus();
    _repository.updateSet(
      widget.set.id,
      weightKg: Value(previous.weightKg),
      reps: Value(previous.reps),
      repsRight: Value(previous.repsRight ?? (_bySide ? previous.reps : null)),
      durationSeconds: Value(previous.durationSeconds),
    );
  }

  /// Valide (WO-08) ou dévalide (WO-09) la série.
  Future<void> _toggleCompleted() async {
    FocusScope.of(context).unfocus();
    if (widget.set.completedAt != null) {
      await _repository.uncompleteSet(widget.set.id);
      await ref.read(restTimerControllerProvider).stopIfFor([widget.set.id]);
      return;
    }

    // Champ vide → valeur du placeholder (RG-11).
    final placeholders = widget.placeholders;
    final typedWeight = parseDecimal(_weight.text);
    final weightKg = typedWeight != null
        ? _unit.toKg(typedWeight)
        : placeholders.weightKg;
    final reps = parseInteger(_reps.text) ?? placeholders.reps;
    final repsRight = _bySide
        ? parseInteger(_repsRight.text) ?? placeholders.repsRight
        : null;
    final duration =
        parseDuration(_duration.text) ?? placeholders.durationSeconds;

    final l10n = AppLocalizations.of(context)!;
    final trackingType = widget.exercise.trackingType;
    final repsMissing = reps == null || (_bySide && repsRight == null);
    final missing = switch (trackingType) {
      TrackingType.weightReps when weightKg == null || repsMissing =>
        l10n.missingWeightAndRepsError,
      TrackingType.reps when repsMissing => l10n.missingRepsError,
      TrackingType.duration when duration == null => l10n.missingDurationError,
      _ => null,
    };
    if (missing != null) {
      ScaffoldMessenger.of(context)
        ..hideCurrentSnackBar()
        ..showSnackBar(SnackBar(content: Text(missing)));
      return;
    }

    // Le repos démarre AVANT que la série soit marquée validée : sinon la
    // ligne de repos s'afficherait un instant comme « terminée » (série
    // validée, mais pas encore de minuteur) avant de passer « en cours ».
    final globalRest =
        ref.read(defaultRestSecondsProvider).value ??
        SettingsRepository.fallbackRestSeconds;
    await ref
        .read(restTimerControllerProvider)
        .start(
          setId: widget.set.id,
          seconds: effectiveRestSeconds(
            setRest: widget.set.restSeconds,
            exerciseRest: widget.exercise.defaultRestSeconds,
            globalRest: globalRest,
          ),
          nextExercise: exerciseTitle(
            widget.exercise,
            ref.read(familyNamesProvider),
          ),
        );

    await _repository.completeSet(
      widget.set.id,
      weightKg: trackingType == TrackingType.weightReps ? weightKg : null,
      reps: trackingType == TrackingType.duration ? null : reps,
      repsRight: trackingType == TrackingType.duration ? null : repsRight,
      durationSeconds: trackingType == TrackingType.duration ? duration : null,
    );
  }
}
