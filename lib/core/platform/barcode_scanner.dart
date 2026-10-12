import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

/// Scanne un code-barre (NU-07) en ouvrant la caméra plein écran ; `null` si
/// l'utilisateur annule. Les tests la remplacent par une fausse valeur, sans
/// vraie caméra.
final barcodeScannerProvider = Provider<BarcodeScanner>(
  (ref) => RouterBarcodeScanner(),
);

abstract interface class BarcodeScanner {
  Future<String?> scan(BuildContext context);
}

/// Implémentation réelle : une route plein écran (comme le résumé de
/// séance), qui se referme dès qu'un code est décodé.
class RouterBarcodeScanner implements BarcodeScanner {
  @override
  Future<String?> scan(BuildContext context) =>
      context.push<String>('/scanner-code-barre');
}

/// Écran de la caméra, qui renvoie le premier code-barre décodé (NU-07).
class BarcodeScannerScreen extends StatelessWidget {
  const BarcodeScannerScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Scanner un code-barre')),
      body: MobileScanner(
        onDetect: (capture) {
          final barcodes = capture.barcodes;
          final value = barcodes.isEmpty ? null : barcodes.first.rawValue;
          if (value != null) context.pop(value);
        },
      ),
    );
  }
}
