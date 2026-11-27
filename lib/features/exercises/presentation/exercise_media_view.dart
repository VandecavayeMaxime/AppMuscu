import 'dart:io';

import 'package:material_ui/material_ui.dart';

import '../../../core/database/seed/exercise_media.dart';

/// Illustration d'un exercice, dans l'onglet « À propos » (EX-07) : la photo
/// perso si l'utilisateur en a pris une (EX-04, EX-05), sinon la mini-vidéo
/// 3D (D66, WebP animé : `Image.asset` le joue en boucle tout seul), sinon
/// l'image intégrée (3D ou RepDB), sinon l'icône générique. Crédit RepDB
/// affiché une fois pour toutes dans Réglages (pas besoin de le répéter sous
/// chaque image).
class ExerciseMediaView extends StatelessWidget {
  const ExerciseMediaView(this.media, {super.key, this.photoPath});

  final ExerciseMedia? media;
  final String? photoPath;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    Widget child;
    // Cadre en 16:9, sauf pour une mini-vidéo 3D : il prend son format
    // (carré à 16:9) pour qu'elle occupe tout l'espace.
    var aspectRatio = 16 / 9;
    if (photoPath case final path?) {
      child = Image.file(File(path), fit: BoxFit.cover, gaplessPlayback: true);
    } else if (media?.animationAsset case final animationAsset?) {
      child = Image.asset(
        animationAsset,
        fit: BoxFit.contain,
        // Passer d'une variante à l'autre (D77) : l'ancienne image reste
        // affichée jusqu'à ce que la nouvelle soit prête, sans trou.
        gaplessPlayback: true,
      );
      aspectRatio = media!.animationAspectRatio;
    } else if (media?.imageAsset case final imageAsset?) {
      // `contain`, pas `cover` : les images RepDB sont carrées (voir
      // docs/ARCHITECTURE.md §4), un recadrage en 16:9 coupait le dessin.
      child = Image.asset(
        imageAsset,
        fit: BoxFit.contain,
        gaplessPlayback: true,
      );
    } else {
      child = Icon(
        Icons.fitness_center,
        size: 72,
        color: theme.colorScheme.outline,
      );
    }

    return AspectRatio(
      aspectRatio: aspectRatio,
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: theme.colorScheme.surfaceContainerHighest,
          borderRadius: BorderRadius.circular(16),
        ),
        child: child,
      ),
    );
  }
}
