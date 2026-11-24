import 'package:material_ui/material_ui.dart';

import '../../../core/widgets/settings_button.dart';
import '../../../l10n/generated/app_localizations.dart';
import '../../activity/presentation/activity_tab.dart';
import '../../body/presentation/body_tab.dart';
import 'muscles_tab.dart';
import 'sessions_tab.dart';

/// Onglet « Stats » (SA-01) : quatre sous-onglets, comme la fiche exercice.
class StatsScreen extends StatelessWidget {
  const StatsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return DefaultTabController(
      length: 4,
      child: Scaffold(
        appBar: AppBar(
          title: Text(l10n.statsScreenTitle),
          actions: const [SettingsButton()],
          bottom: TabBar(
            tabs: [
              Tab(text: l10n.statsMusclesTab),
              Tab(text: l10n.statsSessionsTab),
              Tab(text: l10n.statsBodyTab),
              Tab(text: l10n.statsActivityTab),
            ],
          ),
        ),
        // Pas de balayage entre sous-onglets : celui de « Muscles » sert déjà
        // à changer de semaine (SA-04), les deux gestes se gênaient.
        body: const TabBarView(
          physics: NeverScrollableScrollPhysics(),
          children: [MusclesTab(), SessionsTab(), BodyTab(), ActivityTab()],
        ),
      ),
    );
  }
}
