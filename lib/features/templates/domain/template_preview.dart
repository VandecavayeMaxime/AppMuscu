import 'template_details.dart';
import '../../exercises/domain/exercise_families.dart';

/// Aperçu des exercices d'un modèle, une ligne par exercice (TP-02) :
/// « 3 × Développé couché (barre) », « 4 × Squat (barre) ».
/// [familyNames] : nom de chaque famille, pour nommer les variantes (D77).
List<String> templatePreview(
  TemplateDetails details,
  Map<String, String> familyNames,
) => [
  for (final item in details.exercises)
    '${item.sets.length} × ${exerciseTitle(item.exercise, familyNames)}',
];
