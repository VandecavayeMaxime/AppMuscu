import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/utils/duration_format.dart';
import '../../../core/widgets/pro_lock.dart';
import '../../../core/widgets/section_title.dart';
import '../../rest_timer/presentation/rest_line.dart';
import '../data/settings_repository.dart';
import '../domain/app_language.dart';
import '../domain/app_theme.dart';

/// Onglet « Réglages » (ST-01 à ST-04). Chaque changement est enregistré
/// tout de suite.
///
/// Les réglages de Nutrition (objectifs, clé API Gemini) n'apparaissent
/// plus ici tant que cette partie est retirée de l'app (D62) ; les lire ou
/// les régler reste possible via `SettingsRepository`.
class SettingsScreen extends ConsumerWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final repository = ref.read(settingsRepositoryProvider);
    final restSeconds =
        ref.watch(defaultRestSecondsProvider).value ??
        SettingsRepository.fallbackRestSeconds;
    final sound = ref.watch(restSoundProvider).value ?? true;
    final vibration = ref.watch(restVibrationProvider).value ?? true;
    final keepScreenOn = ref.watch(keepScreenOnProvider).value ?? false;
    final theme = ref.watch(appThemeProvider).value ?? AppTheme.system;
    final language = ref.watch(appLanguageProvider).value ?? AppLanguage.fr;
    final isPro = ref.watch(isProProvider).value ?? false;

    return Scaffold(
      appBar: AppBar(title: const Text('Réglages')),
      body: ListView(
        children: [
          const SectionTitle('Version Pro'),
          ListTile(
            title: const Text('Version Pro'),
            subtitle: Text(
              isPro
                  ? 'Débloquée : modèles, historique et carte musculaire '
                        'illimités'
                  : 'Modèles, historique et carte musculaire limités',
            ),
            trailing: isPro
                ? Icon(
                    Icons.check_circle,
                    color: Theme.of(context).colorScheme.primary,
                  )
                : FilledButton(
                    onPressed: repository.unlockPro,
                    child: const Text('Débloquer ($proPrice)'),
                  ),
          ),
          const SectionTitle('Minuteur de repos'),
          ListTile(
            title: const Text('Temps de repos par défaut'),
            subtitle: const Text(
              'Pour les exercices sans temps de repos propre',
            ),
            trailing: Text(
              restSeconds == 0 ? 'Sans repos' : formatDuration(restSeconds),
              style: Theme.of(context).textTheme.titleMedium,
            ),
            onTap: () async {
              final seconds = await showDefaultRestPicker(
                context,
                current: restSeconds,
              );
              if (seconds != null) {
                await repository.setDefaultRestSeconds(seconds);
              }
            },
          ),
          SwitchListTile(
            title: const Text('Son'),
            subtitle: const Text('À la fin du repos'),
            value: sound,
            onChanged: repository.setRestSound,
          ),
          SwitchListTile(
            title: const Text('Vibration'),
            subtitle: const Text('À la fin du repos'),
            value: vibration,
            onChanged: repository.setRestVibration,
          ),
          const SectionTitle('Séance'),
          SwitchListTile(
            title: const Text("Garder l'écran allumé"),
            subtitle: const Text("Tant qu'une séance est en cours"),
            value: keepScreenOn,
            onChanged: repository.setKeepScreenOn,
          ),
          const SectionTitle('Apparence'),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
            child: SegmentedButton<AppTheme>(
              segments: [
                for (final value in AppTheme.values)
                  ButtonSegment(value: value, label: Text(value.label)),
              ],
              selected: {theme},
              onSelectionChanged: (selection) =>
                  repository.setTheme(selection.single),
            ),
          ),
          // Langue de l'app (D64) : seul l'onglet Séance est déjà traduit
          // (EN, ES), le reste de l'app reste en français pour l'instant.
          const SectionTitle('Langue'),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
            child: SegmentedButton<AppLanguage>(
              segments: [
                for (final value in AppLanguage.values)
                  ButtonSegment(value: value, label: Text(value.label)),
              ],
              selected: {language},
              onSelectionChanged: (selection) =>
                  repository.setLanguage(selection.single),
            ),
          ),
          const SectionTitle('À propos'),
          const ListTile(
            title: Text('Illustrations des exercices'),
            subtitle: Text('Exercise data by RepDB (repdb.co)'),
          ),
        ],
      ),
    );
  }
}
