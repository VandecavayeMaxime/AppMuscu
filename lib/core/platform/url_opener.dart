import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:url_launcher/url_launcher.dart' as launcher;

/// Ouvre un lien dans le navigateur (D52, pour trouver une clé API Gemini).
/// Les tests la remplacent par une fausse implémentation, qui n'ouvre rien.
final urlOpenerProvider = Provider<UrlOpener>((ref) => LaunchUrlOpener());

abstract interface class UrlOpener {
  Future<void> open(Uri uri);
}

class LaunchUrlOpener implements UrlOpener {
  @override
  Future<void> open(Uri uri) =>
      launcher.launchUrl(uri, mode: launcher.LaunchMode.externalApplication);
}
