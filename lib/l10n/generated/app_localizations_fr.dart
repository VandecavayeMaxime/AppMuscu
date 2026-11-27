// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for French (`fr`).
class AppLocalizationsFr extends AppLocalizations {
  AppLocalizationsFr([String locale = 'fr']) : super(locale);

  @override
  String get workoutTab => 'Séance';

  @override
  String get templatesTitle => 'Modèles';

  @override
  String get newTemplate => 'Nouveau';

  @override
  String get noTemplatesTitle => 'Aucun modèle';

  @override
  String get noTemplatesMessage =>
      'Un modèle retient tes exercices et tes séries pour démarrer une séance en deux gestes.';

  @override
  String get reorderTemplatesHint =>
      'Glisse les modèles pour changer leur ordre';

  @override
  String get neverUsed => 'Jamais utilisé';

  @override
  String get templateOptionsTooltip => 'Options du modèle';

  @override
  String get editAction => 'Modifier';

  @override
  String get duplicateAction => 'Dupliquer';

  @override
  String get reorderAction => 'Réorganiser';

  @override
  String get deleteAction => 'Supprimer';

  @override
  String get cancelAction => 'Annuler';

  @override
  String get startWorkoutButton => 'Démarrer la séance';

  @override
  String get workoutAlreadyActiveTitle => 'Une séance est déjà en cours';

  @override
  String workoutAlreadyActiveMessage(String name) {
    return '« $name » n\'est pas terminée.';
  }

  @override
  String get discardAndStart => 'L\'abandonner et démarrer';

  @override
  String get resumeActiveWorkout => 'Reprendre la séance en cours';

  @override
  String deleteTemplateTitle(String name) {
    return 'Supprimer « $name » ?';
  }

  @override
  String get deleteTemplateMessage =>
      'Les séances déjà faites avec ce modèle sont conservées.';

  @override
  String get equipmentBarbell => 'Barre';

  @override
  String get equipmentDumbbell => 'Haltères';

  @override
  String get equipmentMachine => 'Machine';

  @override
  String get equipmentCable => 'Poulie';

  @override
  String get equipmentKettlebell => 'Kettlebell';

  @override
  String get equipmentBodyweight => 'Poids du corps';

  @override
  String get equipmentBand => 'Élastique';

  @override
  String get equipmentOther => 'Autre';

  @override
  String get bodyPartChest => 'Pectoraux';

  @override
  String get bodyPartTrapeziusUpper => 'Trapèzes (haut)';

  @override
  String get bodyPartTrapeziusLower => 'Trapèzes (bas)';

  @override
  String get bodyPartLats => 'Dorsaux';

  @override
  String get bodyPartLowerBack => 'Lombaires';

  @override
  String get bodyPartShoulders => 'Épaules';

  @override
  String get bodyPartBiceps => 'Biceps';

  @override
  String get bodyPartTriceps => 'Triceps';

  @override
  String get bodyPartForearms => 'Avant-bras';

  @override
  String get bodyPartAbs => 'Abdos';

  @override
  String get bodyPartObliques => 'Obliques';

  @override
  String get bodyPartQuads => 'Quadriceps';

  @override
  String get bodyPartAdductors => 'Adducteurs';

  @override
  String get bodyPartHamstrings => 'Ischios';

  @override
  String get bodyPartGlutes => 'Fessiers';

  @override
  String get bodyPartCalves => 'Mollets';

  @override
  String get bodyPartFullBody => 'Corps entier';

  @override
  String get bodyPartCardio => 'Cardio';

  @override
  String get bodyPartOther => 'Autre';

  @override
  String get trackingTypeWeightReps => 'Poids + reps';

  @override
  String get trackingTypeReps => 'Reps seules';

  @override
  String get trackingTypeDuration => 'Durée';

  @override
  String get statsPeriodDays7 => '7 j';

  @override
  String get statsPeriodDays30 => '30 j';

  @override
  String get statsPeriodMonth1 => '1 mois';

  @override
  String get statsPeriodMonths3 => '3 mois';

  @override
  String get statsPeriodYear1 => '1 an';

  @override
  String get statsPeriodAll => 'Tout';

  @override
  String get measurementWeight => 'Poids';

  @override
  String get measurementBodyFat => 'Masse grasse';

  @override
  String get measurementMuscleMass => 'Masse musculaire';

  @override
  String get measurementNeck => 'Cou';

  @override
  String get measurementChest => 'Poitrine';

