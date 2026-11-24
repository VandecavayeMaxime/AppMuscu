import 'package:clock/clock.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/utils/date_format.dart';
import '../../../core/utils/weight_format.dart';
import '../../../core/widgets/empty_state.dart';
import '../../../core/widgets/section_title.dart';
import '../../../l10n/generated/app_localizations.dart';
import '../../exercises/domain/exercise_enums.dart';
import '../../exercises/presentation/exercise_enum_labels.dart';
import '../data/stats_repository.dart';
import '../domain/muscle_load.dart';
import '../domain/weekly_sessions.dart';
import 'body_silhouette.dart';
import 'line_chart.dart';
import 'stats_providers.dart';

/// Sous-onglet « Muscles » (SA-04, SA-05) : deux silhouettes colorées selon
/// les séries validées de la semaine affichée, puis la liste des muscles
/// travaillés. Une semaine à la fois (lundi à dimanche) : le but est de
/// vérifier si chaque muscle a été assez travaillé *cette semaine-là*, pas
/// de comparer des périodes de longueurs différentes.
class MusclesTab extends ConsumerStatefulWidget {
  const MusclesTab({super.key});

  @override
  ConsumerState<MusclesTab> createState() => _MusclesTabState();
}

class _MusclesTabState extends ConsumerState<MusclesTab>
    with SingleTickerProviderStateMixin {
  late DateTime _weekStart = startOfWeek(clock.now());

  /// Muscle mis en avant par un toucher, sur la silhouette ou la liste.
  BodyPart? _highlighted;

  /// Vue affichée sous la silhouette, choisie par les boutons ou en
  /// balayant : 0 = « Par muscle » (la liste, par défaut), 1 = « Fréquence »
  /// (le graphique).
  int _seriesView = 0;

  /// Point touché sur le graphique (vue 1) ; `null` = le dernier (la
  /// semaine en cours).
  int? _weekChartSelected;

  /// Décalage horizontal (en pixels) de la silhouette pendant un glissement
  /// (SA-04) : suit le doigt dès le premier geste, puis s'anime jusqu'à 0
  /// (on reste sur la semaine) ou ± la largeur (on change de semaine).
  double _dragExtent = 0;

  late final AnimationController _dragController = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 220),
  );

  @override
  void dispose() {
    _dragController.dispose();
    super.dispose();
  }

  void _toggleHighlight(BodyPart part) =>
      setState(() => _highlighted = _highlighted == part ? null : part);

  /// Glisser sur la partie « Par muscle »/« Fréquence » change de vue,
  /// comme les boutons au-dessus : juste un seuil de vitesse, pas besoin de
  /// suivre le doigt comme pour la silhouette (deux vues seulement, pas une
  /// par semaine).
  void _onSeriesSwipe(DragEndDetails details) {
    final velocity = details.primaryVelocity ?? 0;
    if (velocity < -200 && _seriesView == 0) {
      setState(() => _seriesView = 1);
    } else if (velocity > 200 && _seriesView == 1) {
      setState(() => _seriesView = 0);
    }
  }

  bool get _isCurrentWeek => _weekStart == startOfWeek(clock.now());

  void _changeWeek(int deltaWeeks) => setState(() {
    final next = DateTime(
      _weekStart.year,
      _weekStart.month,
      _weekStart.day + 7 * deltaWeeks,
    );
    // Jamais de semaine future, même en glissant vite plusieurs fois.
    final current = startOfWeek(clock.now());
    _weekStart = next.isAfter(current) ? current : next;
    _highlighted = null;
  });

  /// Suit le doigt dès le début du geste (pas seulement une fois relâché) :
  /// vers la droite pour prévisualiser la semaine précédente, vers la
  /// gauche pour la suivante (jamais au-delà de la semaine en cours).
  void _onDragUpdate(DragUpdateDetails details) => setState(() {
    _dragExtent += details.delta.dx;
    if (_isCurrentWeek) _dragExtent = _dragExtent.clamp(0, double.infinity);
  });

  Future<void> _onDragEnd(DragEndDetails details, double width) async {
    final velocity = details.primaryVelocity ?? 0;
    final threshold = width / 3;
    var weekDelta = 0;
    if (_dragExtent > threshold || velocity > 700) {
      weekDelta = -1;
    } else if (!_isCurrentWeek &&
        (_dragExtent < -threshold || velocity < -700)) {
      weekDelta = 1;
    }
    final target = weekDelta == 0 ? 0.0 : width * -weekDelta;
    await _animateDragTo(target);
    if (weekDelta != 0) _changeWeek(weekDelta);
    setState(() => _dragExtent = 0);
  }

  /// Termine le geste par une petite animation, que la semaine change ou
  /// que la silhouette revienne simplement à sa place.
  Future<void> _animateDragTo(double target) async {
    final tween = Tween<double>(begin: _dragExtent, end: target);
    _dragController.value = 0;
    void listener() =>
        setState(() => _dragExtent = tween.evaluate(_dragController));
    _dragController.addListener(listener);
    try {
      await _dragController.forward();
    } finally {
      _dragController.removeListener(listener);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return ref
        .watch(muscleUsageProvider)
        .when(
          skipLoadingOnReload: true,
          data: _content,
          loading: () => const Center(child: CircularProgressIndicator()),
          error: (error, _) => EmptyState(
            icon: Icons.error_outline,
            title: l10n.statsLoadErrorTitle,
            message: '$error',
          ),
        );
  }

  Map<BodyPart, double> _loadForWeek(List<MuscleUsage> usage, DateTime week) {
    final weekEnd = DateTime(week.year, week.month, week.day + 7);
    final counted = [
      for (final u in usage)
        if (!u.workoutStartedAt.isBefore(week) &&
            u.workoutStartedAt.isBefore(weekEnd))
          (main: u.main, secondary: u.secondary),
    ];
    return muscleLoad(counted);
  }

  Widget _silhouettes(Map<BodyPart, double> load) => Row(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Expanded(
        child: _SilhouetteColumn(
          label: AppLocalizations.of(context)!.frontViewLabel,
          view: BodyView.front,
          load: load,
          highlighted: _highlighted,
          onTap: _toggleHighlight,
        ),
      ),
      Expanded(
        child: _SilhouetteColumn(
          label: AppLocalizations.of(context)!.backViewLabel,
          view: BodyView.back,
          load: load,
          highlighted: _highlighted,
          onTap: _toggleHighlight,
        ),
      ),
    ],
  );

  Widget _content(List<MuscleUsage> usage) {
    final load = _loadForWeek(usage, _weekStart);
    final isCurrentWeek = _isCurrentWeek;
    // Les 16 muscles suivis apparaissent tous, même à 0 séries (D33) : sinon
    // la liste (et la silhouette, toute grise) donnerait l'impression qu'il
    // manque des muscles plutôt que de montrer qu'aucun n'a encore été
    // travaillé.
    final displayLoad = {
      for (final part in muscleMapBodyParts) part: load[part] ?? 0.0,
    };
    final ranked = rankedMuscles(displayLoad);
    final previousWeek = DateTime(
      _weekStart.year,
      _weekStart.month,
      _weekStart.day - 7,
    );
    final previousLoad = _loadForWeek(usage, previousWeek);
    final nextWeek = DateTime(
      _weekStart.year,
      _weekStart.month,
      _weekStart.day + 7,
    );
    final nextLoad = isCurrentWeek ? null : _loadForWeek(usage, nextWeek);

    return ListView(
      padding: const EdgeInsets.symmetric(vertical: 16),
      children: [
        _WeekHeader(
          weekStart: _weekStart,
          showThisWeekButton: !isCurrentWeek,
          onThisWeek: () => setState(() {
            _weekStart = startOfWeek(clock.now());
            _highlighted = null;
          }),
        ),
        const SizedBox(height: 12),
        // Glisser ici change de semaine (SA-04) : pas besoin de flèches. La
        // silhouette suit le doigt dès le début du geste (pas seulement une
        // fois relâché), comme un carrousel de pages.
        LayoutBuilder(
          builder: (context, constraints) {
            final width = constraints.maxWidth;
            return GestureDetector(
              onHorizontalDragUpdate: _onDragUpdate,
              onHorizontalDragEnd: (details) => _onDragEnd(details, width),
              child: ClipRect(
                child: Stack(
                  children: [
                    Transform.translate(
                      offset: Offset(_dragExtent - width, 0),
                      child: SizedBox(
                        width: width,
                        child: _silhouettes(previousLoad),
                      ),
                    ),
                    Transform.translate(
                      offset: Offset(_dragExtent, 0),
                      child: SizedBox(
                        key: const ValueKey('current-week-silhouettes'),
                        width: width,
                        child: _silhouettes(load),
                      ),
                    ),
                    if (nextLoad != null)
                      Transform.translate(
                        offset: Offset(_dragExtent + width, 0),
                        child: SizedBox(
                          width: width,
                          child: _silhouettes(nextLoad),
                        ),
                      ),
                  ],
                ),
              ),
            );
          },
        ),
        const SizedBox(height: 8),
        const _Legend(),
        const SizedBox(height: 8),
        // Les deux vues se choisissent aussi bien par ces boutons que par un
        // balayage de la partie juste en dessous (_onSeriesSwipe).
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: SegmentedButton<int>(
            showSelectedIcon: false,
            segments: [
              ButtonSegment(
                value: 0,
                label: Text(AppLocalizations.of(context)!.byMuscleButton),
              ),
              ButtonSegment(
                value: 1,
                label: Text(AppLocalizations.of(context)!.frequencyButton),
              ),
            ],
            selected: {_seriesView},
            onSelectionChanged: (selection) =>
                setState(() => _seriesView = selection.single),
          ),
        ),
        const SizedBox(height: 8),
        GestureDetector(
          onHorizontalDragEnd: _onSeriesSwipe,
          child: _seriesView == 0
              ? _weekSeriesList(ranked)
              : _weekSeriesChart(usage),
        ),
      ],
    );
  }

  Widget _weekSeriesList(List<MapEntry<BodyPart, double>> ranked) => Column(
    mainAxisSize: MainAxisSize.min,
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      SectionTitle(AppLocalizations.of(context)!.muscleSeriesListTitle),
      for (final entry in ranked)
        _MuscleRow(
          part: entry.key,
          value: entry.value,
          highlighted: _highlighted == entry.key,
          onTap: () => _toggleHighlight(entry.key),
        ),
    ],
  );

  /// Deuxième vue (balayage) : un point par semaine, le nombre de séries du
  /// muscle mis en avant (½ pour un muscle secondaire, comme la liste), ou
  /// le total de toutes les séries si aucun muscle n'est mis en avant.
  Widget _weekSeriesChart(List<MuscleUsage> usage) {
    final theme = Theme.of(context);
    final l10n = AppLocalizations.of(context)!;
    final highlighted = _highlighted;
    final points = weeklySetCounts(usage, clock.now(), part: highlighted);
    final selected = switch (_weekChartSelected) {
      final index? when index < points.length => index,
      _ => points.length - 1,
    };

    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SectionTitle(
          highlighted == null
              ? l10n.frequencyOfSeriesTitle
              : l10n.muscleFrequencyTitle(highlighted.label(context)),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: Text(
            l10n.seriesCountAtWeek(
              formatNumber(points[selected].value),
              formatWeekOf(points[selected].date),
            ),
            style: theme.textTheme.titleMedium,
          ),
        ),
        const SizedBox(height: 8),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 8),
          child: LineChart(
            points: points,
            axisLabel: formatNumber,
            selectedIndex: selected,
            onSelect: (index) => setState(() => _weekChartSelected = index),
            // Pas de repère pour le total de tous les muscles (RG-23) :
            // chacun a le sien.
            zones: highlighted == null
                ? null
                : (
                    low: landmarkFor(highlighted).low.toDouble(),
                    high: landmarkFor(highlighted).high.toDouble(),
                    lowColor: lowColor,
                    optimalColor: optimalColor,
                    highColor: highColor,
                  ),
          ),
        ),
      ],
    );
  }
}

