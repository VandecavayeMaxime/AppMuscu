import 'package:drift/drift.dart' show Selectable;
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/database/app_database.dart';
import '../../../core/database/database_provider.dart';
import '../domain/app_language.dart';
import '../domain/app_theme.dart';

final settingsRepositoryProvider = Provider<SettingsRepository>(
  (ref) => SettingsRepository(ref.watch(appDatabaseProvider)),
);

/// Temps de repos global (ST-01), mis à jour en direct.
final defaultRestSecondsProvider = StreamProvider<int>(
  (ref) => ref.watch(settingsRepositoryProvider).watchDefaultRestSeconds(),
);

/// Son et vibration de fin de repos (ST-02).
final restSoundProvider = StreamProvider<bool>(
  (ref) => ref.watch(settingsRepositoryProvider).watchRestSound(),
);
final restVibrationProvider = StreamProvider<bool>(
  (ref) => ref.watch(settingsRepositoryProvider).watchRestVibration(),
);

/// Garder l'écran allumé pendant une séance (ST-04).
final keepScreenOnProvider = StreamProvider<bool>(
  (ref) => ref.watch(settingsRepositoryProvider).watchKeepScreenOn(),
);

/// Thème choisi (ST-03).
final appThemeProvider = StreamProvider<AppTheme>(
  (ref) => ref.watch(settingsRepositoryProvider).watchTheme(),
);

/// Langue choisie (D64).
final appLanguageProvider = StreamProvider<AppLanguage>(
  (ref) => ref.watch(settingsRepositoryProvider).watchLanguage(),
);

/// Objectif calorique quotidien (ST-05, NU-05).
final dailyCalorieGoalProvider = StreamProvider<int>(
  (ref) => ref.watch(settingsRepositoryProvider).watchDailyCalorieGoal(),
);

/// Objectifs de macros quotidiens, en grammes (ST-06, NU-09).
final carbsGoalProvider = StreamProvider<int>(
  (ref) => ref.watch(settingsRepositoryProvider).watchCarbsGoal(),
);
final proteinGoalProvider = StreamProvider<int>(
  (ref) => ref.watch(settingsRepositoryProvider).watchProteinGoal(),
);
final fatGoalProvider = StreamProvider<int>(
  (ref) => ref.watch(settingsRepositoryProvider).watchFatGoal(),
);

/// Clé API Gemini (D52), pour scanner l'étiquette nutritionnelle d'un
/// aliment ; `null` tant qu'elle n'a pas été réglée.
final geminiApiKeyProvider = StreamProvider<String?>(
  (ref) => ref.watch(settingsRepositoryProvider).watchGeminiApiKey(),
);

/// Version Pro débloquée (D63), achat unique à vie.
final isProProvider = StreamProvider<bool>(
  (ref) => ref.watch(settingsRepositoryProvider).watchIsPro(),
);

/// Réglages de l'app, rangés en clé → valeur dans la table settings. Une
/// clé absente = valeur par défaut.
class SettingsRepository {
  SettingsRepository(this._db);

  final AppDatabase _db;

  static const _defaultRestKey = 'default_rest_seconds';
  static const _restSoundKey = 'rest_sound';
  static const _restVibrationKey = 'rest_vibration';
  static const _keepScreenOnKey = 'keep_screen_on';
  static const _themeKey = 'theme';
  static const _languageKey = 'language';
  static const _dailyCalorieGoalKey = 'daily_calorie_goal';
  static const _carbsGoalKey = 'carbs_goal_g';
  static const _proteinGoalKey = 'protein_goal_g';
  static const _fatGoalKey = 'fat_goal_g';
  static const _geminiApiKeyKey = 'gemini_api_key';
  static const _isProKey = 'is_pro';

  /// Temps de repos global tant qu'il n'a pas été réglé (RG-09) : 2:00.
  static const fallbackRestSeconds = 120;

  /// Objectif calorique tant qu'il n'a pas été réglé (ST-05).
  static const fallbackDailyCalorieGoal = 2000;

  /// Objectifs de macros tant qu'ils n'ont pas été réglés (ST-06), proches
  /// d'une répartition courante (50 % glucides, 20 % protéines, 30 % lipides
  /// de l'objectif calorique par défaut).
  static const fallbackCarbsGoal = 250;
  static const fallbackProteinGoal = 100;
  static const fallbackFatGoal = 65;

  // ─── Temps de repos par défaut (ST-01) ─────────────────────────────────────

  Stream<int> watchDefaultRestSeconds() =>
      _watch(_defaultRestKey)
          .map((value) => int.tryParse(value ?? '') ?? fallbackRestSeconds);

  Future<void> setDefaultRestSeconds(int seconds) =>
      _set(_defaultRestKey, '$seconds');

  // ─── Fin du repos : son et vibration (ST-02) ───────────────────────────────

  Stream<bool> watchRestSound() => _watchBool(_restSoundKey, orElse: true);
  Future<void> setRestSound(bool on) => _setBool(_restSoundKey, on);

  Stream<bool> watchRestVibration() =>
      _watchBool(_restVibrationKey, orElse: true);
  Future<void> setRestVibration(bool on) => _setBool(_restVibrationKey, on);