  @override
  String get measurementArm => 'Bras';

  @override
  String get measurementForearm => 'Avant-bras';

  @override
  String get measurementWaist => 'Taille';

  @override
  String get measurementHips => 'Hanches';

  @override
  String get measurementGlutes => 'Fesses';

  @override
  String get measurementThigh => 'Cuisse';

  @override
  String get measurementCalf => 'Mollet';

  @override
  String get metricOneRepMax => '1RM estimé';

  @override
  String get metricMaxWeight => 'Poids max';

  @override
  String get metricVolume => 'Volume';

  @override
  String get metricMaxReps => 'Reps max';

  @override
  String get metricTotalReps => 'Reps totales';

  @override
  String get metricMaxDuration => 'Durée max';

  @override
  String get metricTotalDuration => 'Durée totale';

  @override
  String get recordOneRepMax => '1RM estimé';

  @override
  String get recordMaxWeight => 'Poids max';

  @override
  String get recordBestSetVolume => 'Meilleure série';

  @override
  String get recordSessionVolume => 'Meilleur volume';

  @override
  String get recordMaxReps => 'Reps max en une série';

  @override
  String get recordSessionReps => 'Reps max en une séance';

  @override
  String get recordMaxDuration => 'Durée max d\'une série';

  @override
  String get recordSessionDuration => 'Durée max en une séance';

  @override
  String get themeSystem => 'Système';

  @override
  String get themeLight => 'Clair';

  @override
  String get themeDark => 'Sombre';

  @override
  String get activityMetricSteps => 'Pas';

  @override
  String get activityMetricDistance => 'Distance';

  @override
  String get activityMetricCalories => 'Calories';

  @override
  String get activityMetricSleep => 'Sommeil';

  @override
  String get exerciseNotFoundTitle => 'Exercice introuvable';

  @override
  String get genericErrorTitle => 'Erreur';

  @override
  String get moreOptionsTooltip => 'Plus d\'options';

  @override
  String get aboutTab => 'À propos';

  @override
  String get historyTab => 'Historique';

  @override
  String get statsTab => 'Statistiques';

  @override
  String deleteExerciseTitle(String name) {
    return 'Supprimer « $name » ?';
  }

  @override
  String get deleteExerciseMessage =>
      'Il disparaîtra de la bibliothèque, mais restera visible dans les séances et les modèles qui l\'utilisent.';

  @override
  String get bodyPartFieldLabel => 'Groupe musculaire';

  @override
  String get newVariantTitle => 'Nouvelle variante';

  @override
  String variantOfLabel(String name) {
    return 'Variante de « $name »';
  }

  @override
  String get variantLabelFieldLabel => 'Libellé de la variante';

  @override
  String get variantLabelHint => 'ex. Câble, Machine, Prise large';

  @override
  String get variantLabelRequired => 'Donne un libellé à la variante';

  @override
  String get duplicateVariantLabelError =>
      'Cette famille a déjà une variante de ce nom';

  @override
  String get addVariantTooltip => 'Ajouter une variante';

  @override
  String get standardVariantLabel => 'Standard';

  @override
  String get leftSideShort => 'G';

  @override
  String get rightSideShort => 'D';

  @override
  String get unilateralSwitchLabel => 'Un côté à la fois';

  @override
  String get unilateralSwitchHint =>
      'Un bras ou une jambe : chaque série se note poids | G | D';

  @override
  String get musclesSectionTitle => 'Muscles';

  @override
  String get secondaryMusclesLabel => 'Muscles secondaires';

  @override
  String get equipmentFieldLabel => 'Catégorie';

  @override
  String get noteSectionTitle => 'Note';

  @override
  String get noNote => 'Aucune note';

  @override
  String get instructionsSectionTitle => 'Instructions';

  @override
  String get noInstructions => 'Aucune instruction.';

  @override
  String get preferencesSectionTitle => 'Préférences';

  @override
  String get unitLabel => 'Unité';

  @override
  String get restTimerLabel => 'Minuteur de repos';

  @override
  String get globalSetting => 'Réglage global';

  @override
  String get disabledLabel => 'Désactivé';

  @override
  String get noHistoryTitle => 'Pas encore d\'historique';

  @override
  String get noHistoryMessage =>
      'Tes séances avec cet exercice apparaîtront ici.';

  @override
  String get historyLoadErrorTitle => 'Impossible de charger l\'historique';

  @override
  String get bestSetSemanticLabel => 'Meilleure série';

