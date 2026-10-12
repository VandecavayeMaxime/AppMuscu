/// Un nombre suivi d'une unité, au début d'une portion de référence (NU-02) :
/// « 100 g » → (100, « g »), « 1 œuf » → (1, « œuf »). Permet de saisir un
/// repas (NU-03) directement dans cette unité (ex. 80 g) plutôt que par un
/// multiplicateur abstrait de la portion entière.
typedef PortionAmount = ({double amount, String unit});

final _leadingNumber = RegExp(r'^(\d+(?:[.,]\d+)?)\s*(.+)$');

/// `null` si [label] ne commence pas par un nombre (ex. une portion écrite
/// à la main sans valeur claire, comme juste « portion »).
PortionAmount? parsePortionAmount(String label) {
  final match = _leadingNumber.firstMatch(label.trim());
  if (match == null) return null;
  final amount = double.tryParse(match.group(1)!.replaceAll(',', '.'));
  if (amount == null || amount <= 0) return null;
  return (amount: amount, unit: match.group(2)!.trim());
}
