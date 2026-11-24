import 'package:material_ui/material_ui.dart';

import '../../../l10n/generated/app_localizations.dart';
import '../domain/app_theme.dart';

/// Libellé traduit (D64) de `AppTheme`, à la place de son `.label` français
/// en dur : une extension plutôt qu'un champ, pour garder cet enum pur
/// (domain/) sans dépendance à Flutter.
extension AppThemeLabel on AppTheme {
  String label(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return switch (this) {
      AppTheme.system => l10n.themeSystem,
      AppTheme.light => l10n.themeLight,
      AppTheme.dark => l10n.themeDark,
    };
  }
}