  @override
  String get saveAction => 'Enregistrer';

  @override
  String get editExerciseTitle => 'Modifier l\'exercice';

  @override
  String get newExerciseTitle => 'Nouvel exercice';

  @override
  String get nameFieldLabel => 'Nom';

  @override
  String get nameRequired => 'Le nom est obligatoire';

  @override
  String get secondaryMusclesOptionalLabel =>
      'Muscles secondaires (facultatif)';

  @override
  String get chooseBodyPart => 'Choisis un groupe musculaire';

  @override
  String get chooseEquipment => 'Choisis une catégorie';

  @override
  String get trackingTypeFieldLabel => 'Type de suivi';

  @override
  String get instructionsOptionalLabel => 'Instructions (facultatif)';

  @override
  String get takePhotoAction => 'Prendre une photo';

  @override
  String get changePhotoAction => 'Changer la photo';

  @override
  String get removePhotoTooltip => 'Retirer la photo';

  @override
  String get duplicateNameError => 'Un exercice porte déjà ce nom';

  @override
  String get exercisesTab => 'Exercices';

  @override
  String get addExercisesTitle => 'Ajouter des exercices';

  @override
  String get addAction => 'Ajouter';

  @override
  String addCountAction(int count) {
    return 'Ajouter ($count)';
  }

  @override
  String get newExerciseTooltip => 'Nouvel exercice';

  @override
  String get searchExercisePlaceholder => 'Rechercher un exercice';

  @override
  String get clearSearchTooltip => 'Effacer la recherche';

  @override
  String get noExerciseFoundTitle => 'Aucun exercice trouvé';

  @override
  String get noExerciseFoundMessage =>
      'Essaie un autre nom ou retire les filtres.';

  @override
  String get exercisesLoadErrorTitle => 'Impossible de charger les exercices';

  @override
  String get filtersLabel => 'Filtres';

  @override
  String filtersCountLabel(int count) {
    return 'Filtres ($count)';
  }

  @override
  String get clearAllFiltersTooltip => 'Retirer tous les filtres';

  @override
  String get clearAllAction => 'Tout effacer';

  @override
  String get equipmentSectionTitle => 'Équipement';

  @override
  String get statsLoadErrorTitle => 'Impossible de charger les statistiques';

  @override
  String get frontViewLabel => 'Face';

  @override
  String get backViewLabel => 'Dos';

  @override
  String get byMuscleButton => 'Par muscle';

  @override
  String get frequencyButton => 'Fréquence';

  @override
  String get muscleSeriesListTitle => 'Séries par muscle';

  @override
  String get frequencyOfSeriesTitle => 'Fréquence des séries';

  @override
  String muscleFrequencyTitle(String muscle) {
    return '$muscle, fréquence';
  }

  @override
  String seriesCountAtWeek(String count, String week) {
    return '$count séries · $week';
  }

  @override
  String get backToThisWeek => 'Revenir à cette semaine';

  @override
  String get lowLabel => 'Bas';

  @override
  String get optimalLabel => 'Optimal';

  @override
  String get highLabel => 'Élevé';

  @override
  String get settingsTitle => 'Réglages';

  @override
  String get restTimerSectionTitle => 'Minuteur de repos';

  @override
  String get defaultRestTimeTitle => 'Temps de repos par défaut';

  @override
  String get defaultRestTimeSubtitle =>
      'Pour les exercices sans temps de repos propre';

  @override
  String get noRestLabel => 'Sans repos';

  @override
  String get soundLabel => 'Son';

  @override
  String get atRestEndSubtitle => 'À la fin du repos';

  @override
  String get vibrationLabel => 'Vibration';

  @override
  String get sessionSectionTitle => 'Séance';

  @override
  String get keepScreenOnLabel => 'Garder l\'écran allumé';

  @override
  String get keepScreenOnSubtitle => 'Tant qu\'une séance est en cours';

  @override
  String get appearanceSectionTitle => 'Apparence';

  @override
  String get languageSectionTitle => 'Langue';

  @override
  String get aboutSectionTitle => 'À propos';

  @override
  String get exerciseIllustrationsTitle => 'Illustrations des exercices';

  @override
  String get exerciseIllustrationsSubtitle =>
      'Exercise data by RepDB (repdb.co)';

  @override
  String get restTimeSheetTitle => 'Temps de repos';

  @override
  String get applyToAllSetsLabel =>
      'Appliquer à toutes les séries de l\'exercice';

