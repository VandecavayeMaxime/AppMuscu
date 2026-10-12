import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/platform/barcode_scanner.dart';
import '../../../core/platform/gemini_client.dart';
import '../../../core/platform/label_photo_capture.dart';
import '../../../core/platform/open_food_facts_client.dart';
import '../../../core/utils/input_parsing.dart';
import '../../../core/utils/weight_format.dart';
import '../../settings/data/settings_repository.dart';
import '../data/food_repository.dart';

/// Création ou modification d'un aliment (NU-02), avec des boutons pour
/// scanner son code-barre (OpenFoodFacts, NU-07, NU-08) ou photographier son
/// étiquette nutritionnelle (Gemini, NU-10) et pré-remplir les champs.
class FoodFormScreen extends ConsumerStatefulWidget {
  const FoodFormScreen({super.key, this.foodId});

  /// `null` = création ; sinon modification de cet aliment.
  final String? foodId;

  @override
  ConsumerState<FoodFormScreen> createState() => _FoodFormScreenState();
}

class _FoodFormScreenState extends ConsumerState<FoodFormScreen> {
  final _nameController = TextEditingController();
  final _portionController = TextEditingController(text: '100 g');
  final _kcalController = TextEditingController();
  final _proteinController = TextEditingController();
  final _carbsController = TextEditingController();
  final _fatController = TextEditingController();
  String? _barcode;
  String? _error;
  bool _saving = false;
  bool _loaded = false;
  bool _analyzingLabel = false;

  @override
  void initState() {
    super.initState();
    _loadExisting();
  }

  @override
  void dispose() {
    _nameController.dispose();
    _portionController.dispose();
    _kcalController.dispose();
    _proteinController.dispose();
    _carbsController.dispose();
    _fatController.dispose();
    super.dispose();
  }

  Future<void> _loadExisting() async {
    final id = widget.foodId;
    if (id == null || _loaded) return;
    final food = await ref.read(foodRepositoryProvider).findById(id);
    if (food == null || !mounted) return;
    setState(() {
      _nameController.text = food.name;
      _portionController.text = food.portionLabel;
      _kcalController.text = formatNumber(food.kcal);
      _proteinController.text = formatNumber(food.proteinG);
      _carbsController.text = formatNumber(food.carbsG);
      _fatController.text = formatNumber(food.fatG);
      _barcode = food.barcode;
      _loaded = true;
    });
  }

  Future<void> _scan() async {
    final barcode = await ref.read(barcodeScannerProvider).scan(context);
    if (barcode == null || !mounted) return;

    // NU-08 : un aliment avec ce code-barre existe déjà, on va direct sur sa
    // fiche plutôt que d'en recréer un.
    final existing = await ref
        .read(foodRepositoryProvider)
        .findByBarcode(barcode);
    if (existing != null) {
      if (!mounted) return;
      context.pushReplacement('/nutrition/aliments/${existing.id}/modifier');
      return;
    }

    final product = await ref.read(openFoodFactsClientProvider).lookup(barcode);
    if (!mounted) return;
    if (product == null) {
      setState(
        () => _error =
            "Produit introuvable (pas de réseau, ou code inconnu "
            "d'OpenFoodFacts). Remplis l'aliment à la main.",
      );
      return;
    }
    setState(() {
      _error = null;
      _barcode = barcode;
      _nameController.text = product.name;
      _portionController.text = '100 g';
      _kcalController.text = formatNumber(product.kcal);
      _proteinController.text = formatNumber(product.proteinG);
      _carbsController.text = formatNumber(product.carbsG);
      _fatController.text = formatNumber(product.fatG);
    });
  }

