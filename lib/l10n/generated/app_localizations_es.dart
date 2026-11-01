// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Spanish Castilian (`es`).
class AppLocalizationsEs extends AppLocalizations {
  AppLocalizationsEs([String locale = 'es']) : super(locale);

  @override
  String get workoutTab => 'Entreno';

  @override
  String get templatesTitle => 'Plantillas';

  @override
  String get newTemplate => 'Nueva';

  @override
  String get noTemplatesTitle => 'Ninguna plantilla';

  @override
  String get noTemplatesMessage =>
      'Una plantilla guarda tus ejercicios y series para empezar un entreno en dos toques.';

  @override
  String get reorderTemplatesHint =>
      'Arrastra las plantillas para reordenarlas';

  @override
  String get neverUsed => 'Nunca usada';

  @override
  String get templateOptionsTooltip => 'Opciones de la plantilla';

  @override
  String get editAction => 'Editar';

  @override
  String get duplicateAction => 'Duplicar';

  @override
  String get reorderAction => 'Reordenar';

  @override
  String get deleteAction => 'Eliminar';

  @override
  String get cancelAction => 'Cancelar';

  @override
  String get startWorkoutButton => 'Empezar entreno';

  @override
  String get workoutAlreadyActiveTitle => 'Ya hay un entreno en curso';

  @override
  String workoutAlreadyActiveMessage(String name) {
    return '«$name» no ha terminado.';
  }

  @override
  String get discardAndStart => 'Descartarlo y empezar';

  @override
  String get resumeActiveWorkout => 'Reanudar el entreno en curso';

  @override
  String deleteTemplateTitle(String name) {
    return '¿Eliminar «$name»?';
  }

  @override
  String get deleteTemplateMessage =>
      'Los entrenos ya hechos con esta plantilla se conservan.';

  @override
  String templateLimitMessage(int limit) {
    return 'Ya tienes $limit plantillas: desbloquea la versión Pro para crear tantas como quieras.';
  }

  @override
  String get proFeatureTitle => 'Función Pro';

  @override
  String unlockProButton(String price) {
    return 'Desbloquear ($price)';
  }
}
