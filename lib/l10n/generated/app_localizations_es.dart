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
  String get equipmentBarbell => 'Barra';

  @override
  String get equipmentDumbbell => 'Mancuernas';

  @override
  String get equipmentMachine => 'Máquina';

  @override
  String get equipmentCable => 'Polea';

  @override
  String get equipmentKettlebell => 'Kettlebell';

  @override
  String get equipmentBodyweight => 'Peso corporal';

  @override
  String get equipmentBand => 'Banda elástica';

  @override
  String get equipmentOther => 'Otro';

  @override
  String get bodyPartChest => 'Pecho';

  @override
  String get bodyPartTrapeziusUpper => 'Trapecio superior';

  @override
  String get bodyPartTrapeziusLower => 'Trapecio inferior';

  @override
  String get bodyPartLats => 'Dorsales';

  @override
  String get bodyPartLowerBack => 'Lumbares';

  @override
  String get bodyPartShoulders => 'Hombros';

  @override
  String get bodyPartBiceps => 'Bíceps';

  @override
  String get bodyPartTriceps => 'Tríceps';

  @override
  String get bodyPartForearms => 'Antebrazos';

  @override
  String get bodyPartAbs => 'Abdominales';

  @override
  String get bodyPartObliques => 'Oblicuos';

  @override
  String get bodyPartQuads => 'Cuádriceps';

  @override
  String get bodyPartAdductors => 'Aductores';

  @override
  String get bodyPartHamstrings => 'Isquiotibiales';

  @override
  String get bodyPartGlutes => 'Glúteos';

  @override
  String get bodyPartCalves => 'Pantorrillas';

  @override
  String get bodyPartFullBody => 'Cuerpo completo';

  @override
  String get bodyPartCardio => 'Cardio';

  @override
  String get bodyPartOther => 'Otro';

  @override
  String get trackingTypeWeightReps => 'Peso + repeticiones';

  @override
  String get trackingTypeReps => 'Solo repeticiones';

  @override
  String get trackingTypeDuration => 'Duración';

  @override
  String get statsPeriodDays7 => '7 d';

  @override
  String get statsPeriodDays30 => '30 d';

  @override
  String get statsPeriodMonth1 => '1 mes';

  @override
  String get statsPeriodMonths3 => '3 meses';

  @override
  String get statsPeriodYear1 => '1 año';

  @override
  String get statsPeriodAll => 'Todo';

  @override
  String get measurementWeight => 'Peso';

  @override
  String get measurementBodyFat => 'Grasa corporal';

  @override
  String get measurementMuscleMass => 'Masa muscular';

  @override
  String get measurementNeck => 'Cuello';

  @override
  String get measurementChest => 'Pecho';

  @override
  String get measurementArm => 'Brazo';

  @override
  String get measurementForearm => 'Antebrazo';

  @override
  String get measurementWaist => 'Cintura';

  @override
  String get measurementHips => 'Caderas';

  @override
  String get measurementGlutes => 'Glúteos';

  @override
  String get measurementThigh => 'Muslo';

  @override
  String get measurementCalf => 'Pantorrilla';

  @override
  String get metricOneRepMax => '1RM estimado';

  @override
  String get metricMaxWeight => 'Peso máximo';

  @override
  String get metricVolume => 'Volumen';

  @override
  String get metricMaxReps => 'Repeticiones máx.';

  @override
  String get metricTotalReps => 'Repeticiones totales';

  @override
  String get metricMaxDuration => 'Duración máx.';

  @override
  String get metricTotalDuration => 'Duración total';

  @override
  String get recordOneRepMax => '1RM estimado';

  @override
  String get recordMaxWeight => 'Peso máximo';

  @override
  String get recordBestSetVolume => 'Mejor serie';

  @override
  String get recordSessionVolume => 'Mejor volumen';

  @override
  String get recordMaxReps => 'Máx. repeticiones en una serie';

  @override
  String get recordSessionReps => 'Máx. repeticiones en un entreno';

  @override
  String get recordMaxDuration => 'Duración máx. de una serie';

  @override
  String get recordSessionDuration => 'Duración máx. en un entreno';

  @override
  String get themeSystem => 'Sistema';

  @override
  String get themeLight => 'Claro';

  @override
  String get themeDark => 'Oscuro';

  @override
  String get activityMetricSteps => 'Pasos';

  @override
  String get activityMetricDistance => 'Distancia';

  @override
  String get activityMetricCalories => 'Calorías';

  @override
  String get activityMetricSleep => 'Sueño';

  @override
  String get exerciseNotFoundTitle => 'Ejercicio no encontrado';

  @override
  String get genericErrorTitle => 'Error';

  @override
  String get moreOptionsTooltip => 'Más opciones';

  @override
  String get aboutTab => 'Acerca de';

  @override
  String get historyTab => 'Historial';

  @override
  String get statsTab => 'Estadísticas';

  @override
  String deleteExerciseTitle(String name) {
    return '¿Eliminar «$name»?';
  }

  @override
  String get deleteExerciseMessage =>
      'Desaparecerá de la biblioteca, pero seguirá visible en los entrenos y plantillas que lo usan.';

  @override
  String get bodyPartFieldLabel => 'Grupo muscular';

  @override
  String get newVariantTitle => 'Nueva variante';

  @override
  String variantOfLabel(String name) {
    return 'Variante de «$name»';
  }

  @override
  String get variantLabelFieldLabel => 'Nombre de la variante';

  @override
  String get variantLabelHint => 'p. ej. Polea, Máquina, Agarre ancho';

  @override
  String get variantLabelRequired => 'Ponle un nombre a la variante';

  @override
  String get duplicateVariantLabelError =>
      'Esta familia ya tiene una variante con este nombre';

  @override
  String get addVariantTooltip => 'Añadir una variante';

  @override
  String get standardVariantLabel => 'Estándar';

  @override
  String get leftSideShort => 'I';

  @override
  String get rightSideShort => 'D';

  @override
  String get unilateralSwitchLabel => 'Un lado a la vez';

  @override
  String get unilateralSwitchHint =>
      'Un brazo o una pierna: cada serie se anota peso | I | D';

  @override
  String get musclesSectionTitle => 'Músculos';

  @override
  String get secondaryMusclesLabel => 'Músculos secundarios';

  @override
  String get equipmentFieldLabel => 'Categoría';

  @override
  String get noteSectionTitle => 'Nota';

  @override
  String get noNote => 'Sin nota';

  @override
  String get instructionsSectionTitle => 'Instrucciones';

  @override
  String get noInstructions => 'Sin instrucciones.';

  @override
  String get preferencesSectionTitle => 'Preferencias';

  @override
  String get unitLabel => 'Unidad';

  @override
  String get restTimerLabel => 'Temporizador de descanso';

  @override
  String get globalSetting => 'Ajuste global';

  @override
  String get disabledLabel => 'Desactivado';

  @override
  String get noHistoryTitle => 'Todavía no hay historial';

  @override
  String get noHistoryMessage =>
      'Tus entrenos con este ejercicio aparecerán aquí.';

  @override
  String get historyLoadErrorTitle => 'No se pudo cargar el historial';

  @override
  String get bestSetSemanticLabel => 'Mejor serie';

  @override
  String get saveAction => 'Guardar';

  @override
  String get editExerciseTitle => 'Editar ejercicio';

  @override
  String get newExerciseTitle => 'Nuevo ejercicio';

  @override
  String get nameFieldLabel => 'Nombre';

  @override
  String get nameRequired => 'El nombre es obligatorio';

  @override
  String get secondaryMusclesOptionalLabel => 'Músculos secundarios (opcional)';

  @override
  String get chooseBodyPart => 'Elige un grupo muscular';

  @override
  String get chooseEquipment => 'Elige una categoría';

  @override
  String get trackingTypeFieldLabel => 'Tipo de seguimiento';

  @override
  String get instructionsOptionalLabel => 'Instrucciones (opcional)';

  @override
  String get takePhotoAction => 'Hacer una foto';

  @override
  String get changePhotoAction => 'Cambiar foto';

  @override
  String get removePhotoTooltip => 'Quitar foto';

  @override
  String get duplicateNameError => 'Ya existe un ejercicio con ese nombre';

  @override
  String get exercisesTab => 'Ejercicios';

  @override
  String get addExercisesTitle => 'Añadir ejercicios';

  @override
  String get addAction => 'Añadir';

  @override
  String addCountAction(int count) {
    return 'Añadir ($count)';
  }

  @override
  String get newExerciseTooltip => 'Nuevo ejercicio';

  @override
  String get searchExercisePlaceholder => 'Buscar un ejercicio';

  @override
  String get clearSearchTooltip => 'Borrar búsqueda';

  @override
  String get noExerciseFoundTitle => 'Ningún ejercicio encontrado';

  @override
  String get noExerciseFoundMessage =>
      'Prueba otro nombre o quita los filtros.';

  @override
  String get exercisesLoadErrorTitle => 'No se pudieron cargar los ejercicios';

  @override
  String get filtersLabel => 'Filtros';

  @override
  String filtersCountLabel(int count) {
    return 'Filtros ($count)';
  }

  @override
  String get clearAllFiltersTooltip => 'Quitar todos los filtros';

  @override
  String get clearAllAction => 'Borrar todo';

  @override
  String get equipmentSectionTitle => 'Equipamiento';

  @override
  String get statsLoadErrorTitle => 'No se pudieron cargar las estadísticas';

  @override
  String get frontViewLabel => 'Frente';

  @override
  String get backViewLabel => 'Espalda';

  @override
  String get byMuscleButton => 'Por músculo';

  @override
  String get frequencyButton => 'Frecuencia';

  @override
  String get muscleSeriesListTitle => 'Series por músculo';

  @override
  String get frequencyOfSeriesTitle => 'Frecuencia de series';

  @override
  String muscleFrequencyTitle(String muscle) {
    return '$muscle, frecuencia';
  }

  @override
  String seriesCountAtWeek(String count, String week) {
    return '$count series · $week';
  }

  @override
  String get backToThisWeek => 'Volver a esta semana';

  @override
  String get lowLabel => 'Bajo';

  @override
  String get optimalLabel => 'Óptimo';

  @override
  String get highLabel => 'Alto';

  @override
  String get settingsTitle => 'Ajustes';

  @override
  String get restTimerSectionTitle => 'Temporizador de descanso';

  @override
  String get defaultRestTimeTitle => 'Tiempo de descanso por defecto';

  @override
  String get defaultRestTimeSubtitle =>
      'Para ejercicios sin tiempo de descanso propio';

  @override
  String get noRestLabel => 'Sin descanso';

  @override
  String get soundLabel => 'Sonido';

  @override
  String get atRestEndSubtitle => 'Al final del descanso';

  @override
  String get vibrationLabel => 'Vibración';

  @override
  String get sessionSectionTitle => 'Entreno';

  @override
  String get keepScreenOnLabel => 'Mantener la pantalla encendida';

  @override
  String get keepScreenOnSubtitle => 'Mientras un entreno esté en curso';

  @override
  String get appearanceSectionTitle => 'Apariencia';

  @override
  String get languageSectionTitle => 'Idioma';

  @override
  String get aboutSectionTitle => 'Acerca de';

  @override
  String get exerciseIllustrationsTitle => 'Ilustraciones de ejercicios';

  @override
  String get exerciseIllustrationsSubtitle =>
      'Exercise data by RepDB (repdb.co)';

  @override
  String get restTimeSheetTitle => 'Tiempo de descanso';

  @override
  String get applyToAllSetsLabel => 'Aplicar a todas las series del ejercicio';

  @override
  String get saveAsExerciseDefaultLabel =>
      'Guardar como valor por defecto del ejercicio';

  @override
  String defaultRestChoiceLabel(String seconds) {
    return 'Por defecto ($seconds)';
  }

  @override
  String get permissionCheckErrorTitle =>
      'No se pudieron comprobar los permisos';

  @override
  String get healthAccessTitle => 'Acceso a tus datos de salud';

  @override
  String get healthAccessMessage =>
      'Autoriza el acceso para ver tus pasos, distancia, calorías y sueño, leídos desde Health Connect o Apple Salud.';

  @override
  String get allowAccessButton => 'Autorizar el acceso';

  @override
  String get activityLoadErrorTitle => 'No se pudieron cargar tus datos';

  @override
  String get noDataForPeriod => 'Ningún dato en este periodo.';

  @override
  String stepsValue(String count) {
    return '$count pasos';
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
  String get measurementsLoadErrorTitle => 'No se pudieron cargar las medidas';

  @override
  String get addMeasurementHint =>
      'Añade tu peso o tus medidas para seguir su evolución.';

  @override
  String get measureButton => 'Medida';

  @override
  String get smoothedLabel => 'Suavizado (7 d)';

  @override
  String get rawLabel => 'Sin suavizar';

  @override
  String get deltaInThirtyDays => 'en 30 días';

  @override
  String deltaSinceDate(String date) {
    return 'desde el $date';
  }

  @override
  String get newMeasurementTitle => 'Nueva medida';

  @override
  String get dateLabel => 'Fecha';

  @override
  String fieldRangeError(String field, String min, String max, String unit) {
    return '$field: entre $min y $max $unit.';
  }

  @override
  String get atLeastOneValueError => 'Introduce al menos un valor.';

  @override
  String get circumferencesLabel => 'Contornos (cm)';

  @override
  String get greyedValuesHint =>
      'Valores en gris = última medida; solo cuentan los campos rellenados.';

  @override
  String get noStatsYetTitle => 'Todavía no hay estadísticas';

  @override
  String get noStatsYetMessage =>
      'Aparecerán después de tu primer entreno con este ejercicio.';

  @override
  String get exerciseStatsLoadErrorTitle =>
      'No se pudieron cargar las estadísticas';

  @override
  String get noSessionsForPeriod => 'Ningún entreno en este periodo.';

  @override
  String get recordsSectionTitle => 'Récords';

  @override
  String get recordsByRepsSectionTitle => 'Récords por número de repeticiones';

  @override
  String get frequencySectionTitle => 'Frecuencia';

  @override
  String get sessionsLabel => 'Entrenos';

  @override
  String get perWeekLabel => 'Por semana';

  @override
  String perWeekAverage(String value) {
    return '$value de media';
  }

  @override
  String get lastTimeLabel => 'Última vez';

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
  String get weightColumnHeader => 'Peso';

  @override
  String get dateColumnHeader => 'Fecha';

  @override
  String get statsScreenTitle => 'Estadísticas';

  @override
  String get statsMusclesTab => 'Músculos';

  @override
  String get statsSessionsTab => 'Entrenos';

  @override
  String get statsBodyTab => 'Cuerpo';

  @override
  String get statsActivityTab => 'Actividad';

  @override
  String get noSessionsYetTitle => 'Todavía no hay entrenos';

  @override
  String get noSessionsYetMessage =>
      'Tus entrenos terminados aparecerán aquí, semana a semana.';

  @override
  String get sessionsLoadErrorTitle => 'No se pudieron cargar los entrenos';

  @override
  String get deleteSessionAction => 'Eliminar el entreno';

  @override
  String get sessionDeletedMessage => 'Entreno eliminado';

  @override
  String get sessionsPerWeekTitle => 'Entrenos por semana';

  @override
  String get noSessionThisWeek => 'Ningún entreno esta semana.';

  @override
  String get otherTemplatesLabel => 'Otros';

  @override
  String get undoAction => 'Deshacer';

  @override
  String get okAction => 'Aceptar';

  @override
  String get reorderExercisesHint =>
      'Arrastra los ejercicios para reordenarlos';

  @override
  String get reduceTooltip => 'Minimizar';

  @override
  String get noActiveWorkoutTitle => 'Ningún entreno en curso';

  @override
  String get finishAction => 'Terminar';

  @override
  String get discardWorkoutAction => 'Cancelar el entreno';

  @override
  String get renameWorkoutTitle => 'Nombre del entreno';

  @override
  String get noValidatedSetTitle => 'Ninguna serie validada';

  @override
  String get noValidatedSetMessage =>
      'Valida al menos una serie para terminar el entreno, o cancélalo.';

  @override
  String get continueWorkoutAction => 'Continuar el entreno';

  @override
  String get abandonAction => 'Abandonar';

  @override
  String get unfinishedSetsTitle => 'Series sin terminar';

  @override
  String get unfinishedSetsMessageOne =>
      '1 serie está rellenada pero no validada.';

  @override
  String unfinishedSetsMessageMany(int count) {
    return '$count series están rellenadas pero no validadas.';
  }

  @override
  String get discardSetsAction => 'Descartar';

  @override
  String get completeSetsAction => 'Completar';

  @override
  String get finishWorkoutTitle => '¿Terminar el entreno?';

  @override
  String get continueAction => 'Continuar';

  @override
  String get discardWorkoutTitle => '¿Cancelar el entreno?';

  @override
  String get discardWorkoutMessage =>
      'El entreno y todas sus series se eliminarán.';

  @override
  String get exerciseOptionsTooltip => 'Opciones del ejercicio';

  @override
  String get replaceExerciseAction => 'Sustituir el ejercicio';

  @override
  String get removeFromWorkoutAction => 'Quitar del entreno';

  @override
  String get removeFromTemplateAction => 'Quitar de la plantilla';

  @override
  String get addSetAction => 'Añadir una serie';

  @override
  String get setColumnHeader => 'Serie';

  @override
  String get previousColumnHeader => 'Anterior';

  @override
  String removeExerciseTitle(String name) {
    return '¿Quitar «$name»?';
  }

  @override
  String get removeExerciseMessage => 'Sus series se eliminarán del entreno.';

  @override
  String get removeAction => 'Quitar';

  @override
  String get noteHint => 'Ajuste de la máquina, sensaciones…';

  @override
  String get addNoteAction => 'Añadir una nota';

  @override
  String get editNoteAction => 'Editar la nota';

  @override
  String get discardChangesTitle => '¿Descartar los cambios?';

  @override
  String get newTemplateTitle => 'Nueva plantilla';

  @override
  String get editTemplateTitle => 'Editar la plantilla';

  @override
  String get templateNotFoundTitle => 'Plantilla no encontrada';

  @override
  String get templateNameFieldLabel => 'Nombre de la plantilla';

  @override
  String get templateNameRequiredError => 'Ponle un nombre a la plantilla';

  @override
  String get templateNeedsExerciseError => 'Añade al menos un ejercicio';

  @override
  String get finishedWorkoutTitle => 'Entreno terminado';

  @override
  String get durationLabel => 'Duración';

  @override
  String get setsLabel => 'Series';

  @override
  String templateDiffersMessage(String name) {
    return 'El entreno difiere de la plantilla «$name».';
  }

  @override
  String templateUpdatedMessage(String name) {
    return 'Plantilla «$name» actualizada';
  }

  @override
  String get updateTemplateAction => 'Actualizar la plantilla';

  @override
  String get firstTimeWithExercise => 'Primera vez con este ejercicio';

  @override
  String get totalRepsLabel => 'Reps totales';

  @override
  String get totalDurationLabel => 'Duración total';

  @override
  String lastTimeValueLabel(String value) {
    return 'Última vez: $value';
  }

  @override
  String get trendUpLabel => 'Subiendo';

  @override
  String get trendDownLabel => 'Bajando';

  @override
  String get trendStableLabel => 'Estable';

  @override
  String get repsUnit => 'Reps';

  @override
  String get durationColumnHeader => 'Duración';

  @override
  String get cancelCompletionTooltip => 'Anular la validación';

  @override
  String get completeSetTooltip => 'Validar la serie';

  @override
  String get missingWeightAndRepsError => 'Introduce el peso y las reps';

  @override
  String get missingRepsError => 'Introduce las reps';

  @override
  String get missingDurationError => 'Introduce la duración';

  @override
  String get resumeWorkoutTooltip => 'Reanudar el entreno';

  @override
  String get restInProgressTooltip => 'Descanso en curso';
}
