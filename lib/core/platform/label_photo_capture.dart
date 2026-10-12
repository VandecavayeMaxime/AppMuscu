import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';

/// Prend une photo (NU-10, scan d'étiquette) ; `null` si l'utilisateur
/// annule. Les tests la remplacent par une fausse valeur, sans vraie
/// caméra.
final labelPhotoCaptureProvider = Provider<LabelPhotoCapture>(
  (ref) => ImagePickerLabelPhotoCapture(),
);

abstract interface class LabelPhotoCapture {
  Future<Uint8List?> capture();
}

/// Implémentation réelle, via l'appareil photo du téléphone (`image_picker`,
/// qui ouvre l'appli caméra du système). Taille réduite : la photo part vers
/// Gemini (D52), pas besoin de la pleine résolution du capteur.
class ImagePickerLabelPhotoCapture implements LabelPhotoCapture {
  @override
  Future<Uint8List?> capture() async {
    final file = await ImagePicker().pickImage(
      source: ImageSource.camera,
      maxWidth: 1600,
      imageQuality: 85,
    );
    return file?.readAsBytes();
  }
}
