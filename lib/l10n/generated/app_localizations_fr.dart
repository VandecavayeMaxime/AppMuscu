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
  String templateLimitMessage(int limit) {
    return 'Tu as déjà $limit modèles : débloque la version Pro pour en créer autant que tu veux.';
  }

  @override
  String get proFeatureTitle => 'Fonctionnalité Pro';

  @override
  String unlockProButton(String price) {
    return 'Débloquer ($price)';
  }
}
