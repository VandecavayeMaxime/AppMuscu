/// Langue de l'app (D64), parmi celles traduites (lib/l10n/*.arb). Le nom
/// de chacune reste dans sa propre langue (« English », pas « Anglais »),
/// comme la plupart des sélecteurs de langue.
enum AppLanguage {
  fr('fr', 'Français'),
  en('en', 'English'),
  es('es', 'Español');

  const AppLanguage(this.code, this.label);

  final String code;
  final String label;
}
