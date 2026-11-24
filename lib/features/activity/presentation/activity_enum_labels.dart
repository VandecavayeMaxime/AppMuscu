import 'package:material_ui/material_ui.dart';

import '../../../l10n/generated/app_localizations.dart';
import '../domain/activity_summary.dart';

/// Libellé traduit (D64) de `ActivityMetric`, à la place de son `.label`
/// français en dur : une extension plutôt qu'un champ, pour garder cet enum
/// pur (domain/) sans dépendance à Flutter.
extension ActivityMetricLabel on ActivityMetric {
  String label(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return switch (this) {
      ActivityMetric.steps => l10n.activityMetricSteps,
      ActivityMetric.distance => l10n.activityMetricDistance,
      ActivityMetric.calories => l10n.activityMetricCalories,
      ActivityMetric.sleep => l10n.activityMetricSleep,
    };
  }
}
