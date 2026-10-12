import 'dart:typed_data';

import 'package:app_muscu/core/platform/gemini_client.dart';

/// Faux client Gemini : n'appelle aucun réseau, renvoie seulement
/// [nextResult] (`null` = échec sans détail), ou lève [nextError] s'il est
/// posé (échec avec un message précis, NU-10).
class FakeGeminiClient implements GeminiClient {
  GeminiLabelResult? nextResult;
  GeminiException? nextError;
  final List<String> analyzedWithKeys = [];

  @override
  Future<GeminiLabelResult?> analyzeLabel(
    Uint8List imageBytes,
    String apiKey,
  ) async {
    analyzedWithKeys.add(apiKey);
    if (nextError != null) throw nextError!;
    return nextResult;
  }
}
