// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get workoutTab => 'Workout';

  @override
  String get templatesTitle => 'Templates';

  @override
  String get newTemplate => 'New';

  @override
  String get noTemplatesTitle => 'No templates yet';

  @override
  String get noTemplatesMessage =>
      'A template remembers your exercises and sets, to start a workout in two taps.';

  @override
  String get reorderTemplatesHint => 'Drag templates to reorder them';

  @override
  String get neverUsed => 'Never used';

  @override
  String get templateOptionsTooltip => 'Template options';

  @override
  String get editAction => 'Edit';

  @override
  String get duplicateAction => 'Duplicate';

  @override
  String get reorderAction => 'Reorder';

  @override
  String get deleteAction => 'Delete';

  @override
  String get cancelAction => 'Cancel';

  @override
  String get startWorkoutButton => 'Start workout';

  @override
  String get workoutAlreadyActiveTitle => 'A workout is already in progress';

  @override
  String workoutAlreadyActiveMessage(String name) {
    return '“$name” isn\'t finished yet.';
  }

  @override
  String get discardAndStart => 'Discard it and start';

  @override
  String get resumeActiveWorkout => 'Resume current workout';

  @override
  String deleteTemplateTitle(String name) {
    return 'Delete “$name”?';
  }

  @override
  String get deleteTemplateMessage =>
      'Workouts already done with this template are kept.';

  @override
  String get equipmentBarbell => 'Barbell';

  @override
  String get equipmentDumbbell => 'Dumbbells';

  @override
  String get equipmentMachine => 'Machine';

  @override
  String get equipmentCable => 'Cable';

  @override
  String get equipmentKettlebell => 'Kettlebell';

  @override
  String get equipmentBodyweight => 'Bodyweight';

  @override
  String get equipmentBand => 'Band';

  @override
  String get equipmentOther => 'Other';

  @override
  String get bodyPartChest => 'Chest';

  @override
  String get bodyPartTrapeziusUpper => 'Upper traps';

  @override
  String get bodyPartTrapeziusLower => 'Lower traps';

  @override
  String get bodyPartLats => 'Lats';

  @override
  String get bodyPartLowerBack => 'Lower back';

  @override
  String get bodyPartShoulders => 'Shoulders';

  @override
  String get bodyPartBiceps => 'Biceps';

  @override
  String get bodyPartTriceps => 'Triceps';

  @override
  String get bodyPartForearms => 'Forearms';

  @override
  String get bodyPartAbs => 'Abs';

  @override
  String get bodyPartObliques => 'Obliques';

  @override
  String get bodyPartQuads => 'Quads';

  @override
  String get bodyPartAdductors => 'Adductors';

  @override
  String get bodyPartHamstrings => 'Hamstrings';

  @override
  String get bodyPartGlutes => 'Glutes';

  @override
  String get bodyPartCalves => 'Calves';

  @override
  String get bodyPartFullBody => 'Full body';

  @override
  String get bodyPartCardio => 'Cardio';

  @override
  String get bodyPartOther => 'Other';

  @override
  String get trackingTypeWeightReps => 'Weight + reps';

  @override
  String get trackingTypeReps => 'Reps only';

  @override
  String get trackingTypeDuration => 'Duration';

  @override
  String get statsPeriodDays7 => '7 d';

  @override
  String get statsPeriodDays30 => '30 d';

  @override
  String get statsPeriodMonth1 => '1 mo';

  @override
  String get statsPeriodMonths3 => '3 mo';

  @override
  String get statsPeriodYear1 => '1 yr';

  @override
  String get statsPeriodAll => 'All';

  @override
  String get measurementWeight => 'Weight';

  @override
  String get measurementBodyFat => 'Body fat';

  @override
  String get measurementMuscleMass => 'Muscle mass';

  @override
  String get measurementNeck => 'Neck';

  @override
  String get measurementChest => 'Chest';

  @override
  String get measurementArm => 'Arm';

  @override
  String get measurementForearm => 'Forearm';

  @override
  String get measurementWaist => 'Waist';

  @override
  String get measurementHips => 'Hips';

  @override
  String get measurementGlutes => 'Glutes';

  @override
  String get measurementThigh => 'Thigh';

  @override
  String get measurementCalf => 'Calf';

  @override
  String get metricOneRepMax => 'Estimated 1RM';

  @override
  String get metricMaxWeight => 'Max weight';

  @override
  String get metricVolume => 'Volume';

  @override
  String get metricMaxReps => 'Max reps';

  @override
  String get metricTotalReps => 'Total reps';

  @override
  String get metricMaxDuration => 'Max duration';

  @override
  String get metricTotalDuration => 'Total duration';

  @override
  String get recordOneRepMax => 'Estimated 1RM';

  @override
  String get recordMaxWeight => 'Max weight';

  @override
  String get recordBestSetVolume => 'Best set';

  @override
  String get recordSessionVolume => 'Best volume';

  @override
  String get recordMaxReps => 'Max reps in one set';

  @override
  String get recordSessionReps => 'Max reps in one workout';

  @override
  String get recordMaxDuration => 'Max duration of a set';

  @override
  String get recordSessionDuration => 'Max duration in one workout';

  @override
  String get themeSystem => 'System';

  @override
  String get themeLight => 'Light';

  @override
  String get themeDark => 'Dark';

  @override
  String get activityMetricSteps => 'Steps';

  @override
  String get activityMetricDistance => 'Distance';

  @override
  String get activityMetricCalories => 'Calories';

  @override
  String get activityMetricSleep => 'Sleep';

  @override
  String get exerciseNotFoundTitle => 'Exercise not found';

  @override
  String get genericErrorTitle => 'Error';

  @override
  String get moreOptionsTooltip => 'More options';

  @override
  String get aboutTab => 'About';

  @override
  String get historyTab => 'History';

  @override
  String get statsTab => 'Stats';

  @override
  String deleteExerciseTitle(String name) {
    return 'Delete “$name”?';
  }

  @override
  String get deleteExerciseMessage =>
      'It will disappear from the library, but stay visible in workouts and templates that use it.';

  @override
  String get bodyPartFieldLabel => 'Muscle group';

  @override
  String get newVariantTitle => 'New variant';

  @override
  String variantOfLabel(String name) {
    return 'Variant of “$name”';
  }

  @override
  String get variantLabelFieldLabel => 'Variant label';

  @override
  String get variantLabelHint => 'e.g. Cable, Machine, Wide grip';

  @override
  String get variantLabelRequired => 'Give the variant a label';

  @override
  String get duplicateVariantLabelError =>
      'This family already has a variant with this name';

  @override
  String get addVariantTooltip => 'Add a variant';

  @override
  String get standardVariantLabel => 'Standard';

  @override
  String get leftSideShort => 'L';

  @override
  String get rightSideShort => 'R';

  @override
  String get unilateralSwitchLabel => 'One side at a time';

  @override
  String get unilateralSwitchHint =>
      'One arm or leg: each set is logged weight | L | R';

  @override
  String get musclesSectionTitle => 'Muscles';

  @override
  String get secondaryMusclesLabel => 'Secondary muscles';

  @override
  String get equipmentFieldLabel => 'Category';

  @override
  String get noteSectionTitle => 'Note';

  @override
  String get noNote => 'No note';

  @override
  String get instructionsSectionTitle => 'Instructions';

  @override
  String get noInstructions => 'No instructions.';

  @override
  String get preferencesSectionTitle => 'Preferences';

  @override
  String get unitLabel => 'Unit';

  @override
  String get restTimerLabel => 'Rest timer';

  @override
  String get globalSetting => 'Global setting';

  @override
  String get disabledLabel => 'Disabled';

  @override
  String get noHistoryTitle => 'No history yet';

  @override
  String get noHistoryMessage =>
      'Your workouts with this exercise will show up here.';

  @override
  String get historyLoadErrorTitle => 'Couldn\'t load history';

  @override
  String get bestSetSemanticLabel => 'Best set';

  @override
  String get saveAction => 'Save';

  @override
  String get editExerciseTitle => 'Edit exercise';

  @override
  String get newExerciseTitle => 'New exercise';

  @override
  String get nameFieldLabel => 'Name';

  @override
  String get nameRequired => 'Name is required';

  @override
  String get secondaryMusclesOptionalLabel => 'Secondary muscles (optional)';

  @override
  String get chooseBodyPart => 'Choose a muscle group';

  @override
  String get chooseEquipment => 'Choose a category';

  @override
  String get trackingTypeFieldLabel => 'Tracking type';

  @override
  String get instructionsOptionalLabel => 'Instructions (optional)';

  @override
  String get takePhotoAction => 'Take a photo';

  @override
  String get changePhotoAction => 'Change photo';

  @override
  String get removePhotoTooltip => 'Remove photo';

  @override
  String get duplicateNameError => 'An exercise already has that name';

  @override
  String get exercisesTab => 'Exercises';

  @override
  String get addExercisesTitle => 'Add exercises';

  @override
  String get addAction => 'Add';

  @override
  String addCountAction(int count) {
    return 'Add ($count)';
  }

  @override
  String get newExerciseTooltip => 'New exercise';

  @override
  String get searchExercisePlaceholder => 'Search an exercise';

  @override
  String get clearSearchTooltip => 'Clear search';

  @override
  String get noExerciseFoundTitle => 'No exercise found';

  @override
  String get noExerciseFoundMessage =>
      'Try another name or remove the filters.';

  @override
  String get exercisesLoadErrorTitle => 'Couldn\'t load exercises';

  @override
  String get filtersLabel => 'Filters';

  @override
  String filtersCountLabel(int count) {
    return 'Filters ($count)';
  }

  @override
  String get clearAllFiltersTooltip => 'Remove all filters';

  @override
  String get clearAllAction => 'Clear all';

  @override
  String get equipmentSectionTitle => 'Equipment';

  @override
  String get statsLoadErrorTitle => 'Couldn\'t load stats';

  @override
  String get frontViewLabel => 'Front';

  @override
  String get backViewLabel => 'Back';

  @override
  String get byMuscleButton => 'By muscle';

  @override
  String get frequencyButton => 'Frequency';

  @override
  String get muscleSeriesListTitle => 'Sets by muscle';

  @override
  String get frequencyOfSeriesTitle => 'Set frequency';

  @override
  String muscleFrequencyTitle(String muscle) {
    return '$muscle, frequency';
  }

  @override
  String seriesCountAtWeek(String count, String week) {
    return '$count sets · $week';
  }

  @override
  String get backToThisWeek => 'Back to this week';

  @override
  String get lowLabel => 'Low';

  @override
  String get optimalLabel => 'Optimal';

  @override
  String get highLabel => 'High';

  @override
  String get settingsTitle => 'Settings';

  @override
  String get restTimerSectionTitle => 'Rest timer';

  @override
  String get defaultRestTimeTitle => 'Default rest time';

  @override
  String get defaultRestTimeSubtitle =>
      'For exercises without their own rest time';

  @override
  String get noRestLabel => 'No rest';

  @override
  String get soundLabel => 'Sound';

  @override
  String get atRestEndSubtitle => 'At the end of rest';

  @override
  String get vibrationLabel => 'Vibration';

  @override
  String get sessionSectionTitle => 'Workout';

  @override
  String get keepScreenOnLabel => 'Keep screen on';

  @override
  String get keepScreenOnSubtitle => 'While a workout is in progress';

  @override
  String get appearanceSectionTitle => 'Appearance';

  @override
  String get languageSectionTitle => 'Language';

  @override
  String get aboutSectionTitle => 'About';

  @override
  String get exerciseIllustrationsTitle => 'Exercise illustrations';

  @override
  String get exerciseIllustrationsSubtitle =>
      'Exercise data by RepDB (repdb.co)';

  @override
  String get restTimeSheetTitle => 'Rest time';

  @override
  String get applyToAllSetsLabel => 'Apply to all sets of the exercise';

  @override
  String get saveAsExerciseDefaultLabel => 'Save as exercise default';

  @override
  String defaultRestChoiceLabel(String seconds) {
    return 'Default ($seconds)';
  }

  @override
  String get permissionCheckErrorTitle => 'Couldn\'t check permissions';

  @override
  String get healthAccessTitle => 'Access your health data';

  @override
  String get healthAccessMessage =>
      'Allow access to see your steps, distance, calories and sleep, read from Health Connect or Apple Health.';

  @override
  String get allowAccessButton => 'Allow access';

  @override
  String get activityLoadErrorTitle => 'Couldn\'t load your data';

  @override
  String get noDataForPeriod => 'No data for this period.';

  @override
  String stepsValue(String count) {
    return '$count steps';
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
  String get measurementsLoadErrorTitle => 'Couldn\'t load measurements';

  @override
  String get addMeasurementHint =>
      'Add your weight or measurements to track their progress.';

  @override
  String get measureButton => 'Measurement';

  @override
  String get smoothedLabel => 'Smoothed (7 d)';

  @override
  String get rawLabel => 'Raw';

  @override
  String get deltaInThirtyDays => 'in 30 days';

  @override
  String deltaSinceDate(String date) {
    return 'since $date';
  }

  @override
  String get newMeasurementTitle => 'New measurement';

  @override
  String get dateLabel => 'Date';

  @override
  String fieldRangeError(String field, String min, String max, String unit) {
    return '$field: between $min and $max $unit.';
  }

  @override
  String get atLeastOneValueError => 'Enter at least one value.';

  @override
  String get circumferencesLabel => 'Measurements (cm)';

  @override
  String get greyedValuesHint =>
      'Greyed values = last measurement; only filled fields count.';

  @override
  String get noStatsYetTitle => 'No stats yet';

  @override
  String get noStatsYetMessage =>
      'They\'ll show up after your first workout with this exercise.';

  @override
  String get exerciseStatsLoadErrorTitle => 'Couldn\'t load stats';

  @override
  String get noSessionsForPeriod => 'No workout in this period.';

  @override
  String get recordsSectionTitle => 'Records';

  @override
  String get recordsByRepsSectionTitle => 'Records by rep count';

  @override
  String get frequencySectionTitle => 'Frequency';

  @override
  String get sessionsLabel => 'Workouts';

  @override
  String get perWeekLabel => 'Per week';

  @override
  String perWeekAverage(String value) {
    return '$value on average';
  }

  @override
  String get lastTimeLabel => 'Last time';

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
  String get weightColumnHeader => 'Weight';

  @override
  String get dateColumnHeader => 'Date';

  @override
  String get statsScreenTitle => 'Stats';

  @override
  String get statsMusclesTab => 'Muscles';

  @override
  String get statsSessionsTab => 'Workouts';

  @override
  String get statsBodyTab => 'Body';

  @override
  String get statsActivityTab => 'Activity';

  @override
  String get noSessionsYetTitle => 'No workout yet';

  @override
  String get noSessionsYetMessage =>
      'Your finished workouts will show up here, week by week.';

  @override
  String get sessionsLoadErrorTitle => 'Couldn\'t load workouts';

  @override
  String get deleteSessionAction => 'Delete workout';

  @override
  String get sessionDeletedMessage => 'Workout deleted';

  @override
  String get sessionsPerWeekTitle => 'Workouts per week';

  @override
  String get noSessionThisWeek => 'No workout this week.';

  @override
  String get otherTemplatesLabel => 'Other';

  @override
  String get undoAction => 'Undo';

  @override
  String get okAction => 'OK';

  @override
  String get reorderExercisesHint => 'Drag exercises to reorder them';

  @override
  String get reduceTooltip => 'Minimize';

  @override
  String get noActiveWorkoutTitle => 'No workout in progress';

  @override
  String get finishAction => 'Finish';

  @override
  String get discardWorkoutAction => 'Discard workout';

  @override
  String get renameWorkoutTitle => 'Workout name';

  @override
  String get noValidatedSetTitle => 'No set validated';

  @override
  String get noValidatedSetMessage =>
      'Validate at least one set to finish the workout, or discard it.';

  @override
  String get continueWorkoutAction => 'Resume workout';

  @override
  String get abandonAction => 'Discard';

  @override
  String get unfinishedSetsTitle => 'Unfinished sets';

  @override
  String get unfinishedSetsMessageOne =>
      '1 set is filled in but not validated.';

  @override
  String unfinishedSetsMessageMany(int count) {
    return '$count sets are filled in but not validated.';
  }

  @override
  String get discardSetsAction => 'Discard';

  @override
  String get completeSetsAction => 'Complete';

  @override
  String get finishWorkoutTitle => 'Finish workout?';

  @override
  String get continueAction => 'Continue';

  @override
  String get discardWorkoutTitle => 'Discard workout?';

  @override
  String get discardWorkoutMessage =>
      'The workout and all its sets will be deleted.';

  @override
  String get exerciseOptionsTooltip => 'Exercise options';

  @override
  String get replaceExerciseAction => 'Replace exercise';

  @override
  String get removeFromWorkoutAction => 'Remove from workout';

  @override
  String get removeFromTemplateAction => 'Remove from template';

  @override
  String get addSetAction => 'Add a set';

  @override
  String get setColumnHeader => 'Set';

  @override
  String get previousColumnHeader => 'Previous';

  @override
  String removeExerciseTitle(String name) {
    return 'Remove \"$name\"?';
  }

  @override
  String get removeExerciseMessage =>
      'Its sets will be removed from the workout.';

  @override
  String get removeAction => 'Remove';

  @override
  String get noteHint => 'Machine setting, how it felt…';

  @override
  String get addNoteAction => 'Add a note';

  @override
  String get editNoteAction => 'Edit note';

  @override
  String get discardChangesTitle => 'Discard changes?';

  @override
  String get newTemplateTitle => 'New template';

  @override
  String get editTemplateTitle => 'Edit template';

  @override
  String get templateNotFoundTitle => 'Template not found';

  @override
  String get templateNameFieldLabel => 'Template name';

  @override
  String get templateNameRequiredError => 'Give the template a name';

  @override
  String get templateNeedsExerciseError => 'Add at least one exercise';

  @override
  String get finishedWorkoutTitle => 'Workout finished';

  @override
  String get durationLabel => 'Duration';

  @override
  String get setsLabel => 'Sets';

  @override
  String templateDiffersMessage(String name) {
    return 'The workout differs from the \"$name\" template.';
  }

  @override
  String templateUpdatedMessage(String name) {
    return '\"$name\" template updated';
  }

  @override
  String get updateTemplateAction => 'Update the template';

  @override
  String get firstTimeWithExercise => 'First time with this exercise';

  @override
  String get totalRepsLabel => 'Total reps';

  @override
  String get totalDurationLabel => 'Total duration';

  @override
  String lastTimeValueLabel(String value) {
    return 'Last time: $value';
  }

  @override
  String get trendUpLabel => 'Up';

  @override
  String get trendDownLabel => 'Down';

  @override
  String get trendStableLabel => 'Stable';

  @override
  String get repsUnit => 'Reps';

  @override
  String get durationColumnHeader => 'Duration';

  @override
  String get cancelCompletionTooltip => 'Undo validation';

  @override
  String get completeSetTooltip => 'Validate set';

  @override
  String get missingWeightAndRepsError => 'Enter the weight and reps';

  @override
  String get missingRepsError => 'Enter the reps';

  @override
  String get missingDurationError => 'Enter the duration';

  @override
  String get resumeWorkoutTooltip => 'Resume workout';

  @override
  String get restInProgressTooltip => 'Rest in progress';
}
