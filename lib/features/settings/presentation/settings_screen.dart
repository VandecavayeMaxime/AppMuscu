import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/utils/duration_format.dart';
import '../../../core/widgets/section_title.dart';
import '../../../l10n/generated/app_localizations.dart';
import '../../rest_timer/presentation/rest_line.dart';
import '../data/settings_repository.dart';
import '../domain/app_language.dart';
import '../domain/app_theme.dart';
import 'settings_enum_labels.dart';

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
    final l10n = AppLocalizations.of(context)!;
    final repository = ref.read(settingsRepositoryProvider);
    final restSeconds =
        ref.watch(defaultRestSecondsProvider).value ??
        SettingsRepository.fallbackRestSeconds;
    final sound = ref.watch(restSoundProvider).value ?? true;
    final vibration = ref.watch(restVibrationProvider).value ?? true;
    final keepScreenOn = ref.watch(keepScreenOnProvider).value ?? false;
    final theme = ref.watch(appThemeProvider).value ?? AppTheme.system;
    final language = ref.watch(appLanguageProvider).value ?? AppLanguage.fr;

    return Scaffold(
      appBar: AppBar(title: Text(l10n.settingsTitle)),
      body: ListView(
        children: [
          SectionTitle(l10n.restTimerSectionTitle),
          ListTile(
            title: Text(l10n.defaultRestTimeTitle),
            subtitle: Text(l10n.defaultRestTimeSubtitle),
            trailing: Text(
              restSeconds == 0 ? l10n.noRestLabel : formatDuration(restSeconds),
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
            title: Text(l10n.soundLabel),
            subtitle: Text(l10n.atRestEndSubtitle),
            value: sound,
            onChanged: repository.setRestSound,
          ),
          SwitchListTile(
            title: Text(l10n.vibrationLabel),
            subtitle: Text(l10n.atRestEndSubtitle),
            value: vibration,
            onChanged: repository.setRestVibration,
          ),
          SectionTitle(l10n.sessionSectionTitle),
          SwitchListTile(
            title: Text(l10n.keepScreenOnLabel),
            subtitle: Text(l10n.keepScreenOnSubtitle),
            value: keepScreenOn,
            onChanged: repository.setKeepScreenOn,
          ),
          SectionTitle(l10n.appearanceSectionTitle),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
            child: SegmentedButton<AppTheme>(
              segments: [
                for (final value in AppTheme.values)
                  ButtonSegment(
                    value: value,
                    label: Text(value.label(context)),
                  ),
              ],
              selected: {theme},
              onSelectionChanged: (selection) =>
                  repository.setTheme(selection.single),
            ),
          ),
          // Langue de l'app (D64) : chaque nom reste dans sa propre langue
          // (« English », « Español »), jamais traduit.
          SectionTitle(l10n.languageSectionTitle),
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
          SectionTitle(l10n.aboutSectionTitle),
          ListTile(
            title: Text(l10n.exerciseIllustrationsTitle),
            subtitle: Text(l10n.exerciseIllustrationsSubtitle),
          ),
        ],
      ),
    );
  }
}
