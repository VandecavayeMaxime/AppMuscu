// Illustrations des exercices intégrés : la table 3D (D66) est générée par
// tools/illustrations/scripts/export_app.py ; ces tests vérifient qu'elle
// reste cohérente avec les fichiers copiés et avec la bibliothèque.

import 'dart:io';

import 'package:app_muscu/core/database/seed/built_in_exercises.dart';
import 'package:app_muscu/core/database/seed/exercise_media.dart';
import 'package:app_muscu/core/database/seed/exercise_media_3d.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('chaque fichier 3D référencé existe dans les assets', () {
    for (final media in builtIn3dExerciseMedia.values) {
      for (final path in [media.imageAsset, media.animationAsset]) {
        if (path == null) continue;
        expect(File(path).existsSync(), isTrue, reason: path);
      }
    }
  });

  test('chaque illustration 3D correspond à un exercice intégré', () {
    final ids = {for (final e in builtInExercises) e.id.value};
    for (final id in builtIn3dExerciseMedia.keys) {
      expect(ids, contains(id));
    }
  });

  test('la 3D passe avant le dessin RepDB, qui reste le repli', () {
    // Bench Press (Barbell) : illustré en 3D et par RepDB.
    const benchPress = '509d3ccf-bf4e-411b-a5db-2d2e491f586c';
    expect(
      exerciseMediaFor(benchPress)?.imageAsset,
      builtIn3dExerciseMedia[benchPress]?.imageAsset,
    );
    // Un exercice sans 3D garde son dessin RepDB.
    final repDbOnly = builtInExerciseMedia.keys.firstWhere(
      (id) => !builtIn3dExerciseMedia.containsKey(id),
    );
    expect(
      exerciseMediaFor(repDbOnly)?.imageAsset,
      builtInExerciseMedia[repDbOnly]?.imageAsset,
    );
    expect(exerciseMediaFor('exercice-perso'), isNull);
  });
}
