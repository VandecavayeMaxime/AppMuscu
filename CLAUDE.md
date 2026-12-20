# AppMuscu — notes pour Claude

Application Android de suivi de musculation inspirée de Strong. Projet perso d'un **débutant en Flutter** : on travaille **en français**, on explique chaque notion nouvelle, et on garde l'interface minimaliste.

## Documents de référence (à tenir à jour)

- `docs/SPEC.md` : exigences (EX, WO, RT, TP, ST…), règles RG-xx, **journal des décisions §9** (D1…D12). Toute nouvelle décision de l'utilisateur y est notée.
- `docs/ARCHITECTURE.md` : stack, routes (§2), modèle de données et migrations (§3), points techniques (§4), stratégie et pièges de test (§5), **plan de développement §7** (jalons cochés ✅).
- `docs/INSTALLATION.md` : environnement Windows et dépannage (Avast, Android CLI, Xiaomi, débogage Wi-Fi).

## Conventions de code

- **Material : toujours `import 'package:material_ui/material_ui.dart'`**, jamais `package:flutter/material.dart` (Material est sorti du framework depuis Flutter 3.44 ; les deux copies ont des types incompatibles). Les helpers de `flutter_test` qui cherchent des widgets Material échouent (ex. `tester.pageBack()` → `tester.tap(find.byType(BackButton))`).
- **Riverpod 3** sans générateur (`Provider`, `StreamProvider`, `Notifier`, `.autoDispose.family`). `AsyncValue.value` (plus de `valueOrNull`). `when(skipLoadingOnReload: true)` pour éviter les clignotements.
- **Drift** : tables dans `lib/core/database/tables.dart`. Les `clientDefault` sont recopiés dans le code généré (tout ce qu'ils utilisent doit être public et importé dans `app_database.dart`). **Changer la structure** = incrémenter `schemaVersion`, `dart run build_runner build`, `dart run drift_dev make-migrations`, écrire `fromXToY` dans `app_database.dart`, compléter `test/drift/app_database/migration_test.dart`. Schéma actuel : **v26**. Une colonne liste (comme `exercises.secondary_muscles`) se déclare avec `.map(const MonConvertisseur())`, un `TypeConverter` public (voir `BodyPartListConverter` dans tables.dart) ; les schémas figés (`test/drift/app_database/generated/schema_vN.dart`) gardent le type SQL brut (`String`), sans le convertisseur. Une migration n'ajoute pas forcément de colonne : `make-migrations` accepte un bond de version sans rien de structurel (schéma figé identique au précédent), juste pour rattacher une étape `fromXToY` qui corrige des valeurs déjà en base (v6 : renommage de valeurs d'un `enum` ; v7 : 73 exercices intégrés de plus ; v8 : leurs noms réécrits en anglais). Un index déclaré avec `@TableIndex`/`@TableIndex.sql` sur une table créée en migration doit être créé explicitement (`m.createIndex(schema.xxx)`) : `m.createTable` seul ne suffit pas (v9 : table `body_measurements`). v10 : 2 colonnes de plus sur cette table (tours de fesses et d'avant-bras). v11 : type de suivi de 2 exercices intégrés changé en données (Chest Dip, Tricep Dip → poids + reps), sans rien structurel. v12 : « Trapèzes » scindé en haut et milieu/bas. v13 : bibliothèque élargie à 528 exercices (445 de plus, à partir du jeu ouvert RepDB), avec illustration par exercice (`core/database/seed/exercise_media.dart`, assets `assets/exercises/images/`, licence RepDB créditée dans Réglages). v14–v16 : nutrition (désactivée depuis). v17 : photo d'un exercice perso. v18–v19 : muscles secondaires d'exercices intégrés corrigés (données seulement). v20 : familles d'exercices (`exercise_families`, `exercises.family_id`, source `tools/families/families.py` → `python tools/families/export_dart.py`), muscles pondérés (`exercises.muscle_weights`, `secondary_muscles` n'est plus utilisée), 5 doublons fusionnés. v21 : libellé court des variantes (`exercises.variant_label`, `tools/families/labels.py`). v22 : un côté à la fois (`exercises.is_unilateral`, `workout_sets.reps_right` ; `reps` = côté gauche). v23 : côté droit prévu dans les modèles (`template_sets.reps_right`, `workout_sets.planned_reps_right`). v24–v26 : fiches intégrées corrigées (Back Lever, Ball Pike, puis les muscles de 6 exercices ; données seulement, `builtInExercisesFixedInV24`/`V25`/`V26`, `_refreshBuiltIns`). Les illustrations 3D (D66) viennent de `tools/illustrations/` : `scripts/export_app.py` génère `core/database/seed/exercise_media_3d.dart` et `assets/exercises/3d/` ; leurs couleurs suivent les muscles de la bibliothèque (refaire le rendu après une correction de muscles).
- Architecture par fonctionnalité : `lib/features/<f>/{data,domain,presentation}`. Règles métier = fonctions pures dans `domain/` (testées sans Flutter). La base est la source de vérité ; l'UI observe des flux.
- Chaque écriture de séance met à jour `workouts.updated_at` (sync future). Suppressions douces sauf séance abandonnée.
- Chronomètres : `clockTickProvider` (toutes les 200 ms). Heure : `clock.now()` (package `clock`), jamais `DateTime.now()`.

