/// Type d'une série (docs/SPEC.md §3, RG-02).
///
/// ⚠️ Le nom Dart de chaque valeur est enregistré en base : ne pas le renommer.
enum SetType {
  normal(null),
  warmup('W'),
  dropset('D'),
  failure('F');

  const SetType(this.letter);

  /// Lettre affichée à la place du numéro ; `null` pour une série normale (numérotée).
  final String? letter;
}
