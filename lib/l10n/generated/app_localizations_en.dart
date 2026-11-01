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
  String templateLimitMessage(int limit) {
    return 'You already have $limit templates: unlock Pro to create as many as you want.';
  }

  @override
  String get proFeatureTitle => 'Pro feature';

  @override
  String unlockProButton(String price) {
    return 'Unlock ($price)';
  }
}