## Commandes (PowerShell)

Le terminal de Claude doit d'abord recharger le PATH : `$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::ExpandEnvironmentVariables([Environment]::GetEnvironmentVariable('Path','User'))`

- `dart format lib test` puis `flutter analyze` (doit afficher « No issues found! »)
- `flutter test --timeout 60s` (tous les tests doivent passer). Si `sqlite3.dll` est verrouillé : `Get-Process flutter_tester | Stop-Process -Force` (sans toucher aux processus `flutter_tools … daemon/debug_adapter` de VS Code).
- `dart run build_runner build` après modification des tables.
- `flutter build apk --debug --target-platform android-arm64`

## Tests

- Tests de widgets via `testApp(description, (tester) async {...}, setUp: (db) async {...})` dans `test/helpers/pump_app.dart` : app complète, base en mémoire, chronomètres figés, fausses notifications (`notificationsOf(tester)`, `.tap()` pour simuler un toucher) et fausse mise en veille (`screenAwakeOf(tester)`). L'app est démontée **dans** le test (minuteur Drift).
- Données de test : `test/helpers/test_database.dart` (`createTestDatabase()`, `addWorkout(db, day:, sets: [TestSet(80, 8)], …)`, `addTemplate(db, sets: [(80, 8)])`, `addEmptyTemplate(db)` (toute séance part d'un modèle : les tests de séance démarrent « Séance libre », un modèle vide), ids `benchPressId`, `squatId`, `pullUpId`).
- Familles (D69, D77) : une variante n'apparaît plus sous son nom complet. Dans la bibliothèque et en titre de fiche : le nom de la famille (`listedName('Bench Press (Barbell)')` → « Bench Press ») ; ailleurs : `shownName(...)` → « Bench Press · Barre ». Les aides ci-dessous passent par la famille (feuille de variantes dans le sélecteur, puce dans la fiche).
- Liste d'exercices (523, une ligne par famille, en ordre alphabétique) : `checkExercise(tester, nom)` (coche) et `tapExercise(tester, nom)` (ouvre) remontent d'abord la liste tout en haut, puis défilent vers le bas jusqu'au nom, pour marcher quel que soit l'ordre des appels. `findExerciseTile(tester, nom)` fait pareil sans toucher (utile pour un `expect`). Réorganiser : `dragUp(tester, nom)`.
- Pièges : un geste de balayage doit partir hors d'un champ texte ; attendre une écriture Drift avec `get()` plutôt que `watch().first` dans du code appelé depuis l'UI ; `pump()` après `enterText` avant un geste qui dépend de l'écran redessiné.

## Installation sur le téléphone (Redmi Note 13 Pro, Android 16, débogage **Wi-Fi**)

L'app publiée (`com.maxime.balt`) vient du Play Store, signée par Google : une version compilée ici ne peut pas la remplacer. Les versions debug ont donc leur propre identifiant `com.maxime.balt.debug` (« Balt debug », installée à côté, données séparées). Ne jamais désinstaller la version Play Store (données réelles de l'utilisateur). `adb` : `$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe` (pas dans le PATH).

1. Compiler l'APK (commande ci-dessus).
2. Si `adb devices` ne montre pas le téléphone : `adb mdns services` → `adb connect <ip:port>` (port variable). S'il ne s'annonce pas, demander à l'utilisateur de réactiver « Débogage sans fil ». L'adresse courante est gardée dans `$env:TEMP\appmuscu\device.txt`.
3. `adb push <apk> /data/local/tmp/app-debug.apk` (depuis **PowerShell** : Git Bash déforme les chemins `/data/...`). Pour extraire `ip:port`, utiliser `[regex]::Match($line, '\S+$')` plutôt que `-split '\s+'` : combiné à `rm`, l'outil de sécurité le bloque.
4. `adb shell pm install -r /data/local/tmp/app-debug.apk` **sans attendre de « go »** (demandé par l'utilisateur). La fenêtre Xiaomi « Installer » se refuse seule au bout d'environ 10 s : en cas d'échec, ne pas relancer en boucle, prévenir l'utilisateur et réessayer quand il répond.
5. `adb shell am start -n com.maxime.balt.debug/com.maxime.balt.MainActivity`, puis `adb shell "rm -f /data/local/tmp/app-debug.apk"` et `logcat -c` pour pouvoir vérifier les erreurs après le test de l'utilisateur.

## Façon de travailler

Pour chaque jalon : écrire le code et les tests, vérifier (format, analyze, tests), compiler, copier l'APK, installer tout de suite, recueillir l'avis de l'utilisateur, ajuster, mettre à jour SPEC et ARCHITECTURE, puis **commit seulement quand l'utilisateur est d'accord** (messages en français, avec la ligne Co-Authored-By). Dépôt distant : `origin` (GitHub, **public**) ; pousser seulement quand l'utilisateur le demande.
