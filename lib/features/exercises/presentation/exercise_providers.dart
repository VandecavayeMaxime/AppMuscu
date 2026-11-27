import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/database/app_database.dart';
import '../../workout/data/workout_repository.dart';
import '../data/exercise_repository.dart';
import '../domain/exercise_enums.dart';
import '../domain/exercise_families.dart';

/// Critères de la liste d'exercices : texte recherché et filtres (EX-02,
/// EX-03). Plusieurs valeurs à la fois par catégorie (groupe musculaire,
/// équipement), comme Strong.
typedef ExerciseFilter = ({
  String search,
  Set<BodyPart> bodyParts,
  Set<Equipment> equipment,
});

/// Les deux usages de la liste d'exercices : l'onglet Exercices et le
/// sélecteur (séance, modèle). Chacun garde ses propres critères.
enum ExerciseListMode { library, picker }

/// Critères choisis dans la liste d'exercices. Un `Notifier` garde un état et
/// expose les méthodes pour le modifier ; les écrans qui le regardent sont
/// reconstruits à chaque changement.
class ExerciseFilterNotifier extends Notifier<ExerciseFilter> {
  @override
  ExerciseFilter build() =>
      (search: '', bodyParts: const {}, equipment: const {});

  void search(String text) => state = (
    search: text,
    bodyParts: state.bodyParts,
    equipment: state.equipment,
  );

  void toggleBodyPart(BodyPart bodyPart) => state = (
    search: state.search,
    bodyParts: _toggled(state.bodyParts, bodyPart),
    equipment: state.equipment,
  );

  void toggleEquipment(Equipment equipment) => state = (
    search: state.search,
    bodyParts: state.bodyParts,
    equipment: _toggled(state.equipment, equipment),
  );

  void clearFilters() =>
      state = (search: state.search, bodyParts: const {}, equipment: const {});

  static Set<T> _toggled<T>(Set<T> values, T value) => values.contains(value)
      ? ({...values}..remove(value))
      : {...values, value};
}

/// Un jeu de critères par usage (`.family`). `.autoDispose` : ceux du
/// sélecteur repartent de zéro à chaque ouverture.
final exerciseFilterProvider = NotifierProvider.autoDispose
    .family<ExerciseFilterNotifier, ExerciseFilter, ExerciseListMode>(
      (mode) => ExerciseFilterNotifier(),
    );

/// Familles d'exercices (D69), par identifiant, mises à jour en direct.
final exerciseFamiliesProvider = StreamProvider<Map<String, ExerciseFamily>>(
  (ref) => ref.watch(exerciseRepositoryProvider).watchFamilies(),
);

/// Nom de chaque famille par identifiant, pour nommer une variante
/// « Famille · Libellé » partout dans l'app (D77, `exerciseTitle`). Vide
/// tant que les familles ne sont pas lues : on affiche alors le nom complet.
final familyNamesProvider = Provider<Map<String, String>>((ref) {
  final families = ref.watch(exerciseFamiliesProvider).value ?? const {};
  return {for (final f in families.values) f.id: f.name};
});

/// Exercices filtrés (groupe musculaire, équipement), sans la recherche,
/// mis à jour en direct.
final _filteredExercisesProvider = StreamProvider.autoDispose
    .family<List<Exercise>, ExerciseListMode>((ref, mode) {
      final filter = ref.watch(exerciseFilterProvider(mode));
      return ref
          .watch(exerciseRepositoryProvider)
          .watchExercises(
            bodyParts: filter.bodyParts,
            equipment: filter.equipment,
          );
    });

/// Lignes de la bibliothèque (EX-02, D69) : une par famille ou exercice seul,
/// correspondant aux critères, mises à jour en direct.
final exerciseListProvider = Provider.autoDispose
    .family<AsyncValue<List<LibraryRow>>, ExerciseListMode>((ref, mode) {
      final search = ref.watch(
        exerciseFilterProvider(mode).select((f) => f.search),
      );
      final exercises = ref.watch(_filteredExercisesProvider(mode));
      final families = ref.watch(exerciseFamiliesProvider);
      // `.value` garde la liste précédente pendant un rechargement (filtre
      // changé) : pas de clignotement.
      final list = exercises.value;
      final byId = families.value;
      if (list != null && byId != null) {
        return AsyncData(libraryRows(list, byId, search: search));
      }
      if (exercises case AsyncError(:final error, :final stackTrace)) {
        return AsyncError(error, stackTrace);
      }
      if (families case AsyncError(:final error, :final stackTrace)) {
        return AsyncError(error, stackTrace);
      }
      return const AsyncLoading();
    });

/// Variantes d'une famille, dans l'ordre de la famille (fiche, D77).
final familyVariantsProvider = StreamProvider.autoDispose
    .family<List<Exercise>, String>(
      (ref, familyId) => ref
          .watch(exerciseRepositoryProvider)
          .watchFamilyVariants(familyId)
          .map(sortVariants),
    );

/// Un exercice précis, mis à jour en direct (fiche, formulaire).
///
/// `.family` : un provider par identifiant ; `.autoDispose` : libéré quand
/// plus aucun écran ne l'utilise.
final exerciseProvider = StreamProvider.autoDispose.family<Exercise?, String>(
  (ref, id) => ref.watch(exerciseRepositoryProvider).watchExercise(id),
);

/// Nombre de fois fait, par exercice (EX-02, WO-04), affiché à droite dans
/// la bibliothèque et le sélecteur.
final exerciseUsageCountsProvider =
    StreamProvider.autoDispose<Map<String, int>>(
      (ref) => ref.watch(workoutRepositoryProvider).watchExerciseUsageCounts(),
    );

/// Historique d'un exercice (onglet Historique de la fiche).
final exerciseHistoryProvider = StreamProvider.autoDispose
    .family<List<ExerciseSession>, String>(
      (ref, id) =>
          ref.watch(workoutRepositoryProvider).watchExerciseHistory(id),
    );