  @override
  String get saveAsExerciseDefaultLabel =>
      'Enregistrer comme défaut de l\'exercice';

  @override
  String defaultRestChoiceLabel(String seconds) {
    return 'Par défaut ($seconds)';
  }

  @override
  String get permissionCheckErrorTitle =>
      'Impossible de vérifier les autorisations';

  @override
  String get healthAccessTitle => 'Accès à tes données de santé';

  @override
  String get healthAccessMessage =>
      'Autorise l\'accès pour voir tes pas, ta distance, tes calories et ton sommeil, lus depuis Health Connect ou Apple Santé.';

  @override
  String get allowAccessButton => 'Autoriser l\'accès';

  @override
  String get activityLoadErrorTitle => 'Impossible de charger tes données';

  @override
  String get noDataForPeriod => 'Aucune donnée sur cette période.';

  @override
  String stepsValue(String count) {
    return '$count pas';
  }

  @override
  String distanceValueKm(String km) {
    return '$km km';
  }

  @override
  String caloriesValueKcal(String value) {
    return '$value kcal';
  }

  @override
  String get measurementsLoadErrorTitle => 'Impossible de charger les mesures';

  @override
  String get addMeasurementHint =>
      'Ajoute ton poids ou tes tours pour suivre leur évolution.';

  @override
  String get measureButton => 'Mesure';

  @override
  String get smoothedLabel => 'Lissé (7 j)';

  @override
  String get rawLabel => 'Brut';

  @override
  String get deltaInThirtyDays => 'en 30 jours';

  @override
  String deltaSinceDate(String date) {
    return 'depuis le $date';
  }

  @override
  String get newMeasurementTitle => 'Nouvelle mesure';

  @override
  String get dateLabel => 'Date';

  @override
  String fieldRangeError(String field, String min, String max, String unit) {
    return '$field : entre $min et $max $unit.';
  }

  @override
  String get atLeastOneValueError => 'Saisis au moins une valeur.';

  @override
  String get circumferencesLabel => 'Tours (cm)';

  @override
  String get greyedValuesHint =>
      'Valeurs grisées = dernière mesure ; seuls les champs remplis comptent.';

  @override
  String get noStatsYetTitle => 'Pas encore de statistiques';

  @override
  String get noStatsYetMessage =>
      'Elles apparaîtront après ta première séance avec cet exercice.';

  @override
  String get exerciseStatsLoadErrorTitle =>
      'Impossible de charger les statistiques';

  @override
  String get noSessionsForPeriod => 'Aucune séance sur cette période.';

  @override
  String get recordsSectionTitle => 'Records';

  @override
  String get recordsByRepsSectionTitle => 'Records par nombre de reps';

  @override
  String get frequencySectionTitle => 'Fréquence';

  @override
  String get sessionsLabel => 'Séances';

  @override
  String get perWeekLabel => 'Par semaine';

  @override
  String perWeekAverage(String value) {
    return '$value en moyenne';
  }

  @override
  String get lastTimeLabel => 'Dernière fois';

  @override
  String volumeValueKg(String value) {
    return '$value kg';
  }

  @override
  String repsValueShort(String count) {
    return '$count reps';
  }

  @override
  String get repsColumnHeader => 'Reps';

  @override
  String get weightColumnHeader => 'Poids';

  @override
  String get dateColumnHeader => 'Date';

  @override
  String get statsScreenTitle => 'Stats';

  @override
  String get statsMusclesTab => 'Muscles';

  @override
  String get statsSessionsTab => 'Séances';

  @override
  String get statsBodyTab => 'Corps';

  @override
  String get statsActivityTab => 'Activité';

  @override
  String get noSessionsYetTitle => 'Pas encore de séance';

  @override
  String get noSessionsYetMessage =>
      'Tes séances terminées apparaîtront ici, semaine par semaine.';

  @override
  String get sessionsLoadErrorTitle => 'Impossible de charger les séances';

  @override
  String get deleteSessionAction => 'Supprimer la séance';

  @override
  String get sessionDeletedMessage => 'Séance supprimée';

  @override
  String get sessionsPerWeekTitle => 'Séances par semaine';

  @override
  String get noSessionThisWeek => 'Aucune séance cette semaine.';

  @override
  String get otherTemplatesLabel => 'Autres';

  @override
  String get undoAction => 'Annuler';

  @override
  String get okAction => 'OK';

  @override
  String get reorderExercisesHint =>
      'Glisse les exercices pour changer leur ordre';

