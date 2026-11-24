import 'package:material_ui/material_ui.dart';

import '../../../l10n/generated/app_localizations.dart';
import '../domain/exercise_stats.dart';
import '../domain/stats_period.dart';

/// Libellés traduits (D64) de `StatsPeriod`, `ExerciseMetric` et
/// `RecordKind`, à la place de leur `.label` français en dur : des
/// extensions plutôt que des champs, pour garder ces enums purs (domain/)
/// sans dépendance à Flutter.
extension StatsPeriodLabel on StatsPeriod {
  String label(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return switch (this) {
      StatsPeriod.days7 => l10n.statsPeriodDays7,
      StatsPeriod.days30 => l10n.statsPeriodDays30,
      StatsPeriod.month1 => l10n.statsPeriodMonth1,
      StatsPeriod.months3 => l10n.statsPeriodMonths3,
      StatsPeriod.year1 => l10n.statsPeriodYear1,
      StatsPeriod.all => l10n.statsPeriodAll,
    };
  }
}

extension ExerciseMetricLabel on ExerciseMetric {
  String label(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return switch (this) {
      ExerciseMetric.oneRepMax => l10n.metricOneRepMax,
      ExerciseMetric.maxWeight => l10n.metricMaxWeight,
      ExerciseMetric.volume => l10n.metricVolume,
      ExerciseMetric.maxReps => l10n.metricMaxReps,
      ExerciseMetric.totalReps => l10n.metricTotalReps,
      ExerciseMetric.maxDuration => l10n.metricMaxDuration,
      ExerciseMetric.totalDuration => l10n.metricTotalDuration,
    };
  }
}

extension RecordKindLabel on RecordKind {
  String label(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return switch (this) {
      RecordKind.oneRepMax => l10n.recordOneRepMax,
      RecordKind.maxWeight => l10n.recordMaxWeight,
      RecordKind.bestSetVolume => l10n.recordBestSetVolume,
      RecordKind.sessionVolume => l10n.recordSessionVolume,
      RecordKind.maxReps => l10n.recordMaxReps,
      RecordKind.sessionReps => l10n.recordSessionReps,
      RecordKind.maxDuration => l10n.recordMaxDuration,
      RecordKind.sessionDuration => l10n.recordSessionDuration,
    };
  }
}
