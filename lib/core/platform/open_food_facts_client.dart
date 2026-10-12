import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

/// Interroge OpenFoodFacts pour un code-barre (NU-07) : seule exception à la
/// contrainte « 100 % hors-ligne » du projet (D47). Les tests la remplacent
/// par une fausse implémentation.
final openFoodFactsClientProvider = Provider<OpenFoodFactsClient>(
  (ref) => HttpOpenFoodFactsClient(),
);

/// Infos nutritionnelles d'un produit, pour sa portion de 100 g (format
/// renvoyé par OpenFoodFacts).
typedef OpenFoodFactsProduct = ({
  String name,
  double kcal,
  double proteinG,
  double carbsG,
  double fatG,
});

abstract interface class OpenFoodFactsClient {
  /// `null` si le produit est inconnu d'OpenFoodFacts, ou en cas d'échec
  /// (pas de réseau…) : les deux cas se traitent pareil côté UI (NU-07).
  Future<OpenFoodFactsProduct?> lookup(String barcode);
}

/// Implémentation réelle, via l'API ouverte d'OpenFoodFacts (pas de clé).
class HttpOpenFoodFactsClient implements OpenFoodFactsClient {
  @override
  Future<OpenFoodFactsProduct?> lookup(String barcode) async {
    try {
      final uri = Uri.https(
        'world.openfoodfacts.org',
        '/api/v2/product/$barcode.json',
        {'fields': 'product_name,nutriments'},
      );
      final response = await http.get(uri).timeout(const Duration(seconds: 10));
      if (response.statusCode != 200) return null;

      final body = jsonDecode(response.body) as Map<String, dynamic>;
      if (body['status'] != 1) return null; // produit inconnu

      final product = body['product'] as Map<String, dynamic>;
      final nutriments = product['nutriments'] as Map<String, dynamic>?;
      if (nutriments == null) return null;

      final kcal = _numeric(nutriments['energy-kcal_100g']);
      if (kcal == null) return null; // pas de quoi remplir le formulaire

      final name = (product['product_name'] as String?)?.trim();
      return (
        name: (name == null || name.isEmpty) ? 'Produit scanné' : name,
        kcal: kcal,
        proteinG: _numeric(nutriments['proteins_100g']) ?? 0,
        carbsG: _numeric(nutriments['carbohydrates_100g']) ?? 0,
        fatG: _numeric(nutriments['fat_100g']) ?? 0,
      );
    } on Exception catch (error) {
      debugPrint('Recherche OpenFoodFacts impossible : $error');
      return null;
    }
  }

  double? _numeric(Object? value) => switch (value) {
    final num n => n.toDouble(),
    final String s => double.tryParse(s),
    _ => null,
  };
}
