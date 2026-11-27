import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/database/app_database.dart';
import '../../../core/platform/label_photo_capture.dart';
import '../../../core/widgets/empty_state.dart';
import '../../../l10n/generated/app_localizations.dart';
import '../data/exercise_photo_storage.dart';
import '../data/exercise_repository.dart';
import '../domain/exercise_enums.dart';
import '../domain/muscle_weights.dart';
import 'exercise_enum_labels.dart';
import 'exercise_providers.dart';

/// Création ([exerciseId] `null`) ou modification de la définition d'un
/// exercice perso (EX-04, EX-05). Les préférences se règlent dans la fiche.
/// Avec [variantOfId] : création d'une variante de cet exercice (D71, D77),
/// préremplie avec sa définition.
class ExerciseFormScreen extends ConsumerWidget {
  const ExerciseFormScreen({super.key, this.exerciseId, this.variantOfId});

  final String? exerciseId;
  final String? variantOfId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final id = exerciseId ?? variantOfId;
    if (id == null) return const _ExerciseForm();
    final l10n = AppLocalizations.of(context)!;
    final isVariant = variantOfId != null;

    return ref
        .watch(exerciseProvider(id))
        .when(
          skipLoadingOnReload: true,
          data: (exercise) =>
              exercise != null && (isVariant || exercise.isCustom)
              ? (isVariant
                    ? _ExerciseForm(variantOf: exercise)
                    : _ExerciseForm(initial: exercise))
              : Scaffold(
                  appBar: AppBar(),
                  body: EmptyState(
                    icon: Icons.error_outline,
                    title: l10n.exerciseNotFoundTitle,
                  ),
                ),
          loading: () =>
              const Scaffold(body: Center(child: CircularProgressIndicator())),
          error: (error, _) => Scaffold(
            appBar: AppBar(),
            body: EmptyState(
              icon: Icons.error_outline,
              title: l10n.genericErrorTitle,
              message: '$error',
            ),
          ),
        );
  }
}

class _ExerciseForm extends ConsumerStatefulWidget {
  const _ExerciseForm({this.initial, this.variantOf});

  /// Exercice à modifier ; `null` pour une création.
  final Exercise? initial;

  /// Création d'une variante de cet exercice (D77) : sa définition sert de
  /// point de départ, et on saisit un libellé plutôt qu'un nom.
  final Exercise? variantOf;

  @override
  ConsumerState<_ExerciseForm> createState() => _ExerciseFormState();
}

class _ExerciseFormState extends ConsumerState<_ExerciseForm> {
  final _formKey = GlobalKey<FormState>();
  late final _nameController = TextEditingController(
    text: widget.initial?.name,
  );
  late final _instructionsController = TextEditingController(
    text: _source?.instructions,
  );

  /// Libellé de la variante (D77) : à la place du nom pour une nouvelle
  /// variante, ou pour modifier une variante perso.
  late final _labelController = TextEditingController(
    text: widget.initial?.variantLabel,
  );

  /// Définition de départ : l'exercice modifié, ou celui dont on crée une
  /// variante.
  Exercise? get _source => widget.initial ?? widget.variantOf;

  /// Saisie d'un libellé plutôt que d'un nom : nouvelle variante, ou
  /// variante perso modifiée.
  bool get _asVariant =>
      widget.variantOf != null || widget.initial?.familyId != null;

  late BodyPart? _bodyPart = _source?.bodyPart;
  late final _secondaryMuscles = {
    if (_source case final initial?)
      for (final muscle in otherMuscles(
        initial.muscleWeights,
        initial.bodyPart,
      ))
        muscle.key,
  };
  late Equipment? _equipment = _source?.equipment;
  late TrackingType _trackingType =
      _source?.trackingType ?? TrackingType.weightReps;
  late bool _isUnilateral = _source?.isUnilateral ?? false;

  /// Photo déjà enregistrée (`null` si aucune, ou si retirée) ; une nouvelle
  /// photo prise reste en mémoire (`_pendingPhoto`) jusqu'à l'enregistrement.
  late String? _photoPath = widget.initial?.photoPath;
  Uint8List? _pendingPhoto;

  /// Erreur venant de la base (nom déjà pris), affichée sous le champ Nom.
  String? _nameError;
  bool _saving = false;

  bool get _isEditing => widget.initial != null;

