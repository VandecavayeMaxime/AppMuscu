// Muscles pondérés d'un exercice (D76) : chaque muscle a un degré
// d'implication, 0 (non sollicité) à 100 % (principal).

import 'exercise_enums.dart';

/// Les niveaux d'implication possibles, en pourcentage (D76). 0 = muscle non
/// sollicité (absent de la carte des poids).
const muscleWeightLevels = [0, 25, 50, 75, 100];

/// Implication du groupe principal d'un exercice.
const mainMuscleWeight = 100;

/// Implication d'un muscle secondaire, dans l'ancien modèle « principal /
/// secondaires » (RG-17 avant D76 : une série comptait ½ pour lui).
const secondaryMuscleWeight = 50;

/// Poids d'un exercice décrit à l'ancienne : [main] à 100 %, chaque muscle de
/// [secondary] à 50 % (conversion de la v20, formulaire d'exercice).
Map<BodyPart, int> weightsFromMainAndSecondary(
  BodyPart main,
  Iterable<BodyPart> secondary,
) => {
  for (final part in secondary)
    if (part != main) part: secondaryMuscleWeight,
  main: mainMuscleWeight,
};

/// Les muscles autres que [main] qui ont un poids, du plus au moins sollicité
/// (en cas d'égalité, l'ordre de [BodyPart]).
List<MapEntry<BodyPart, int>> otherMuscles(
  Map<BodyPart, int> weights,
  BodyPart main,
) {
  final entries =
      weights.entries.where((e) => e.key != main && e.value > 0).toList()
        ..sort((a, b) {
          final byWeight = b.value.compareTo(a.value);
          return byWeight != 0 ? byWeight : a.key.index.compareTo(b.key.index);
        });
  return entries;
}
