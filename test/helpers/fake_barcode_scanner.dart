import 'package:app_muscu/core/platform/barcode_scanner.dart';
import 'package:material_ui/material_ui.dart';

/// Faux scanner : n'ouvre jamais de caméra, renvoie seulement [nextValue]
/// (posé par le test avant de toucher le bouton « Scanner »).
class FakeBarcodeScanner implements BarcodeScanner {
  String? nextValue;
  int scans = 0;

  @override
  Future<String?> scan(BuildContext context) async {
    scans++;
    return nextValue;
  }
}
