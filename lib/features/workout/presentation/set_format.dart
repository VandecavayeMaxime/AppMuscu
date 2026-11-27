import 'package:material_ui/material_ui.dart';

import '../../../core/database/app_database.dart';
import '../../../core/utils/duration_format.dart';
import '../../../core/utils/weight_format.dart';
import '../../../l10n/generated/app_localizations.dart';
import '../../exercises/domain/exercise_enums.dart';

/// Valeur d'une série telle qu'affichée : « 82,5 kg × 8 », « 12 reps », « 1:30 ».
/// Un côté à la fois (D73) : « 20 kg × 10/9 » (gauche/droite).
String formatSetValue(
  BuildContext context,
  WorkoutSet set,
  TrackingType trackingType,
  WeightUnit unit,
) {
  final l10n = AppLocalizations.of(context)!;
  final right = set.repsRight;
  final reps = right == null ? '${set.reps ?? 0}' : '${set.reps ?? 0}/$right';
  return switch (trackingType) {
    TrackingType.weightReps =>
      '${formatWeight(set.weightKg ?? 0, unit)} ${unit.label} × $reps',
    TrackingType.reps => l10n.repsValueShort(reps),
    TrackingType.duration => formatDuration(set.durationSeconds ?? 0),
  };
}
