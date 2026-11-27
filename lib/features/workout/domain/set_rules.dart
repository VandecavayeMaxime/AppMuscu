import '../../../core/database/app_database.dart';
import '../../exercises/domain/exercise_enums.dart';

/// Aucune valeur saisie : la série est supprimée sans question à la fin de
/// la séance (WO-17).
bool isSetEmpty(WorkoutSet set) =>
    set.weightKg == null &&
    set.reps == null &&
    set.repsRight == null &&
    set.durationSeconds == null;

/// Toutes les valeurs requises par le type de suivi sont saisies : la série
/// peut être validée telle quelle (« Tout valider », WO-17). Un côté à la
/// fois ([unilateral], D73) : les reps des deux côtés.
bool isSetReady(
  WorkoutSet set,
  TrackingType trackingType, {
  bool unilateral = false,
}) {
  final repsReady = set.reps != null && (!unilateral || set.repsRight != null);
  return switch (trackingType) {
    TrackingType.weightReps => set.weightKg != null && repsReady,
    TrackingType.reps => repsReady,
    TrackingType.duration => set.durationSeconds != null,
  };
}

/// Valeurs grisées d'une série ; [repsRight] : côté droit d'un exercice fait
/// un côté à la fois (D73).
typedef SetPlaceholders = ({
  double? weightKg,
  int? reps,
  int? repsRight,
  int? durationSeconds,
});

/// Valeurs grisées des champs d'une série (RG-11), champ par champ : celle
/// prévue par le modèle, sinon celle de la même série la dernière fois
/// ([previous], colonne « Précédent »), sinon rien. Valider une série sans
/// rien saisir reprend ces valeurs (WO-08).
SetPlaceholders placeholdersOf(WorkoutSet set, WorkoutSet? previous) => (
  weightKg: set.plannedWeightKg ?? previous?.weightKg,
  reps: set.plannedReps ?? previous?.reps,
  // Le côté droit prévu par le modèle (ou ses reps, pour un modèle d'avant
  // le côté droit) ; sinon celui de la dernière fois (ou ses reps, si
  // l'exercice ne se faisait pas encore un côté à la fois).
  repsRight:
      set.plannedRepsRight ??
      set.plannedReps ??
      previous?.repsRight ??
      previous?.reps,
  durationSeconds: set.plannedDurationSeconds ?? previous?.durationSeconds,
);

/// [placeholdersOf] pour chaque série de [sets] (même ordre), avec un
/// dernier repli, champ par champ : la valeur (réelle, ou déjà préremplie)
/// de la série d'avant dans la séance en cours — pour qu'une série ajoutée
/// sans équivalent la dernière fois ([previousSets], même rang) reprenne
/// quand même quelque chose plutôt que de rester vide (WO-10).
List<SetPlaceholders> placeholdersOfAll(
  List<WorkoutSet> sets,
  List<WorkoutSet> previousSets,
) {
  final result = <SetPlaceholders>[];
  SetPlaceholders? sessionPrevious;
  for (final (index, set) in sets.indexed) {
    final previous = index < previousSets.length ? previousSets[index] : null;
    final base = placeholdersOf(set, previous);
    final placeholder = (
      weightKg: base.weightKg ?? sessionPrevious?.weightKg,
      reps: base.reps ?? sessionPrevious?.reps,
      repsRight: base.repsRight ?? sessionPrevious?.repsRight,
      durationSeconds: base.durationSeconds ?? sessionPrevious?.durationSeconds,
    );
    result.add(placeholder);
    sessionPrevious = (
      weightKg: set.weightKg ?? placeholder.weightKg,
      reps: set.reps ?? placeholder.reps,
      repsRight: set.repsRight ?? placeholder.repsRight,
      durationSeconds: set.durationSeconds ?? placeholder.durationSeconds,
    );
  }
  return result;
}
