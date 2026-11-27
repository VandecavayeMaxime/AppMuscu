// Reps d'une série, un côté à la fois ou non (D73). Pour un exercice
// unilatéral, `reps` est le côté gauche et `repsRight` le côté droit ; pour
// les autres, `repsRight` reste `null`.

import 'dart:math';

import '../../../core/database/app_database.dart';

/// Reps des deux côtés additionnées : volume (RG-01), total de reps.
int repsTotal(WorkoutSet set) => (set.reps ?? 0) + (set.repsRight ?? 0);

/// Reps du meilleur côté : records, 1RM estimé, meilleure série.
int repsBest(WorkoutSet set) => max(set.reps ?? 0, set.repsRight ?? 0);
