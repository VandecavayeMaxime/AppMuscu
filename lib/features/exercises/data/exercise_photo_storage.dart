import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

/// Enregistre la photo d'un exercice perso sur l'appareil (EX-04, EX-05), à
/// la place de l'image générique. Un vrai fichier (pas de faux en test,
/// l'écriture sur disque marche déjà telle quelle sous `flutter test`) : le
/// dossier racine est injecté, pointé vers un dossier temporaire en test.
abstract interface class ExercisePhotoStorage {
  Future<String> save(String exerciseId, Uint8List bytes);
  Future<void> delete(String path);
}

class FilesystemExercisePhotoStorage implements ExercisePhotoStorage {
  FilesystemExercisePhotoStorage(this._rootDirectory);

  final Future<Directory> Function() _rootDirectory;

  @override
  Future<String> save(String exerciseId, Uint8List bytes) async {
    final root = await _rootDirectory();
    final photosDir = Directory(p.join(root.path, 'exercise_photos'));
    // Écriture synchrone : sous `flutter test`, les appels fichier
    // asynchrones ne se terminent jamais (horloge simulée de
    // `pumpAndSettle`, même avec `tester.runAsync`) ; les fichiers sont de
    // toute façon petits (photo compressée), le blocage est bref.
    photosDir.createSync(recursive: true);
    final file = File(p.join(photosDir.path, '$exerciseId.jpg'));
    file.writeAsBytesSync(bytes, flush: true);
    return file.path;
  }

  @override
  Future<void> delete(String path) async {
    final file = File(path);
    if (file.existsSync()) file.deleteSync();
  }
}

final exercisePhotoStorageProvider = Provider<ExercisePhotoStorage>(
  (ref) => FilesystemExercisePhotoStorage(getApplicationDocumentsDirectory),
);
