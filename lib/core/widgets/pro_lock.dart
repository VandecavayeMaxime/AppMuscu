import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../features/settings/data/settings_repository.dart';
import '../../l10n/generated/app_localizations.dart';

/// Prix affiché de la version Pro (D63), achat unique à vie. Pas encore
/// relié à un vrai achat (pas de compte Google Play Console) : réglé ici en
/// attendant, remplacé par le prix du produit Google Play au moment venu.
const proPrice = '4,99 €';

/// Explique une fonctionnalité réservée à la version Pro (D63) et propose de
/// la débloquer ; renvoie `true` si elle l'est (après ce dialogue). Simule
/// l'achat pour l'instant (`SettingsRepository.unlockPro`) : à remplacer par
/// un vrai achat Google Play Billing sans changer les appelants.
Future<bool> showProUpsell(
  BuildContext context,
  WidgetRef ref, {
  required String message,
}) async {
  final l10n = AppLocalizations.of(context)!;
  final unlock = await showDialog<bool>(
    context: context,
    builder: (context) => AlertDialog(
      title: Text(l10n.proFeatureTitle),
      content: Text(message),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context, false),
          child: Text(l10n.cancelAction),
        ),
        FilledButton(
          onPressed: () => Navigator.pop(context, true),
          child: Text(l10n.unlockProButton(proPrice)),
        ),
      ],
    ),
  );
  if (unlock != true) return false;
  await ref.read(settingsRepositoryProvider).unlockPro();
  return true;
}

/// Remplace tout un écran (ou une liste) par un message « Pro », pour une
/// fonctionnalité entièrement réservée (D63) comme l'onglet Muscles.
class ProLockedState extends ConsumerWidget {
  const ProLockedState({super.key, required this.title, required this.message});

  final String title;
  final String message;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = Theme.of(context);
    final l10n = AppLocalizations.of(context)!;
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.lock_outline,
              size: 64,
              color: theme.colorScheme.outline,
            ),
            const SizedBox(height: 16),
            Text(
              title,
              style: theme.textTheme.titleMedium,
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 8),
            Text(
              message,
              style: theme.textTheme.bodyMedium?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: () => ref.read(settingsRepositoryProvider).unlockPro(),
              child: Text(l10n.unlockProButton(proPrice)),
            ),
          ],
        ),
      ),
    );
  }
}