/// En-tête de la semaine affichée (SA-04) : le changement de semaine se fait
/// en glissant sur la silhouette juste en dessous, d'où l'absence de flèches
/// ici ; un raccourci reste utile pour revenir directement à la semaine en
/// cours après avoir glissé plusieurs fois.
class _WeekHeader extends StatelessWidget {
  const _WeekHeader({
    required this.weekStart,
    required this.showThisWeekButton,
    required this.onThisWeek,
  });

  final DateTime weekStart;
  final bool showThisWeekButton;
  final VoidCallback onThisWeek;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      children: [
        Text(
          formatWeekRange(weekStart),
          textAlign: TextAlign.center,
          style: theme.textTheme.titleMedium,
        ),
        if (showThisWeekButton)
          TextButton(
            onPressed: onThisWeek,
            child: Text(AppLocalizations.of(context)!.backToThisWeek),
          ),
      ],
    );
  }
}

/// Légende des 3 repères (SA-04) : bas, optimal, élevé.
class _Legend extends StatelessWidget {
  const _Legend();

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final l10n = AppLocalizations.of(context)!;
    Widget item(Color color, String label) => Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: 12,
          height: 12,
          decoration: BoxDecoration(color: color, shape: BoxShape.circle),
        ),
        const SizedBox(width: 6),
        Text(label, style: theme.textTheme.bodySmall),
      ],
    );

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: Wrap(
        alignment: WrapAlignment.center,
        spacing: 16,
        runSpacing: 4,
        children: [
          item(lowColor, l10n.lowLabel),
          item(optimalColor, l10n.optimalLabel),
          item(highColor, l10n.highLabel),
        ],
      ),
    );
  }
}