  /// Son et vibration en une lecture, au moment de programmer la
  /// notification de fin de repos.
  Future<({bool sound, bool vibration})> readRestAlert() async => (
    sound: await _readBool(_restSoundKey, orElse: true),
    vibration: await _readBool(_restVibrationKey, orElse: true),
  );

  // ─── Écran allumé pendant une séance (ST-04) ───────────────────────────────

  Stream<bool> watchKeepScreenOn() =>
      _watchBool(_keepScreenOnKey, orElse: false);
  Future<void> setKeepScreenOn(bool on) => _setBool(_keepScreenOnKey, on);

  // ─── Thème (ST-03) ─────────────────────────────────────────────────────────

  Stream<AppTheme> watchTheme() => _watch(_themeKey)
      .map((value) => AppTheme.values.asNameMap()[value] ?? AppTheme.system);

  Future<void> setTheme(AppTheme theme) => _set(_themeKey, theme.name);

  // ─── Langue (D64) ───────────────────────────────────────────────────────

  Stream<AppLanguage> watchLanguage() => _watch(_languageKey)
      .map((value) => AppLanguage.values.asNameMap()[value] ?? AppLanguage.fr);

  Future<void> setLanguage(AppLanguage language) =>
      _set(_languageKey, language.name);

  // ─── Objectif calorique quotidien (ST-05, NU-05) ───────────────────────────

  Stream<int> watchDailyCalorieGoal() => _watch(_dailyCalorieGoalKey)
      .map((value) => int.tryParse(value ?? '') ?? fallbackDailyCalorieGoal);

  Future<void> setDailyCalorieGoal(int kcal) =>
      _set(_dailyCalorieGoalKey, '$kcal');

  // ─── Objectifs de macros quotidiens, en grammes (ST-06, NU-09) ─────────────

  Stream<int> watchCarbsGoal() =>
      _watch(_carbsGoalKey)
          .map((value) => int.tryParse(value ?? '') ?? fallbackCarbsGoal);
  Future<void> setCarbsGoal(int grams) => _set(_carbsGoalKey, '$grams');

  Stream<int> watchProteinGoal() =>
      _watch(_proteinGoalKey)
          .map((value) => int.tryParse(value ?? '') ?? fallbackProteinGoal);
  Future<void> setProteinGoal(int grams) => _set(_proteinGoalKey, '$grams');

  Stream<int> watchFatGoal() =>
      _watch(_fatGoalKey)
          .map((value) => int.tryParse(value ?? '') ?? fallbackFatGoal);
  Future<void> setFatGoal(int grams) => _set(_fatGoalKey, '$grams');

  // ─── Clé API Gemini (D52) ───────────────────────────────────────────────────

  Stream<String?> watchGeminiApiKey() =>
      _watch(_geminiApiKeyKey)
          .map((value) => (value?.isEmpty ?? true) ? null : value);
  Future<void> setGeminiApiKey(String? key) =>
      _set(_geminiApiKeyKey, key?.trim() ?? '');

  /// Lecture ponctuelle, au moment de scanner une étiquette (NU-10) : pas
  /// besoin de s'abonner au flux juste pour ça.
  Future<String?> readGeminiApiKey() async {
    final value = await _query(_geminiApiKeyKey).getSingleOrNull();
    return (value?.isEmpty ?? true) ? null : value;
  }

  // ─── Version Pro (D63), achat unique à vie ─────────────────────────────────

  Stream<bool> watchIsPro() => _watchBool(_isProKey, orElse: false);

  /// Lecture ponctuelle, au moment de vérifier un verrou (D63) : pas besoin
  /// de s'abonner au flux juste pour ça.
  Future<bool> readIsPro() => _readBool(_isProKey, orElse: false);

  /// Simule l'achat tant qu'il n'y a pas de compte Google Play Console pour
  /// un vrai achat intégré (D63) : à remplacer par un appel à Google Play
  /// Billing, sans changer ce qui lit [isProProvider] ailleurs dans l'app.
  Future<void> unlockPro() => setIsPro(true);

  /// Pour les tests : vérifier le comportement sans la version Pro (D63),
  /// ou la débloquer directement sans passer par [unlockPro].
  Future<void> setIsPro(bool isPro) => _setBool(_isProKey, isPro);

  // ─── Lecture et écriture d'une clé ─────────────────────────────────────────

  Selectable<String> _query(String key) => (_db.select(
    _db.settings,
  )..where((s) => s.key.equals(key))).map((row) => row.value);

  Stream<String?> _watch(String key) => _query(key).watchSingleOrNull();

  Future<void> _set(String key, String value) => _db
      .into(_db.settings)
      .insertOnConflictUpdate(SettingsCompanion.insert(key: key, value: value));

  Stream<bool> _watchBool(String key, {required bool orElse}) =>
      _watch(key).map((value) => value == null ? orElse : value == '1');

  Future<bool> _readBool(String key, {required bool orElse}) async {
    final value = await _query(key).getSingleOrNull();
    return value == null ? orElse : value == '1';
  }

  Future<void> _setBool(String key, bool on) => _set(key, on ? '1' : '0');
}