  /// Photographie l'étiquette nutritionnelle et pré-remplit les champs
  /// via Gemini (NU-10, D52) : un pré-remplissage modifiable, comme le scan
  /// de code-barre — l'analyse d'une petite étiquette se trompe assez
  /// souvent pour que ça reste indispensable.
  Future<void> _scanLabel() async {
    final apiKey = await ref
        .read(settingsRepositoryProvider)
        .readGeminiApiKey();
    if (apiKey == null) {
      setState(
        () => _error =
            'Renseigne une clé API Gemini dans Réglages pour scanner une '
            'étiquette.',
      );
      return;
    }

    final photo = await ref.read(labelPhotoCaptureProvider).capture();
    if (photo == null || !mounted) return;

    setState(() => _analyzingLabel = true);
    GeminiLabelResult? result;
    String? failureMessage;
    try {
      result = await ref.read(geminiClientProvider).analyzeLabel(photo, apiKey);
    } on GeminiException catch (error) {
      failureMessage = error.message;
    }
    if (!mounted) return;

    if (result == null) {
      setState(() {
        _analyzingLabel = false;
        _error =
            failureMessage ??
            "Analyse impossible. Remplis l'aliment à la main.";
      });
      return;
    }
    final food = result;
    setState(() {
      _analyzingLabel = false;
      _error = null;
      _nameController.text = food.name;
      _portionController.text = '100 g';
      _kcalController.text = formatNumber(food.kcal);
      _proteinController.text = formatNumber(food.proteinG);
      _carbsController.text = formatNumber(food.carbsG);
      _fatController.text = formatNumber(food.fatG);
    });
  }

  Future<void> _save() async {
    final name = _nameController.text.trim();
    final portion = _portionController.text.trim();
    final kcal = parseDecimal(_kcalController.text);
    final protein = parseDecimal(_proteinController.text) ?? 0;
    final carbs = parseDecimal(_carbsController.text) ?? 0;
    final fat = parseDecimal(_fatController.text) ?? 0;

    if (name.isEmpty || portion.isEmpty || kcal == null) {
      setState(
        () => _error = 'Le nom, la portion et les calories sont obligatoires.',
      );
      return;
    }

    setState(() {
      _error = null;
      _saving = true;
    });

    final repository = ref.read(foodRepositoryProvider);
    final id = widget.foodId;
    String resultId;
    if (id == null) {
      final food = await repository.create(
        name: name,
        portionLabel: portion,
        kcal: kcal,
        proteinG: protein,
        carbsG: carbs,
        fatG: fat,
        barcode: _barcode,
      );
      resultId = food.id;
    } else {
      await repository.update(
        id,
        name: name,
        portionLabel: portion,
        kcal: kcal,
        proteinG: protein,
        carbsG: carbs,
        fatG: fat,
        barcode: _barcode,
      );
      resultId = id;
    }
    if (mounted) context.pop(resultId);
  }

  Future<void> _archive() async {
    final id = widget.foodId;
    if (id == null) return;
    await ref.read(foodRepositoryProvider).archive(id);
    if (mounted) context.pop();
  }

  @override
  Widget build(BuildContext context) {
    final isEditing = widget.foodId != null;

    return Scaffold(
      appBar: AppBar(
        title: Text(isEditing ? 'Modifier l’aliment' : 'Nouvel aliment'),
        actions: [
          if (isEditing)
            IconButton(
              onPressed: _archive,
              icon: const Icon(Icons.delete_outline),
              tooltip: 'Supprimer',
            ),
          TextButton(
            onPressed: _saving ? null : _save,
            child: const Text('Enregistrer'),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              OutlinedButton.icon(
                onPressed: _scan,
                icon: const Icon(Icons.qr_code_scanner),
                label: const Text('Scanner un code-barre'),
              ),
              OutlinedButton.icon(
                onPressed: _analyzingLabel ? null : _scanLabel,
                icon: _analyzingLabel
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.camera_alt_outlined),
                label: const Text('Scanner une étiquette'),
              ),
            ],
          ),
          if (_barcode != null)
            Padding(
              padding: const EdgeInsets.only(top: 4),
              child: Text(
                'Code-barre : $_barcode',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ),
          const SizedBox(height: 16),
          if (_error != null) ...[
            Text(
              _error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
            const SizedBox(height: 8),
          ],
          TextField(
            controller: _nameController,
            decoration: const InputDecoration(labelText: 'Nom'),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: _portionController,
            decoration: const InputDecoration(
              labelText: 'Portion de référence',
              hintText: '100 g, 1 œuf, 1 part…',
            ),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: _kcalController,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(labelText: 'Calories (kcal)'),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: _proteinController,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(labelText: 'Protéines (g)'),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: _carbsController,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(labelText: 'Glucides (g)'),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: _fatController,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(labelText: 'Lipides (g)'),
          ),
        ],
      ),
    );
  }
}
