import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/platform/url_opener.dart';
import '../../../core/utils/duration_format.dart';
import '../../../core/widgets/section_title.dart';
import '../../rest_timer/presentation/rest_line.dart';
import '../data/settings_repository.dart';
import '../domain/app_theme.dart';

/// Page de création d'une clé API Gemini (D52), gratuite (sans carte
/// bancaire) pour un usage personnel.
final _apiKeyPageUri = Uri.parse('https://aistudio.google.com/app/apikey');

/// Onglet « Réglages » (ST-01 à ST-04). Chaque changement est enregistré
/// tout de suite.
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
    final calorieGoal =
        ref.watch(dailyCalorieGoalProvider).value ??
        SettingsRepository.fallbackDailyCalorieGoal;
    final carbsGoal =
        ref.watch(carbsGoalProvider).value ??
        SettingsRepository.fallbackCarbsGoal;
    final proteinGoal =
        ref.watch(proteinGoalProvider).value ??
        SettingsRepository.fallbackProteinGoal;
    final fatGoal =
        ref.watch(fatGoalProvider).value ?? SettingsRepository.fallbackFatGoal;
    final geminiApiKey = ref.watch(geminiApiKeyProvider).value;

    return Scaffold(
      appBar: AppBar(title: const Text('Réglages')),
      body: ListView(
        children: [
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
          const SectionTitle('Nutrition'),
          ListTile(
            title: const Text('Objectif calorique quotidien'),
            trailing: Text(
              '$calorieGoal kcal',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            onTap: () async {
              final kcal = await _showGoalDialog(
                context,
                title: 'Objectif calorique quotidien',
                unit: 'kcal',
                current: calorieGoal,
              );
              if (kcal != null) {
                await repository.setDailyCalorieGoal(kcal);
              }
            },
          ),
          ListTile(
            title: const Text('Objectif de glucides'),
            trailing: Text(
              '$carbsGoal g',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            onTap: () async {
              final grams = await _showGoalDialog(
                context,
                title: 'Objectif de glucides',
                unit: 'g',
                current: carbsGoal,
              );
              if (grams != null) await repository.setCarbsGoal(grams);
            },
          ),
          ListTile(
            title: const Text('Objectif de protéines'),
            trailing: Text(
              '$proteinGoal g',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            onTap: () async {
              final grams = await _showGoalDialog(
                context,
                title: 'Objectif de protéines',
                unit: 'g',
                current: proteinGoal,
              );
              if (grams != null) await repository.setProteinGoal(grams);
            },
          ),
          ListTile(
            title: const Text('Objectif de lipides'),
            trailing: Text(
              '$fatGoal g',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            onTap: () async {
              final grams = await _showGoalDialog(
                context,
                title: 'Objectif de lipides',
                unit: 'g',
                current: fatGoal,
              );
              if (grams != null) await repository.setFatGoal(grams);
            },
          ),
          ListTile(
            title: const Text('Clé API Gemini'),
            subtitle: const Text(
              'Pour scanner une étiquette nutritionnelle (aistudio.google.com)',
            ),
            trailing: Text(
              geminiApiKey == null
                  ? 'Non réglée'
                  : '••••${geminiApiKey.substring(geminiApiKey.length - 4)}',
            ),
            onTap: () async {
              final key = await _showApiKeyDialog(
                context,
                ref: ref,
                current: geminiApiKey,
              );
              if (key != null) await repository.setGeminiApiKey(key);
            },
          ),
          ListTile(
            leading: const Icon(Icons.help_outline),
            title: const Text('Comment obtenir une clé API ?'),
            onTap: () => _showApiKeyHelpDialog(context, ref),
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
          const SectionTitle('À propos'),
          const ListTile(
            title: Text('Illustrations des exercices'),
            subtitle: Text('Exercise data by RepDB (repdb.co)'),
          ),
          const ListTile(
            title: Text('Bibliothèque d’aliments'),
            subtitle: Text(
              'Table de composition des aliments Ciqual 2020, ANSES '
              '(ciqual.anses.fr)',
            ),
          ),
        ],
      ),
    );
  }
}

/// Dialogue de saisie d'un objectif quotidien (ST-05, ST-06) : un nombre
/// entier, strictement positif.
Future<int?> _showGoalDialog(
  BuildContext context, {
  required String title,
  required String unit,
  required int current,
}) {
  final controller = TextEditingController(text: '$current');
  return showDialog<int>(
    context: context,
    builder: (context) => AlertDialog(
      title: Text(title),
      content: TextField(
        controller: controller,
        autofocus: true,
        keyboardType: TextInputType.number,
        decoration: InputDecoration(suffixText: unit),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Annuler'),
        ),
        FilledButton(
          onPressed: () {
            final kcal = int.tryParse(controller.text);
            if (kcal != null && kcal > 0) {
              Navigator.pop(context, kcal);
            }
          },
          child: const Text('Enregistrer'),
        ),
      ],
    ),
  );
}

/// Dialogue de saisie de la clé API Gemini (D52) : un champ texte, vide pour
/// l'effacer, avec un raccourci vers la page qui permet d'en créer une.
Future<String?> _showApiKeyDialog(
  BuildContext context, {
  required WidgetRef ref,
  required String? current,
}) {
  final controller = TextEditingController(text: current ?? '');
  return showDialog<String>(
    context: context,
    builder: (context) => AlertDialog(
      title: const Text('Clé API Gemini'),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          TextField(
            controller: controller,
            autofocus: true,
            decoration: const InputDecoration(
              labelText: 'Clé API',
              hintText: 'Depuis aistudio.google.com',
            ),
          ),
          const SizedBox(height: 8),
          TextButton.icon(
            onPressed: () => ref.read(urlOpenerProvider).open(_apiKeyPageUri),
            icon: const Icon(Icons.open_in_new),
            label: const Text('Ouvrir aistudio.google.com'),
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Annuler'),
        ),
        FilledButton(
          onPressed: () => Navigator.pop(context, controller.text.trim()),
          child: const Text('Enregistrer'),
        ),
      ],
    ),
  );
}

/// Tutoriel pour obtenir une clé API Gemini (D52) : gratuite pour un usage
/// personnel, sans carte bancaire pour le palier gratuit.
Future<void> _showApiKeyHelpDialog(BuildContext context, WidgetRef ref) {
  return showDialog(
    context: context,
    builder: (context) => AlertDialog(
      title: const Text('Obtenir une clé API Gemini'),
      content: const Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            '1. Ouvre aistudio.google.com et connecte-toi avec ton compte '
            'Google.',
          ),
          SizedBox(height: 8),
          Text('2. Clique sur « Get API key » puis « Create API key ».'),
          SizedBox(height: 8),
          Text(
            '3. Copie la clé affichée et colle-la dans le réglage « Clé API '
            'Gemini » juste au-dessus.',
          ),
          SizedBox(height: 12),
          Text(
            'Gratuit pour un usage personnel, sans carte bancaire pour le '
            'palier gratuit.',
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Fermer'),
        ),
        FilledButton(
          onPressed: () => ref.read(urlOpenerProvider).open(_apiKeyPageUri),
          child: const Text('Ouvrir aistudio.google.com'),
        ),
      ],
    ),
  );
}
