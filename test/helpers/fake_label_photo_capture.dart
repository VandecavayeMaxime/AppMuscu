import 'dart:typed_data';

import 'package:app_muscu/core/platform/label_photo_capture.dart';

/// Fausse capture photo : n'ouvre jamais la caméra, renvoie seulement
/// [nextPhoto] (`null` = annulé, NU-10).
class FakeLabelPhotoCapture implements LabelPhotoCapture {
  Uint8List? nextPhoto = Uint8List.fromList([1, 2, 3]);

  @override
  Future<Uint8List?> capture() async => nextPhoto;
}
