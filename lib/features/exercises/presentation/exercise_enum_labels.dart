import 'package:material_ui/material_ui.dart';

import '../../../core/database/app_database.dart';
import '../../../l10n/generated/app_localizations.dart';
import '../domain/exercise_enums.dart';

/// Libellés traduits (D64) des enums de exercise_enums.dart, à la place de
/// leur `.label` français en dur : une extension plutôt qu'un champ, pour
/// garder ces enums purs (domain/) sans dépendance à Flutter.
extension EquipmentLabel on Equipment {
  String label(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return switch (this) {
      Equipment.barbell => l10n.equipmentBarbell,
      Equipment.dumbbell => l10n.equipmentDumbbell,
      Equipment.machine => l10n.equipmentMachine,
      Equipment.cable => l10n.equipmentCable,
      Equipment.kettlebell => l10n.equipmentKettlebell,
      Equipment.bodyweight => l10n.equipmentBodyweight,
      Equipment.band => l10n.equipmentBand,
      Equipment.other => l10n.equipmentOther,
    };
  }
}

extension BodyPartLabel on BodyPart {
  String label(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return switch (this) {
      BodyPart.chest => l10n.bodyPartChest,
      BodyPart.trapeziusUpper => l10n.bodyPartTrapeziusUpper,
      BodyPart.trapeziusLower => l10n.bodyPartTrapeziusLower,
      BodyPart.lats => l10n.bodyPartLats,
      BodyPart.lowerBack => l10n.bodyPartLowerBack,
      BodyPart.shoulders => l10n.bodyPartShoulders,
      BodyPart.biceps => l10n.bodyPartBiceps,
      BodyPart.triceps => l10n.bodyPartTriceps,
      BodyPart.forearms => l10n.bodyPartForearms,
      BodyPart.abs => l10n.bodyPartAbs,
      BodyPart.obliques => l10n.bodyPartObliques,
      BodyPart.quads => l10n.bodyPartQuads,
      BodyPart.adductors => l10n.bodyPartAdductors,
      BodyPart.hamstrings => l10n.bodyPartHamstrings,
      BodyPart.glutes => l10n.bodyPartGlutes,
      BodyPart.calves => l10n.bodyPartCalves,
      BodyPart.fullBody => l10n.bodyPartFullBody,
      BodyPart.cardio => l10n.bodyPartCardio,
      BodyPart.other => l10n.bodyPartOther,
    };
  }
}

extension TrackingTypeLabel on TrackingType {
  String label(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return switch (this) {
      TrackingType.weightReps => l10n.trackingTypeWeightReps,
      TrackingType.reps => l10n.trackingTypeReps,
      TrackingType.duration => l10n.trackingTypeDuration,
    };
  }
}

/// Libellé d'un exercice dans la rangée de puces de sa fiche (D77) : celui de
/// sa variante ; pour un exercice seul, son matériel (« Standard » si
/// « Autre »), qui deviendra son libellé si on lui ajoute une variante.
extension VariantChipLabel on Exercise {
  String variantChipLabel(BuildContext context) =>
      variantLabel ??
      (equipment == Equipment.other
          ? AppLocalizations.of(context)!.standardVariantLabel
          : equipment.label(context));
}
