import 'package:app_muscu/core/platform/open_food_facts_client.dart';

/// Faux client OpenFoodFacts : n'appelle aucun réseau, renvoie seulement
/// [nextProduct] (`null` = échec ou produit inconnu, NU-07).
class FakeOpenFoodFactsClient implements OpenFoodFactsClient {
  OpenFoodFactsProduct? nextProduct;
  final List<String> lookups = [];

  @override
  Future<OpenFoodFactsProduct?> lookup(String barcode) async {
    lookups.add(barcode);
    return nextProduct;
  }
}