  @override
  void dispose() {
    _nameController.dispose();
    _instructionsController.dispose();
    _labelController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return Scaffold(
      appBar: AppBar(
        title: Text(
          _isEditing
              ? l10n.editExerciseTitle
              : widget.variantOf != null
              ? l10n.newVariantTitle
              : l10n.newExerciseTitle,
        ),
        actions: [
          TextButton(
            onPressed: _saving ? null : _save,
            child: Text(l10n.saveAction),
          ),
        ],
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (_asVariant)
              ..._labelFields(l10n)
            else
              TextFormField(
                controller: _nameController,
                autofocus: !_isEditing,
                textCapitalization: TextCapitalization.sentences,
                decoration: InputDecoration(
                  labelText: l10n.nameFieldLabel,
                  errorText: _nameError,
                ),
                validator: (value) => (value == null || value.trim().isEmpty)
                    ? l10n.nameRequired
                    : null,
                onChanged: (_) {
                  if (_nameError != null) setState(() => _nameError = null);
                },
              ),
            const SizedBox(height: 16),
            _photoSection(),
            const SizedBox(height: 16),
            DropdownButtonFormField<BodyPart>(
              initialValue: _bodyPart,
              decoration: InputDecoration(labelText: l10n.bodyPartFieldLabel),
              items: [
                for (final value in BodyPart.values)
                  DropdownMenuItem(
                    value: value,
                    child: Text(value.label(context)),
                  ),
              ],
              onChanged: (value) => setState(() {
                _bodyPart = value;
                // Le groupe principal ne peut pas être aussi secondaire.
                _secondaryMuscles.remove(value);
              }),
              validator: (value) => value == null ? l10n.chooseBodyPart : null,
            ),
            const SizedBox(height: 16),
            Text(
              l10n.secondaryMusclesOptionalLabel,
              style: Theme.of(context).textTheme.labelLarge,
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 4,
              children: [
                for (final muscle in muscleMapBodyParts)
                  if (muscle != _bodyPart)
                    FilterChip(
                      label: Text(muscle.label(context)),
                      selected: _secondaryMuscles.contains(muscle),
                      onSelected: (selected) => setState(() {
                        if (selected) {
                          _secondaryMuscles.add(muscle);
                        } else {
                          _secondaryMuscles.remove(muscle);
                        }
                      }),
                    ),
              ],
            ),
            const SizedBox(height: 16),
            DropdownButtonFormField<Equipment>(
              initialValue: _equipment,
              decoration: InputDecoration(labelText: l10n.equipmentFieldLabel),
              items: [
                for (final value in Equipment.values)
                  DropdownMenuItem(
                    value: value,
                    child: Text(value.label(context)),
                  ),
              ],
              onChanged: (value) => _equipment = value,
              validator: (value) => value == null ? l10n.chooseEquipment : null,
            ),
            const SizedBox(height: 24),
            Text(
              l10n.trackingTypeFieldLabel,
              style: Theme.of(context).textTheme.labelLarge,
            ),
            const SizedBox(height: 8),
            SegmentedButton<TrackingType>(
              showSelectedIcon: false,
              segments: [
                for (final value in TrackingType.values)
                  ButtonSegment(
                    value: value,
                    label: Text(value.label(context)),
                  ),
              ],
              selected: {_trackingType},
              onSelectionChanged: (selection) =>
                  setState(() => _trackingType = selection.single),
            ),
            // Un côté à la fois (D73) : sans objet pour une durée.
            if (_trackingType != TrackingType.duration)
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(l10n.unilateralSwitchLabel),
                subtitle: Text(l10n.unilateralSwitchHint),
                value: _isUnilateral,
                onChanged: (value) => setState(() => _isUnilateral = value),
              ),
            const SizedBox(height: 24),
            TextFormField(
              controller: _instructionsController,
              minLines: 3,
              maxLines: 8,
              textCapitalization: TextCapitalization.sentences,
              decoration: InputDecoration(
                labelText: l10n.instructionsOptionalLabel,
                alignLabelWithHint: true,
              ),
            ),
          ],
        ),
      ),
    );
  }

  /// Variante (D77) : la famille (ou l'exercice seul) dont elle fait partie,
  /// puis son libellé, unique dans la famille.
  List<Widget> _labelFields(AppLocalizations l10n) {
    final names = ref.watch(familyNamesProvider);
    final variantOf = widget.variantOf;
    final familyName = variantOf != null
        ? names[variantOf.familyId] ?? variantOf.name
        : names[widget.initial!.familyId] ?? '';
    return [
      Text(
        l10n.variantOfLabel(familyName),
        style: Theme.of(context).textTheme.titleMedium,
      ),
      const SizedBox(height: 8),
      TextFormField(
        controller: _labelController,
        autofocus: !_isEditing,
        textCapitalization: TextCapitalization.sentences,
        decoration: InputDecoration(
          labelText: l10n.variantLabelFieldLabel,
          hintText: l10n.variantLabelHint,
          errorText: _nameError,
        ),
        validator: (value) => (value == null || value.trim().isEmpty)
            ? l10n.variantLabelRequired
            : null,
        onChanged: (_) {
          if (_nameError != null) setState(() => _nameError = null);
        },
      ),
    ];
  }

  /// Photo de l'exercice perso (EX-04, EX-05), à la place de l'image
  /// générique : un aperçu, et un bouton pour la prendre ou la retirer.
  Widget _photoSection() {
    final pending = _pendingPhoto;
    final path = _photoPath;
    return Row(
      children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(8),
          child: SizedBox(
            width: 64,
            height: 64,
            child: pending != null
                ? Image.memory(pending, fit: BoxFit.cover)
                : path != null
                ? Image.file(File(path), fit: BoxFit.cover)
                : Container(
                    color: Theme.of(context)
                        .colorScheme
                        .surfaceContainerHighest,
                    child: const Icon(Icons.image_outlined),
                  ),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: TextButton(
            onPressed: _takePhoto,
            child: Text(
              pending != null || path != null
                  ? AppLocalizations.of(context)!.changePhotoAction
                  : AppLocalizations.of(context)!.takePhotoAction,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
          ),
        ),
        if (pending != null || path != null)
          IconButton(
            tooltip: AppLocalizations.of(context)!.removePhotoTooltip,
            icon: const Icon(Icons.delete_outline),
            onPressed: () => setState(() {
              _pendingPhoto = null;
              _photoPath = null;
            }),
          ),
      ],
    );
  }

  Future<void> _takePhoto() async {
    final bytes = await ref.read(labelPhotoCaptureProvider).capture();
    if (bytes != null && mounted) {
      setState(() {
        _pendingPhoto = bytes;
        _photoPath = null;
      });
    }
  }

  /// Enregistre (ou retire) le fichier photo après la création/modification
  /// de l'exercice : il faut son identifiant pour nommer le fichier, connu
  /// seulement après [ExerciseRepository.createCustom].
  Future<void> _savePhoto(String id) async {
    final original = widget.initial?.photoPath;
    final pending = _pendingPhoto;
    final storage = ref.read(exercisePhotoStorageProvider);
    final repository = ref.read(exerciseRepositoryProvider);
    if (pending != null) {
      final newPath = await storage.save(id, pending);
      if (original != null) await storage.delete(original);
      await repository.setPhotoPath(id, newPath);
    } else if (_photoPath == null && original != null) {
      await storage.delete(original);
      await repository.setPhotoPath(id, null);
    }
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _saving = true);

    final repository = ref.read(exerciseRepositoryProvider);
    final text = _instructionsController.text.trim();
    final instructions = text.isEmpty ? null : text;
    try {
      final variantOf = widget.variantOf;
      if (variantOf != null) {
        final created = await repository.createVariant(
          source: variantOf,
          sourceLabel: variantOf.variantChipLabel(context),
          label: _labelController.text,
          equipment: _equipment!,
          bodyPart: _bodyPart!,
          secondaryMuscles: _secondaryMuscles.toList(),
          trackingType: _trackingType,
          instructions: instructions,
          isUnilateral: _trackingType != TrackingType.duration && _isUnilateral,
        );
        await _savePhoto(created.id);
        if (mounted) context.pop(created.id);
      } else if (_isEditing) {
        final initial = widget.initial!;
        await repository.updateCustom(
          initial.id,
          name: initial.familyId != null ? initial.name : _nameController.text,
          equipment: _equipment!,
          bodyPart: _bodyPart!,
          secondaryMuscles: _secondaryMuscles.toList(),
          trackingType: _trackingType,
          instructions: instructions,
          isUnilateral: _trackingType != TrackingType.duration && _isUnilateral,
        );
        if (initial.familyId != null &&
            _labelController.text.trim() != initial.variantLabel) {
          await repository.renameVariant(initial, _labelController.text);
        }
        await _savePhoto(initial.id);
        if (mounted) context.pop();
      } else {
        // Le nouvel identifiant est renvoyé à l'écran précédent : le
        // sélecteur d'exercices s'en sert pour le cocher.
        final created = await repository.createCustom(
          name: _nameController.text,
          equipment: _equipment!,
          bodyPart: _bodyPart!,
          secondaryMuscles: _secondaryMuscles.toList(),
          trackingType: _trackingType,
          instructions: instructions,
          isUnilateral: _trackingType != TrackingType.duration && _isUnilateral,
        );
        await _savePhoto(created.id);
        if (mounted) context.pop(created.id);
      }
    } on DuplicateExerciseNameException {
      setState(() {
        _nameError = AppLocalizations.of(context)!.duplicateNameError;
        _saving = false;
      });
    } on DuplicateVariantLabelException {
      setState(() {
        _nameError = AppLocalizations.of(context)!.duplicateVariantLabelError;
        _saving = false;
      });
    }
  }
}