  @override
  String get reduceTooltip => 'Réduire';

  @override
  String get noActiveWorkoutTitle => 'Aucune séance en cours';

  @override
  String get finishAction => 'Terminer';

  @override
  String get discardWorkoutAction => 'Annuler la séance';

  @override
  String get renameWorkoutTitle => 'Nom de la séance';

  @override
  String get noValidatedSetTitle => 'Aucune série validée';

  @override
  String get noValidatedSetMessage =>
      'Valide au moins une série pour terminer la séance, ou abandonne-la.';

  @override
  String get continueWorkoutAction => 'Continuer la séance';

  @override
  String get abandonAction => 'Abandonner';

  @override
  String get unfinishedSetsTitle => 'Séries inachevées';

  @override
  String get unfinishedSetsMessageOne =>
      '1 série est remplie mais pas validée.';

  @override
  String unfinishedSetsMessageMany(int count) {
    return '$count séries sont remplies mais pas validées.';
  }

  @override
  String get discardSetsAction => 'Jeter';

  @override
  String get completeSetsAction => 'Compléter';

  @override
  String get finishWorkoutTitle => 'Terminer la séance ?';

  @override
  String get continueAction => 'Continuer';

  @override
  String get discardWorkoutTitle => 'Annuler la séance ?';

  @override
  String get discardWorkoutMessage =>
      'La séance et toutes ses séries seront supprimées.';

  @override
  String get exerciseOptionsTooltip => 'Options de l\'exercice';

  @override
  String get replaceExerciseAction => 'Remplacer l\'exercice';

  @override
  String get removeFromWorkoutAction => 'Retirer de la séance';

  @override
  String get removeFromTemplateAction => 'Retirer du modèle';

  @override
  String get addSetAction => 'Ajouter une série';

  @override
  String get setColumnHeader => 'Série';

  @override
  String get previousColumnHeader => 'Précédent';

  @override
  String removeExerciseTitle(String name) {
    return 'Retirer « $name » ?';
  }

  @override
  String get removeExerciseMessage =>
      'Ses séries seront supprimées de la séance.';

  @override
  String get removeAction => 'Retirer';

  @override
  String get noteHint => 'Réglage de la machine, sensations…';

  @override
  String get addNoteAction => 'Ajouter une note';

  @override
  String get editNoteAction => 'Modifier la note';

  @override
  String get discardChangesTitle => 'Abandonner les modifications ?';

  @override
  String get newTemplateTitle => 'Nouveau modèle';

  @override
  String get editTemplateTitle => 'Modifier le modèle';

  @override
  String get templateNotFoundTitle => 'Modèle introuvable';

  @override
  String get templateNameFieldLabel => 'Nom du modèle';

  @override
  String get templateNameRequiredError => 'Donne un nom au modèle';

  @override
  String get templateNeedsExerciseError => 'Ajoute au moins un exercice';

  @override
  String get finishedWorkoutTitle => 'Séance terminée';

  @override
  String get durationLabel => 'Durée';

  @override
  String get setsLabel => 'Séries';

  @override
  String templateDiffersMessage(String name) {
    return 'La séance diffère du modèle « $name ».';
  }

  @override
  String templateUpdatedMessage(String name) {
    return 'Modèle « $name » mis à jour';
  }

  @override
  String get updateTemplateAction => 'Mettre à jour le modèle';

  @override
  String get firstTimeWithExercise => 'Première fois avec cet exercice';

  @override
  String get totalRepsLabel => 'Reps au total';

  @override
  String get totalDurationLabel => 'Durée totale';

  @override
  String lastTimeValueLabel(String value) {
    return 'Dernière fois : $value';
  }

  @override
  String get trendUpLabel => 'En hausse';

  @override
  String get trendDownLabel => 'En baisse';

  @override
  String get trendStableLabel => 'Stable';

  @override
  String get repsUnit => 'Reps';

  @override
  String get durationColumnHeader => 'Durée';

  @override
  String get cancelCompletionTooltip => 'Annuler la validation';

  @override
  String get completeSetTooltip => 'Valider la série';

  @override
  String get missingWeightAndRepsError => 'Saisis le poids et les reps';

  @override
  String get missingRepsError => 'Saisis les reps';

  @override
  String get missingDurationError => 'Saisis la durée';

  @override
  String get resumeWorkoutTooltip => 'Reprendre la séance';

  @override
  String get restInProgressTooltip => 'Repos en cours';
}
