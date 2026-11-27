// Familles d'exercices à l'affichage (D69, D77) : la bibliothèque montre une
// ligne par famille, et chaque variante se nomme « Famille · Libellé ».

import '../../../core/database/app_database.dart';
import '../../../core/database/seed/exercise_families.dart';
import '../../../core/utils/text_normalizer.dart';

/// Une ligne de la bibliothèque : un exercice seul, ou une famille et ses
/// variantes.
sealed class LibraryRow {
  const LibraryRow();

  /// Nom affiché, qui sert aussi au tri alphabétique.
  String get title;
}

/// Un exercice sans famille.
class ExerciseRow extends LibraryRow {
  const ExerciseRow(this.exercise);

  final Exercise exercise;

  @override
  String get title => exercise.name;
}

/// Une famille : ses variantes qui correspondent à la recherche et aux
/// filtres, dans l'ordre de la famille (la principale d'abord).
class FamilyRow extends LibraryRow {
  const FamilyRow(this.family, this.variants);

  final ExerciseFamily family;
  final List<Exercise> variants;

  @override
  String get title => family.name;
}

/// Nom complet d'un exercice (D77) : « Bench Press · Haltères » pour une
/// variante, son propre nom sinon. [familyNames] : nom de chaque famille par
/// identifiant.
String exerciseTitle(Exercise exercise, Map<String, String> familyNames) {
  final familyName = familyNames[exercise.familyId];
  final label = exercise.variantLabel;
  if (familyName == null || label == null) return exercise.name;
  return '$familyName · $label';
}

/// Rang d'une variante dans sa famille : celles livrées avec l'app dans leur
/// ordre, celles créées par l'utilisateur ensuite (par nom).
int _variantRank(Exercise e) => builtInVariantOrder[e.id] ?? 1 << 30;

/// Variantes triées dans l'ordre de leur famille.
List<Exercise> sortVariants(Iterable<Exercise> variants) => variants.toList()
  ..sort((a, b) {
    final byRank = _variantRank(a).compareTo(_variantRank(b));
    return byRank != 0 ? byRank : a.nameNormalized.compareTo(b.nameNormalized);
  });

/// Les lignes de la bibliothèque (EX-02, D69) à partir des exercices déjà
/// filtrés (groupe musculaire, équipement) : une ligne par famille, en ordre
/// alphabétique. La recherche porte sur le nom de l'exercice, celui de sa
/// famille et le libellé de la variante (« haltères » trouve toutes les
/// variantes aux haltères) ; une famille dont le nom correspond garde toutes
/// ses variantes.
List<LibraryRow> libraryRows(
  Iterable<Exercise> exercises,
  Map<String, ExerciseFamily> families, {
  String search = '',
}) {
  final query = normalizeForSearch(search);
  bool matches(String? text) =>
      text != null && normalizeForSearch(text).contains(query);

  final byFamily = <String, List<Exercise>>{};
  final rows = <LibraryRow>[];
  for (final exercise in exercises) {
    final family = families[exercise.familyId];
    if (family == null) {
      if (query.isEmpty || matches(exercise.name)) {
        rows.add(ExerciseRow(exercise));
      }
      continue;
    }
    if (query.isEmpty ||
        matches(family.name) ||
        matches(exercise.name) ||
        matches(exercise.variantLabel)) {
      (byFamily[family.id] ??= []).add(exercise);
    }
  }
  for (final MapEntry(key: id, value: variants) in byFamily.entries) {
    rows.add(FamilyRow(families[id]!, sortVariants(variants)));
  }
  rows.sort(
    (a, b) =>
        normalizeForSearch(a.title).compareTo(normalizeForSearch(b.title)),
  );
  return rows;
}
