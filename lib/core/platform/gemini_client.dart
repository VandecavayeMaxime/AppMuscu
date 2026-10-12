import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

/// Interroge Gemini pour lire l'étiquette nutritionnelle d'un aliment en
/// photo (NU-10) : deuxième exception à la contrainte « 100 % hors-ligne »
/// du projet (D52), après OpenFoodFacts (D47). Les tests la remplacent par
/// une fausse implémentation.
final geminiClientProvider = Provider<GeminiClient>(
  (ref) => HttpGeminiClient(),
);

/// Infos nutritionnelles lues sur une étiquette, pour sa portion de 100 g
/// (ou 100 ml) — comme OpenFoodFacts, pour rester cohérent d'une source à
/// l'autre.
typedef GeminiLabelResult = ({
  String name,
  double kcal,
  double proteinG,
  double carbsG,
  double fatG,
});

/// Échec de l'analyse (NU-10), avec une raison précise affichée à
/// l'utilisateur plutôt qu'un message générique : une étiquette ratée se
/// corrige plus vite si on sait pourquoi (clé invalide, pas de réseau,
/// réponse inattendue…).
class GeminiException implements Exception {
  GeminiException(this.message);

  final String message;

  @override
  String toString() => message;
}

abstract interface class GeminiClient {
  /// `null` seulement si [apiKey] est vide (pas encore réglée) ; toute autre
  /// erreur lève [GeminiException] avec le détail.
  Future<GeminiLabelResult?> analyzeLabel(Uint8List imageBytes, String apiKey);
}

/// Implémentation réelle, via l'API Gemini (`generateContent`), avec un
/// schéma de réponse qui force un JSON structuré plutôt que du texte libre
/// à interpréter.
class HttpGeminiClient implements GeminiClient {
  static const _model = 'gemini-3.8-flash';

  @override
  Future<GeminiLabelResult?> analyzeLabel(
    Uint8List imageBytes,
    String apiKey,
  ) async {
    if (apiKey.trim().isEmpty) return null;

    final uri = Uri.https(
      'generativelanguage.googleapis.com',
      '/v1beta/models/$_model:generateContent',
      {'key': apiKey},
    );
    final http.Response response;
    try {
      response = await http
          .post(
            uri,
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'contents': [
                {
                  'parts': [
                    {
                      'text':
                          "Lis cette étiquette de valeurs nutritionnelles et "
                          "donne le nom du produit et ses calories, "
                          "protéines, glucides et lipides pour 100 g (ou "
                          "100 ml) — pas pour une portion.",
                    },
                    {
                      'inline_data': {
                        'mime_type': 'image/jpeg',
                        'data': base64Encode(imageBytes),
                      },
                    },
                  ],
                },
              ],
              'generationConfig': {
                'responseMimeType': 'application/json',
                'responseSchema': {
                  'type': 'OBJECT',
                  'properties': {
                    'name': {'type': 'STRING'},
                    'kcal': {'type': 'NUMBER'},
                    'proteinG': {'type': 'NUMBER'},
                    'carbsG': {'type': 'NUMBER'},
                    'fatG': {'type': 'NUMBER'},
                  },
                  'required': ['kcal', 'proteinG', 'carbsG', 'fatG'],
                },
              },
            }),
          )
          .timeout(const Duration(seconds: 30));
    } on Exception catch (error) {
      throw GeminiException('Connexion à Gemini impossible : $error');
    }

    if (response.statusCode != 200) {
      throw GeminiException(
        'Gemini a renvoyé une erreur (${response.statusCode}) : '
        '${_shorten(response.body)}',
      );
    }

    final Map<String, dynamic> body;
    try {
      body = jsonDecode(response.body) as Map<String, dynamic>;
    } on FormatException catch (error) {
      throw GeminiException('Réponse Gemini illisible : $error');
    }

    final candidates = body['candidates'] as List<dynamic>?;
    final content =
        (candidates?.firstOrNull as Map<String, dynamic>?)?['content']
            as Map<String, dynamic>?;
    final parts = content?['parts'] as List<dynamic>?;
    final jsonText =
        (parts?.firstOrNull as Map<String, dynamic>?)?['text'] as String?;
    if (jsonText == null) {
      throw GeminiException(
        'Réponse Gemini inattendue : ${_shorten(response.body)}',
      );
    }

    final result = jsonDecode(jsonText) as Map<String, dynamic>;
    final kcal = _numeric(result['kcal']);
    if (kcal == null) {
      throw GeminiException(
        "Gemini n'a pas trouvé de calories sur cette étiquette.",
      );
    }

    final name = (result['name'] as String?)?.trim();
    return (
      name: (name == null || name.isEmpty) ? 'Produit scanné' : name,
      kcal: kcal,
      proteinG: _numeric(result['proteinG']) ?? 0,
      carbsG: _numeric(result['carbsG']) ?? 0,
      fatG: _numeric(result['fatG']) ?? 0,
    );
  }

  String _shorten(String text) =>
      text.length <= 200 ? text : '${text.substring(0, 200)}…';

  double? _numeric(Object? value) => switch (value) {
    final num n => n.toDouble(),
    final String s => double.tryParse(s),
    _ => null,
  };
}

extension<T> on List<T> {
  T? get firstOrNull => isEmpty ? null : first;
}
