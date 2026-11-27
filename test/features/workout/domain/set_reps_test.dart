import 'package:app_muscu/core/database/app_database.dart';
import 'package:app_muscu/features/exercises/domain/exercise_enums.dart';
import 'package:app_muscu/features/workout/domain/set_reps.dart';
import 'package:app_muscu/features/workout/domain/set_rules.dart';
import 'package:app_muscu/features/workout/domain/set_type.dart';
import 'package:app_muscu/features/workout/domain/workout_summary.dart';
import 'package:flutter_test/flutter_test.dart';

final _day = DateTime(2026, 11, 27);

WorkoutSet _set({
  double? kg,
  int? reps,
  int? repsRight,
  int? plannedReps,
  bool done = true,
}) => WorkoutSet(
  id: 's',
  workoutExerciseId: 'we',
  position: 0,
  setType: SetType.normal,
  weightKg: kg,
  reps: reps,
  repsRight: repsRight,
  plannedReps: plannedReps,
  completedAt: done ? _day : null,
);

void main() {
  group('un côté à la fois (D73)', () {
    test('volume : les deux côtés ; records : le meilleur côté', () {
      final set = _set(kg: 20, reps: 10, repsRight: 8);
      expect(repsTotal(set), 18);
      expect(repsBest(set), 10);
      expect(setVolumeKg(set, TrackingType.weightReps), 360);
    });

    test('sans côté droit : les reps tout court', () {
      final set = _set(kg: 80, reps: 8);
      expect(repsTotal(set), 8);
      expect(repsBest(set), 8);
      expect(setVolumeKg(set, TrackingType.weightReps), 640);
    });

    test('prête à valider seulement avec les deux côtés', () {
      final left = _set(kg: 20, reps: 10, done: false);
      expect(isSetReady(left, TrackingType.weightReps), isTrue);
      expect(
        isSetReady(left, TrackingType.weightReps, unilateral: true),
        isFalse,
      );
      final both = _set(kg: 20, reps: 10, repsRight: 9, done: false);
      expect(
        isSetReady(both, TrackingType.weightReps, unilateral: true),
        isTrue,
      );
    });

    test('valeurs grisées : le modèle prévoit des reps par côté', () {
      final planned = placeholdersOf(_set(plannedReps: 12, done: false), null);
      expect(planned.reps, 12);
      expect(planned.repsRight, 12);
      final fromLast = placeholdersOf(
        _set(done: false),
        _set(kg: 20, reps: 10, repsRight: 9),
      );
      expect(fromLast.reps, 10);
      expect(fromLast.repsRight, 9);
    });
  });
}
