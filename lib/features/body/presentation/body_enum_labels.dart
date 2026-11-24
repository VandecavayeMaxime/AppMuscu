import 'package:material_ui/material_ui.dart';

import '../../../l10n/generated/app_localizations.dart';
import '../domain/body_measurement_field.dart';

/// Libellé traduit (D64) de `BodyMeasurementField`, à la place de son
/// `.label` français en dur : une extension plutôt qu'un champ, pour garder
/// cet enum pur (domain/) sans dépendance à Flutter.
extension BodyMeasurementFieldLabel on BodyMeasurementField {
  String label(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return switch (this) {
      BodyMeasurementField.weight => l10n.measurementWeight,
      BodyMeasurementField.bodyFat => l10n.measurementBodyFat,
      BodyMeasurementField.muscleMass => l10n.measurementMuscleMass,
      BodyMeasurementField.neck => l10n.measurementNeck,
      BodyMeasurementField.chest => l10n.measurementChest,
      BodyMeasurementField.arm => l10n.measurementArm,
      BodyMeasurementField.forearm => l10n.measurementForearm,
      BodyMeasurementField.waist => l10n.measurementWaist,
      BodyMeasurementField.hips => l10n.measurementHips,
      BodyMeasurementField.glutes => l10n.measurementGlutes,
      BodyMeasurementField.thigh => l10n.measurementThigh,
      BodyMeasurementField.calf => l10n.measurementCalf,
    };
  }
}
