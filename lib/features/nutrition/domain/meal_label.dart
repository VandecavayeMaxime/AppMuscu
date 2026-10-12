/// Repas du journal (NU-03), dans l'ordre d'affichage de la section
/// « Alimentation » (D48, comme Yazio).
enum MealLabel {
  breakfast('Petit-déjeuner'),
  lunch('Déjeuner'),
  snack('En-cas'),
  dinner('Dîner');

  const MealLabel(this.label);

  final String label;

  /// `null` si [name] ne correspond à aucun libellé (ou est `null`).
  static MealLabel? fromName(String? name) =>
      name == null ? null : MealLabel.values.asNameMap()[name];
}
