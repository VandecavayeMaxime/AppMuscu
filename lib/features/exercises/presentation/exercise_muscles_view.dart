import 'package:material_ui/material_ui.dart';

import '../../stats/presentation/body_silhouette.dart';
import '../domain/exercise_enums.dart';
import 'exercise_enum_labels.dart';

/// Couleur des muscles travaillés sur la fiche (D76) : un orange franc, plus
/// ou moins mêlé au gris de la silhouette selon l'implication. Distinct des
/// couleurs de l'onglet Muscles des stats (bleu / vert / orange), qui parlent
/// de volume de la semaine.
const muscleWeightColor = Color(0xFFE4572E);

/// Couleur d'un muscle sollicité à [weight] % (0 = gris, 100 = orange plein).
/// 25 % reste nettement visible : le mélange commence au tiers.
Color muscleWeightShade(Color neutral, int weight) => weight <= 0
    ? neutral
    : Color.lerp(neutral, muscleWeightColor, 0.3 + 0.7 * weight / 100)!;

/// Muscles d'un exercice (D76) : silhouettes de face et de dos coloriées
/// selon l'implication de chaque muscle, puis la liste des muscles avec leur
/// pourcentage, du plus au moins sollicité.
class ExerciseMusclesView extends StatelessWidget {
  const ExerciseMusclesView(this.weights, {super.key});

  /// Implication de chaque muscle en pourcentage ; absent = 0.
  final Map<BodyPart, int> weights;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final neutral = theme.colorScheme.surfaceContainerHighest;
    Color colorOf(BodyPart part) =>
        muscleWeightShade(neutral, weights[part] ?? 0);
    final ranked = weights.entries.where((e) => e.value > 0).toList()
      ..sort((a, b) {
        final byWeight = b.value.compareTo(a.value);
        return byWeight != 0 ? byWeight : a.key.index.compareTo(b.key.index);
      });

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Deux petites silhouettes côte à côte, centrées : pas besoin de la
        // taille de l'onglet Stats pour voir où ça travaille.
        Center(
          child: SizedBox(
            height: 220,
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                for (final view in BodyView.values)
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 8),
                    child: BodySilhouette(
                      view: view,
                      load: const {},
                      colorOf: colorOf,
                    ),
                  ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 16,
          runSpacing: 6,
          children: [
            for (final MapEntry(key: part, value: weight) in ranked)
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Container(
                    width: 12,
                    height: 12,
                    decoration: BoxDecoration(
                      color: muscleWeightShade(neutral, weight),
                      shape: BoxShape.circle,
                    ),
                  ),
                  const SizedBox(width: 6),
                  Text(
                    '${part.label(context)} $weight %',
                    style: weight == 100
                        ? theme.textTheme.bodyMedium?.copyWith(
                            fontWeight: FontWeight.w600,
                          )
                        : theme.textTheme.bodyMedium,
                  ),
                ],
              ),
          ],
        ),
      ],
    );
  }
}
