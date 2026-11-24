// Listes de valeurs fixes d'un exercice (docs/SPEC.md §5.1).
//
// ⚠️ Le nom Dart de chaque valeur (`barbell`, `fullBody`…) est ce qui est
// enregistré en base : ne jamais renommer une valeur existante. Le libellé
// affiché, lui, est traduit (D64) : voir `.label(context)`, l'extension
// dans exercise_enum_labels.dart (presentation/) — ces enums restent purs,
// sans dépendance à Flutter.

/// Matériel utilisé.
enum Equipment {
  barbell,
  dumbbell,
  machine,
  cable,
  kettlebell,
  bodyweight,
  band,
  other,
}

/// Groupe musculaire principal. *Découpage affiné en v6 (D20) : « Dos »,
/// « Abdos » et « Quadriceps » sont chacun devenus plusieurs valeurs plus
/// précises ; voir la migration `from5To6` pour les anciennes séances.
/// Pareil en v12 (D29) pour « Trapèzes », devenu haut et milieu/bas ; voir
/// `from11To12`.*
enum BodyPart {
  chest,
  trapeziusUpper,
  trapeziusLower,
  lats,
  lowerBack,
  shoulders,
  biceps,
  triceps,
  forearms,
  abs,
  obliques,
  quads,
  adductors,
  hamstrings,
  glutes,
  calves,
  fullBody,
  cardio,
  other,
}

/// Groupes musculaires représentés sur la carte des muscles (SA-04), colorés
/// selon les séries (RG-17) : tous sauf « Corps entier », « Cardio » et
/// « Autre », qui n'ont pas de zone dédiée sur la silhouette. Sert aussi à
/// choisir les muscles secondaires d'un exercice (EX-04) : le groupe
/// principal n'en fait pas partie.
const muscleMapBodyParts = [
  BodyPart.chest,
  BodyPart.trapeziusUpper,
  BodyPart.trapeziusLower,
  BodyPart.lats,
  BodyPart.lowerBack,
  BodyPart.shoulders,
  BodyPart.biceps,
  BodyPart.triceps,
  BodyPart.forearms,
  BodyPart.abs,
  BodyPart.obliques,
  BodyPart.quads,
  BodyPart.adductors,
  BodyPart.hamstrings,
  BodyPart.glutes,
  BodyPart.calves,
];

/// Unité de saisie et d'affichage des poids, choisie par exercice (EX-08).
/// En base, les poids sont toujours en kg (RG-14).
enum WeightUnit {
  kg('kg', 1),
  lb('lb', 0.45359237);

  const WeightUnit(this.label, this.kilograms);

  final String label;

  /// Valeur d'une unité, en kg.
  final double kilograms;

  /// Convertit une valeur saisie dans cette unité en kg.
  double toKg(double value) => value * kilograms;

  /// Convertit des kg vers cette unité.
  double fromKg(double kg) => kg / kilograms;
}

/// Ce qu'on saisit pour chaque série : détermine les colonnes affichées.
/// Libellé affiché : voir `.label(context)` (presentation/exercise_enum_labels.dart).
enum TrackingType { weightReps, reps, duration }
