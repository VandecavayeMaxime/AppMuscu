import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import '../../../core/utils/weight_format.dart';
import '../domain/nutrition_totals.dart';

/// Carte de résumé commune à l'onglet Nutrition (le jour) et à la page d'un
/// repas (D55) : un anneau au centre, deux chiffres de part et d'autre, et
/// les trois macros avec leur objectif.
class NutritionSummaryCard extends StatelessWidget {
  const NutritionSummaryCard({
    super.key,
    required this.totals,
    required this.carbsGoal,
    required this.proteinGoal,
    required this.fatGoal,
    required this.leftLabel,
    required this.leftValue,
    required this.ringValue,
    required this.ringCaption,
    required this.ringUsed,
    required this.rightLabel,
    required this.rightValue,
  });

  final NutritionTotals totals;
  final int carbsGoal;
  final int proteinGoal;
  final int fatGoal;
  final String leftLabel;
  final String leftValue;

  /// Chiffre au centre de l'anneau, et sa légende.
  final String ringValue;
  final String ringCaption;

  /// Part de l'anneau remplie, entre 0 et 1.
  final double ringUsed;
  final String rightLabel;
  final String rightValue;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 16),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            Row(
              children: [
                _Stat(leftLabel, leftValue, theme),
                _Ring(value: ringValue, caption: ringCaption, used: ringUsed),
                _Stat(rightLabel, rightValue, theme),
              ],
            ),
            const SizedBox(height: 20),
            Row(
              children: [
                Expanded(
                  child: _macroBar(
                    context,
                    label: 'Glucides',
                    grams: totals.carbsG,
                    goal: carbsGoal,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: _macroBar(
                    context,
                    label: 'Protéines',
                    grams: totals.proteinG,
                    goal: proteinGoal,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: _macroBar(
                    context,
                    label: 'Lipides',
                    grams: totals.fatG,
                    goal: fatGoal,
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _Stat extends StatelessWidget {
  const _Stat(this.label, this.value, this.theme);

  final String label;
  final String value;
  final ThemeData theme;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Column(
        children: [
          Text(value, style: theme.textTheme.titleMedium),
          Text(
            label,
            style: theme.textTheme.bodySmall?.copyWith(
              color: theme.colorScheme.onSurfaceVariant,
            ),
          ),
        ],
      ),
    );
  }
}

/// Anneau de [NutritionSummaryCard] : un gabarit de 3/4 de cercle, comme
/// Yazio (D50), le quart du bas restant ouvert.
class _Ring extends StatelessWidget {
  const _Ring({required this.value, required this.caption, required this.used});

  final String value;
  final String caption;
  final double used;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    const radius = 44.0;
    const strokeWidth = 8.0;
    const diameter = radius * 2 + strokeWidth;
    return SizedBox(
      width: diameter,
      height: diameter,
      child: Stack(
        alignment: Alignment.center,
        children: [
          CustomPaint(
            size: const Size(diameter, diameter),
            painter: _GaugePainter(
              fraction: used.clamp(0, 1),
              radius: radius,
              strokeWidth: strokeWidth,
              color: theme.colorScheme.primary,
              backgroundColor: theme.colorScheme.surfaceContainerHighest,
            ),
          ),
          Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(value, style: theme.textTheme.titleLarge),
              Text(
                caption,
                style: theme.textTheme.bodySmall?.copyWith(
                  color: theme.colorScheme.onSurfaceVariant,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

/// Dessine le 3/4 de cercle de [_Ring] (D50) : un arc de fond (gris), puis
/// un arc de [color] proportionnel à [fraction], tous deux sur 270°, le quart
/// du bas (centré sur 6 h) n'étant jamais tracé.
class _GaugePainter extends CustomPainter {
  _GaugePainter({
    required this.fraction,
    required this.radius,
    required this.strokeWidth,
    required this.color,
    required this.backgroundColor,
  });

  final double fraction;
  final double radius;
  final double strokeWidth;
  final Color color;
  final Color backgroundColor;

  // Angle 0 = 3 h, croît dans le sens horaire (axe des y vers le bas) : 6 h
  // vaut π/2. Le quart manquant est centré sur 6 h (de π/4 à 3π/4) ; les
  // 270° tracés commencent donc à 3π/4.
  static const _startAngle = 3 * math.pi / 4;
  static const _totalSweep = 3 * math.pi / 2;

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Rect.fromCircle(
      center: Offset(size.width / 2, size.height / 2),
      radius: radius,
    );
    final backgroundPaint = Paint()
      ..color = backgroundColor
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth
      ..strokeCap = StrokeCap.round;
    canvas.drawArc(rect, _startAngle, _totalSweep, false, backgroundPaint);

    if (fraction > 0) {
      final foregroundPaint = Paint()
        ..color = color
        ..style = PaintingStyle.stroke
        ..strokeWidth = strokeWidth
        ..strokeCap = StrokeCap.round;
      canvas.drawArc(
        rect,
        _startAngle,
        _totalSweep * fraction,
        false,
        foregroundPaint,
      );
    }
  }

  @override
  bool shouldRepaint(_GaugePainter old) =>
      old.fraction != fraction ||
      old.color != color ||
      old.backgroundColor != backgroundColor;
}

/// Une macro (Glucides, Protéines, Lipides) avec son objectif (ST-06) : une
/// barre de progression et « mangé/objectif g ».
Widget _macroBar(
  BuildContext context, {
  required String label,
  required double grams,
  required int goal,
}) {
  final theme = Theme.of(context);
  final fraction = goal <= 0 ? 0.0 : (grams / goal).clamp(0.0, 1.0);
  return Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      Text(
        label,
        maxLines: 1,
        overflow: TextOverflow.ellipsis,
        style: theme.textTheme.bodySmall,
      ),
      const SizedBox(height: 4),
      ClipRRect(
        borderRadius: BorderRadius.circular(4),
        child: LinearProgressIndicator(
          value: fraction,
          minHeight: 6,
          backgroundColor: theme.colorScheme.surfaceContainerHighest,
        ),
      ),
      const SizedBox(height: 4),
      Text(
        '${formatNumber(grams)}/$goal g',
        maxLines: 1,
        overflow: TextOverflow.ellipsis,
        style: theme.textTheme.bodySmall?.copyWith(
          color: theme.colorScheme.onSurfaceVariant,
        ),
      ),
    ],
  );
}
