import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../features/workout/presentation/active_workout_bar.dart';
import '../l10n/generated/app_localizations.dart';

/// Écran principal : l'onglet actif au-dessus, la barre d'onglets en bas et,
/// juste au-dessus d'elle, la séance réduite s'il y en a une (WO-20).
/// Réglages n'est pas un onglet ici (D32) : une icône en haut à droite de
/// chacun des 3 onglets (`SettingsButton`) y mène aussi vite.
///
/// Nutrition (D46) retirée pour le moment (D62) : son onglet n'apparaît
/// plus ici, mais tout son code reste (lib/features/nutrition/, tables
/// `foods`/`food_entries`) — voir docs/SPEC.md §9 pour la remettre.
class HomeShell extends StatelessWidget {
  const HomeShell({super.key, required this.navigationShell});

  /// Fourni par go_router : connaît l'onglet actif et sait en changer.
  final StatefulNavigationShell navigationShell;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return Scaffold(
      body: navigationShell,
      bottomNavigationBar: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const ActiveWorkoutBar(),
          NavigationBar(
            selectedIndex: navigationShell.currentIndex,
            onDestinationSelected: (index) => navigationShell.goBranch(
              index,
              // Re-taper l'onglet déjà actif ramène à son premier écran.
              initialLocation: index == navigationShell.currentIndex,
            ),
            destinations: [
              NavigationDestination(
                icon: const Icon(Icons.fitness_center),
                label: l10n.workoutTab,
              ),
              NavigationDestination(
                icon: const Icon(Icons.menu_book_outlined),
                selectedIcon: const Icon(Icons.menu_book),
                label: l10n.exercisesTab,
              ),
              NavigationDestination(
                icon: const Icon(Icons.insights_outlined),
                selectedIcon: const Icon(Icons.insights),
                label: l10n.statsScreenTitle,
              ),
            ],
          ),
        ],
      ),
    );
  }
}