class _SilhouetteColumn extends StatelessWidget {
  const _SilhouetteColumn({
    required this.label,
    required this.view,
    required this.load,
    required this.highlighted,
    required this.onTap,
  });

  final String label;
  final BodyView view;
  final Map<BodyPart, double> load;
  final BodyPart? highlighted;
  final ValueChanged<BodyPart> onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 12),
      child: Column(
        children: [
          Text(
            label,
            style: theme.textTheme.labelMedium?.copyWith(
              color: theme.colorScheme.onSurfaceVariant,
            ),
          ),
          const SizedBox(height: 4),
          BodySilhouette(
            view: view,
            load: load,
            highlighted: highlighted,
            onTap: onTap,
          ),
        ],
      ),
    );
  }
}

/// Une ligne de muscle (SA-05) : nom et séries à gauche, la position sur les
/// 3 zones de repère (`_ZoneBar`, RG-23) à droite, sur la même ligne. Un
/// fond teinté (même repère que la silhouette) signale le muscle mis en
/// avant.
class _MuscleRow extends StatelessWidget {
  const _MuscleRow({
    required this.part,
    required this.value,
    required this.highlighted,
    required this.onTap,
  });

  final BodyPart part;
  final double value;
  final bool highlighted;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final fill = muscleColor(context, part, value);
    return InkWell(
      onTap: onTap,
      child: Stack(
        children: [
          Positioned.fill(
            child: ColoredBox(
              color: fill.withValues(alpha: highlighted ? 0.55 : 0.3),
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            child: SizedBox(
              height: 32,
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.center,
                children: [
                  Expanded(flex: 3, child: Text(part.label(context))),
                  // Pas de largeur fixe (essayé puis abandonné) : une valeur
                  // à 2 chiffres avant la virgule (ex. « 10,5 ») y passait
                  // en deux lignes plutôt que de rester sur une seule.
                  Text(
                    formatNumber(value),
                    textAlign: TextAlign.right,
                    maxLines: 1,
                    softWrap: false,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    flex: 5,
                    child: _ZoneBar(
                      landmark: landmarkFor(part),
                      progress: muscleZoneProgress(part, value),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// Échelle à 3 tronçons égaux (insuffisant, correct, élevé, RG-23) : un
/// trait fin à hauteur du nom et de la valeur (aligné avec le reste de la
/// ligne), les seuils chiffrés (`landmark`, en gras) au-dessus, et un point
/// plein à la position du muscle sur l'échelle 0..3 de `muscleZoneProgress`
/// (chaque tronçon correspond à un tiers de cette échelle, pas à un nombre
/// de séries : les repères diffèrent d'un muscle à l'autre mais l'échelle
/// garde toujours la même taille de zone).
class _ZoneBar extends StatelessWidget {
  const _ZoneBar({required this.landmark, required this.progress});

  final VolumeLandmark landmark;
  final double progress;

  static const _lineHeight = 4.0;
  static const _dotSize = 10.0;
  static const _labelHeight = 14.0;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final marker = (progress / 3).clamp(0.0, 1.0);

    return LayoutBuilder(
      builder: (context, constraints) {
        final width = constraints.maxWidth;
        final height = constraints.maxHeight;
        final lineTop = height / 2 - _lineHeight / 2;

        Widget boundaryLabel(double fraction, int value) => Positioned(
          left: (width * fraction - 10).clamp(0.0, width - 20),
          top: 0,
          child: SizedBox(
            width: 20,
            height: _labelHeight,
            child: Text(
              '$value',
              textAlign: TextAlign.center,
              style: theme.textTheme.labelSmall?.copyWith(
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
        );

        return SizedBox(
          width: width,
          height: height,
          child: Stack(
            clipBehavior: Clip.none,
            children: [
              Positioned(
                left: 0,
                right: 0,
                top: lineTop,
                height: _lineHeight,
                // Sans stretch, un DecoratedBox sans enfant se réduit à
                // hauteur 0 (RenderProxyBox sans enfant = constraints.smallest).
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Expanded(
                      child: DecoratedBox(
                        decoration: BoxDecoration(color: lowColor),
                      ),
                    ),
                    const SizedBox(width: 1),
                    Expanded(
                      child: DecoratedBox(
                        decoration: BoxDecoration(color: optimalColor),
                      ),
                    ),
                    const SizedBox(width: 1),
                    Expanded(
                      child: DecoratedBox(
                        decoration: BoxDecoration(color: highColor),
                      ),
                    ),
                  ],
                ),
              ),
              boundaryLabel(1 / 3, landmark.low),
              boundaryLabel(2 / 3, landmark.high),
              Positioned(
                left: (width * marker - _dotSize / 2).clamp(
                  0.0,
                  width - _dotSize,
                ),
                top: lineTop + _lineHeight / 2 - _dotSize / 2,
                width: _dotSize,
                height: _dotSize,
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    color: theme.colorScheme.onSurface,
                    shape: BoxShape.circle,
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
