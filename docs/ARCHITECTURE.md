# AppMuscu — Architecture technique et plan de développement

> Statut : **brouillon à valider** · Dernière mise à jour : 2026-09-26
> Exigences référencées (EX-xx, WO-xx…) : voir [SPEC.md](SPEC.md)

---

## 1. Stack technique

| Besoin | Choix | Pourquoi |
|---|---|---|
| Framework | **Flutter** 3.47 (canal stable), Dart 3.13 | Choix du projet. Android uniquement pour l'instant ; la même base de code pourra viser iOS plus tard. |
| Composants UI | **material_ui** | Material Design, sorti du framework Flutter (depuis 3.44) pour devenir un paquet à part. go_router 18 l'utilise déjà. On importe `package:material_ui/material_ui.dart` et **jamais** `package:flutter/material.dart` : les deux définissent des types différents, et les mélanger casse le thème. Les traductions françaises (`GlobalMaterialLocalizations`) sont incluses. |
| État / injection | **Riverpod 3.4** (`flutter_riverpod`), **sans** générateur de code | Standard de fait, testable, s'accorde bien avec les flux réactifs de la base. Sans générateur, il y a moins de « magie » à comprendre. Changements de la v3 à connaître : `AsyncValue.valueOrNull` est supprimé (on utilise `.value`), `StateProvider` est rangé dans `legacy.dart` (on utilise un `Notifier`), et un provider en erreur est relancé automatiquement. |
| Base locale | **Drift** 2.35 (SQLite) + `drift_flutter` | Données relationnelles (séance → exercices → séries), requêtes typées, flux réactifs (`watch`), migrations versionnées. SQLite simplifie la future sync. SQLite lui-même est fourni par `sqlite3` 3.x, téléchargé automatiquement à la compilation (*build hooks*) pour Android et pour les tests sur PC. L'ancien paquet `sqlite3_flutter_libs` est abandonné. |
| Navigation | **go_router** | Package officiel. Tous les écrans sont déclarés à un seul endroit, avec une adresse. `StatefulShellRoute` donne à chaque onglet sa propre pile d'écrans. Ouvrir la séance depuis la notification se fait par une simple adresse. Et c'est prêt pour les redirections de connexion en v2. |
| Notifications | `flutter_local_notifications` + `timezone` | Notification programmée à la fin du repos (RT-05). |
| Vibration | `HapticFeedback` (SDK Flutter), `vibration` si besoin de motifs | RT-05 |
| Identifiants | `uuid` | IDs générés sur l'appareil, compatibles avec une sync (NF-07). |
| Temps | `clock` | Horloge injectable pour tester chronomètre et minuteur. |
| Écran allumé | `wakelock_plus` | ST-04 (Could) |
| Carte des muscles | `path_parsing` | Lit les tracés SVG (`d="M…"`) de la silhouette (SA-04) pour les transformer en `Path` Flutter. |
| Qualité | `flutter_lints`, `flutter_test` | NF-09 |

`build_runner` (génération de code) ne sert qu'à Drift. Chaque dépendance est ajoutée au jalon qui en a besoin, pas avant.

## 2. Architecture de l'application

Organisation **par fonctionnalité** (feature-first), avec 3 couches dans chaque fonctionnalité :

```
presentation  →  domain  ←  data
(widgets,        (modèles,    (tables Drift,
 contrôleurs      règles       DAO,
 Riverpod)        métier)      repositories)
```

```
lib/
├── main.dart
├── app/                    # app.dart (MaterialApp), theme.dart, router.dart (go_router), home_shell.dart (onglets)
├── core/
│   ├── database/           # tables.dart, app_database.dart (+ .g.dart généré), seed/built_in_exercises.dart
│   ├── utils/              # formatage poids/durée, normalisation texte
│   └── widgets/            # composants réutilisables (ex. EmptyState)
└── features/
    ├── exercises/          # bibliothèque (EX)
    │   ├── data/  domain/  presentation/
    ├── workout/            # séance en cours + résumé (WO)
    ├── rest_timer/         # minuteur + notifications (RT)
    ├── templates/          # modèles (TP)
    └── settings/           # réglages (ST)
test/                       # même arborescence que lib/ (+ helpers/ : base de test en mémoire ; drift/ : tests de migration)
drift_schemas/              # structures successives de la base (générées, à committer)
build.yaml                  # configuration de Drift (make-migrations)
```

**Règles d'architecture**

1. L'UI n'accède jamais directement à Drift : elle passe par des *repositories* fournis par Riverpod.
2. Les règles métier (volume, numérotation, Précédent, placeholders, temps de repos effectif, nettoyage de fin de séance, calculs du minuteur) sont des **fonctions Dart pures** dans `domain/`, testables sans Flutter.
3. **La base est la source de vérité.** L'UI observe des flux (`watch`). Une modification est écrite en base, puis l'écran se met à jour tout seul. C'est ce qui garantit WO-21 et NF-02.

### Navigation (go_router)

Toutes les routes sont déclarées dans `lib/app/router.dart`. Le routeur est fourni par `routerProvider` (Riverpod) : il est créé une seule fois par app, et à neuf pour chaque test.

| Route | Écran | Affichage |
|---|---|---|
| `/seance` | Onglet Séance : démarrer, liste des modèles | Onglet 1 |
| `/seance/modeles/nouveau` | Créer un modèle | Onglet 1 |
| `/seance/modeles/:id` | Modifier un modèle | Onglet 1 |
| `…/ajouter`, `…/exercice/:exerciseId` et `…/nouvel-exercice` sous chacune des deux routes précédentes | Sélecteur d'exercices, fiche en lecture seule et création d'exercice, pour l'éditeur de modèle | Onglet 1 |
| `/exercices` | Onglet Exercices : bibliothèque | Onglet 2 |
| `/exercices/nouveau` | Créer un exercice | Onglet 2 |
| `/exercices/:id` | Fiche exercice : onglets À propos / Historique / Statistiques (EX-07, EX-12 à EX-15) | Onglet 2 |
| `/exercices/:id/modifier` | Modifier un exercice perso | Onglet 2 |
| `/exercices/:id/variante` | Nouvelle variante de cet exercice (D71, D77), préremplie avec sa définition ; renvoie l'id créé, la fiche s'y place | Onglet 2 |
| `/stats` | Onglet Stats : Séances / Muscles / Corps / Activité (SA-01, D37) | Onglet 3 |
| `/stats/seance/:workoutId` | Résumé d'une séance passée, en lecture seule (SA-03) | Onglet 3 |
| `/stats/mesure/nouvelle` | Nouvelle mesure (SA-06) | Onglet 3 |
| `/seance-en-cours` | Séance en cours | Plein écran, par-dessus les onglets |
| `/seance-en-cours/ajouter` | Sélecteur d'exercices : l'onglet Exercices en mode sélection (`ExercisesScreen.picker`) | Plein écran, renvoie la sélection |
| `/seance-en-cours/nouvel-exercice` | Créer un exercice depuis le sélecteur | Plein écran, renvoie l'identifiant créé |
| `/seance-en-cours/exercice/:exerciseId` | Fiche d'un exercice ouverte pendant la séance (WO-22), sans menu Modifier / Supprimer | Plein écran |
| `/resume/:workoutId` | Résumé de fin de séance | Plein écran |
| `/reglages` | Réglages | Plein écran, par-dessus les onglets (D32) |

- Les 3 onglets sont les branches d'un `StatefulShellRoute` : chaque onglet garde ses écrans ouverts quand on passe à un autre et qu'on revient.
- **Réglages (D32)** n'est pas une branche du `StatefulShellRoute` (il l'était jusqu'à D32) : une icône (`SettingsButton`, sans texte) dans l'`AppBar` de chacun des 3 onglets y pousse (`context.push`), comme la séance en cours ou le résumé de fin de séance ci-dessus. En faire une branche aurait ajouté un élément de plus (index 3) à la `NavigationBar`, qui n'en affiche que 3 : `NavigationBar.selectedIndex` doit rester dans `[0, destinations.length - 1]`.
- **Activité (D36, D37)** n'est pas non plus une branche à part : un 4ᵉ sous-onglet de `StatsScreen` (`TabBarView`), à côté de Séances/Muscles/Corps, plutôt qu'un onglet de plus dans la `NavigationBar` — essayé d'abord en 4ᵉ onglet du bas, changé sur demande après le premier essai.
- La séance en cours et le résumé sont déclarés **hors** des onglets, sur le navigateur racine. Ils s'affichent donc en plein écran.
- Le sélecteur d'exercices, la fiche en lecture seule et la création d'exercice sont déclarés une seule fois (`_exerciseRoutes` dans `router.dart`) et rattachés sous la séance en cours comme sous l'éditeur de modèle. Le sélecteur est **le même écran que l'onglet Exercices** (`ExercisesScreen.picker(ownerPath:)`) : il reçoit le chemin de l'écran qui l'ouvre, pour y rattacher fiches et création. Chaque usage a ses propres critères de recherche (`exerciseFilterProvider(ExerciseListMode.library / picker)`, `.family` + `.autoDispose`).
- L'aperçu d'un modèle (feuille du bas) s'ouvre sur le navigateur racine (`useRootNavigator: true`), pour passer par-dessus la barre des onglets.
- La barre de séance réduite (WO-20) fait partie de l'écran qui contient les onglets : elle reste visible dans les 3 onglets.
- Toucher la notification de fin de repos ouvre l'adresse `/seance-en-cours` (lien profond).
- **Nutrition (D62)** : retirée pour le moment — son onglet (`StatefulShellBranch`), ses routes (`/nutrition/…`) et `/scanner-code-barre` ne sont plus déclarés dans `router.dart`, et son `NavigationDestination` plus dans `home_shell.dart`. Le code (`lib/features/nutrition/`), les tables (`foods`, `food_entries`) et les migrations restent inchangés ; les remettre dans `router.dart`/`home_shell.dart` suffit à la faire réapparaître.

## 3. Modèle de données

```mermaid
erDiagram
    EXERCISES ||--o{ TEMPLATE_EXERCISES : "utilisé dans"
    EXERCISES ||--o{ WORKOUT_EXERCISES : "réalisé dans"
    TEMPLATES ||--o{ TEMPLATE_EXERCISES : contient
    TEMPLATE_EXERCISES ||--o{ TEMPLATE_SETS : contient
    TEMPLATES |o--o{ WORKOUTS : "a servi à démarrer"
    WORKOUTS ||--o{ WORKOUT_EXERCISES : contient
    WORKOUT_EXERCISES ||--o{ WORKOUT_SETS : contient
```

**Conventions**

- `id` : UUID v4 en `TEXT`, clé primaire.
- Horodatages en `INTEGER` (secondes Unix, format par défaut de Drift pour les `DateTime`) : `created_at` et `updated_at` sur toutes les tables racines.
- **Agrégats** : `exercises`, `templates` et `workouts` sont des racines. Elles portent `deleted_at` (suppression douce, RG-10). Leurs enfants (exercices et séries d'un modèle ou d'une séance) sont supprimés physiquement lors d'une édition. **Toute modification d'un enfant met à jour `updated_at` de la racine** : la sync v2 se fera agrégat par agrégat.
- Les énumérations sont des `enum` Dart stockées en `TEXT` sous leur nom Dart (`textEnum`, par exemple `'barbell'`, `'fullBody'`, `'weightReps'`). C'est lisible et ça ne casse pas si on réordonne les valeurs, mais il ne faut **jamais renommer** une valeur existante.

### Tables

**exercises**

| Colonne | Type | Notes |
|---|---|---|
| id | TEXT PK | UUID **fixe** pour les exercices intégrés (pour pouvoir les mettre à jour sans doublon) |
| name | TEXT | |
| name_normalized | TEXT | minuscules, sans accents, pour la recherche (EX-02) et l'unicité (EX-06) |
| equipment | TEXT | `barbell`, `dumbbell`, `machine`, `cable`, `kettlebell`, `bodyweight`, `band`, `other` |
| body_part | TEXT | `chest`, `back`, `shoulders`, `biceps`, `triceps`, `forearms`, `abs`, `quads`, `hamstrings`, `glutes`, `calves`, `fullBody`, `cardio`, `other` |
| tracking_type | TEXT | `weightReps`, `reps`, `duration` |
| default_rest_seconds | INTEGER NULL | préférence : NULL → réglage global, 0 → désactivé (EX-08) |
| weight_unit | TEXT | préférence : `kg` (défaut) ou `lb` (EX-08, RG-14). *Ajoutée en v2* |
| instructions | TEXT NULL | consignes affichées dans la fiche (EX-09). *Colonne `notes` renommée en v2* |
| note | TEXT NULL | note personnelle (EX-11), modifiable depuis la fiche, la séance et l'éditeur de modèle. *Ajoutée en v4* |
| secondary_muscles | TEXT | **plus utilisée depuis la v20** (remplacée par `muscle_weights`, où la migration l'a convertie). Liste de `BodyPart` séparés par des virgules, via `BodyPartListConverter`. *Ajoutée en v5* |
| muscle_weights | TEXT | muscles pondérés (D76, RG-17, SA-04) : implication de chaque muscle en % (25, 50, 75, 100 ; absent = 0), `'chest:100,triceps:50'` du plus au moins sollicité, via `MuscleWeightsConverter` (`TypeConverter<Map<BodyPart, int>, String>`, tables.dart). `body_part` y figure à 100 %. *Ajoutée en v20* |
| family_id | TEXT NULL → exercise_families | famille de l'exercice (D69, règle D74), NULL si aucune. *Ajoutée en v20* |
| variant_label | TEXT NULL | libellé court de la variante dans sa famille (D77), ex. `Haltères` ; affiché « Famille · Libellé » (`exerciseTitle`, features/exercises/domain/exercise_families.dart). Intégrés : générés par `tools/families/labels.py`. *Ajoutée en v21* |
| is_unilateral | BOOLEAN | un côté à la fois (D73) : séries saisies « poids \| G \| D ». Intégrés : `builtInUnilateral` (un bras / une jambe, fentes sur place, pistol…). *Ajoutée en v22* |
| is_custom | BOOLEAN | intégré ou créé par l'utilisateur |
| created_at, updated_at, deleted_at | INTEGER | `deleted_at` = archivé (EX-05) |

**exercise_families** (D69, *v20*) : `id` (UUID fixe pour les familles intégrées, dérivé du nom), `name`, `name_normalized`, `is_custom`, `created_at`, `updated_at`, `deleted_at`. Les familles intégrées et le rattachement des exercices viennent de `tools/families/families.py` (`python tools/families/export_dart.py` génère `core/database/seed/exercise_families.dart`). Liste à valider : `docs/FAMILLES.md`.

**templates** : `id`, `name`, `notes`, `position` (ordre d'affichage), `created_at`, `updated_at`, `deleted_at`.
*La date de dernière utilisation (TP-02) se calcule : `MAX(workouts.started_at) WHERE template_id = …`.*

**template_exercises** : `id`, `template_id` → templates, `exercise_id` → exercises, `position`, `notes`.

**template_sets** : `id`, `template_exercise_id` → template_exercises, `position`, `set_type`, `weight_kg` REAL NULL, `reps` INTEGER NULL (côté gauche si un côté à la fois), `reps_right` INTEGER NULL (côté droit, D73, *v23*), `duration_seconds` INTEGER NULL, `rest_seconds` INTEGER NULL.

**workouts**

| Colonne | Type | Notes |
|---|---|---|
| id | TEXT PK | |
| name | TEXT | |
| template_id | TEXT NULL → templates | modèle d'origine (TP-05, TP-07) |
| started_at | INTEGER | |
| ended_at | INTEGER NULL | **NULL = séance en cours** |
| notes | TEXT NULL | |
| created_at, updated_at, deleted_at | INTEGER | |

**workout_exercises** : `id`, `workout_id` → workouts, `exercise_id` → exercises, `position`, `notes` (plus utilisée depuis la v4 : la note est celle de l'exercice).

**workout_sets**

| Colonne | Type | Notes |
|---|---|---|
| id | TEXT PK | |
| workout_exercise_id | TEXT → workout_exercises | |
| position | INTEGER | ordre dans l'exercice |
| set_type | TEXT | toujours `normal` depuis le retrait des types de série (SPEC D12). Les valeurs `warmup`, `dropset` et `failure` restent prévues dans l'enum |
| weight_kg | REAL NULL | |
| reps | INTEGER NULL | côté gauche pour un exercice fait un côté à la fois (D73) |
| reps_right | INTEGER NULL | côté droit pour un exercice fait un côté à la fois (D73), NULL sinon ; volume et total de reps additionnent les deux côtés, records et 1RM prennent le meilleur (`workout/domain/set_reps.dart`). *Ajoutée en v22* |
| duration_seconds | INTEGER NULL | |
| rest_seconds | INTEGER NULL | temps de repos propre à la série. NULL → défaut de l'exercice → réglage global (RG-09) |
| completed_at | INTEGER NULL | **NULL = non validée** |
| planned_weight_kg, planned_reps, planned_duration_seconds | REAL / INTEGER NULL | valeurs prévues par le modèle, copiées au démarrage (TP-05) : placeholders (RG-11). *Ajoutées en v3* |
| planned_reps_right | INTEGER NULL | reps prévues du côté droit (D73), copiées de `template_sets.reps_right`. *Ajoutée en v23* |

**settings** (clé/valeur) : réglages (`default_rest_seconds`, `rest_sound`, `rest_vibration`, `keep_screen_on`, `theme` ; clé absente = valeur par défaut) **et** état du minuteur (`rest_set_id`, `rest_ends_at`, `rest_total_seconds`) pour qu'il survive à l'arrêt de l'app et se réaffiche sous la bonne série (RT-03, RT-06).

### Index et contraintes

- Index sur `workout_exercises(exercise_id)`, `workout_exercises(workout_id)`, `workout_sets(workout_exercise_id)`, `workouts(started_at)`.
- **Index unique partiel** sur `exercises(name_normalized) WHERE deleted_at IS NULL` : deux exercices actifs ne peuvent pas porter le même nom (EX-06), même si le code applicatif oubliait de le vérifier.
- **Index unique partiel** garantissant une seule séance en cours (WO-02). Il a été testé avec SQLite 3.45 : une 2e séance en cours est bien refusée.
  `CREATE UNIQUE INDEX one_active_workout ON workouts((1)) WHERE ended_at IS NULL AND deleted_at IS NULL;`
- Clés étrangères `ON DELETE CASCADE` des enfants vers leurs parents.

### Requête « Précédent » (RG-03, RG-04)

```sql
-- 1. Occurrence de l'exercice dans la séance de référence
SELECT we.id
FROM workout_exercises we
JOIN workouts w ON w.id = we.workout_id
WHERE we.exercise_id = :exerciseId
  AND w.ended_at IS NOT NULL
  AND w.deleted_at IS NULL
  AND EXISTS (SELECT 1 FROM workout_sets s
              WHERE s.workout_exercise_id = we.id AND s.completed_at IS NOT NULL)
ORDER BY w.started_at DESC, we.position ASC
LIMIT 1;

-- 2. Ses séries validées, dans l'ordre → la k-ième alimente la ligne k
SELECT * FROM workout_sets
WHERE workout_exercise_id = :id AND completed_at IS NOT NULL
ORDER BY position;
```

## 4. Points techniques clés

### Séance en cours (WO)
- Au démarrage, la séance est créée en base avec `ended_at = NULL`. Chaque action (ajout de série, saisie, validation) est écrite immédiatement.
- L'écran observe **un seul flux** avec l'arbre complet : séance → exercices (+ infos bibliothèque + Précédent) → séries.
- ⚠️ **Piège classique :** si le flux reconstruit un champ texte pendant la frappe, le curseur saute. Chaque champ a donc son propre `TextEditingController`, jamais écrasé par le flux tant qu'il a le focus. L'écriture en base se fait avec un court délai (~300 ms) et à la perte du focus.
- **Remplacer un exercice (WO-21, D57)** : « Remplacer l'exercice », dans le menu de l'exercice (`active_workout_screen.dart`), rouvre le même sélecteur que « Ajouter des exercices » (`context.push<List<String>>('/seance-en-cours/ajouter')`). Choisir plusieurs exercices les met tous à la place de l'ancien, dans l'ordre choisi (pas ajoutés à la fin) : `WorkoutRepository.replaceExercise` change `workout_exercises.exercise_id` de la ligne pour le premier (ses séries, poids et reps déjà saisis, restent attachées telles quelles), insère les suivants juste après avec une série vide chacun (comme `addExercises`), puis réécrit la position de toute la séance (même technique que `reorderExercises`). Même fonctionnement dans l'éditeur de modèle (`template_editor_screen.dart`), tout en mémoire sur le brouillon (pas de séance démarrée) : `DraftExercise.exercise` est mutable (seul champ non `final` du brouillon), les exercices en plus s'insèrent dans `TemplateDraft.exercises` juste après celui remplacé (`List.insertAll`), pas à la fin.

### Minuteur de repos (RT)
Code : `lib/features/rest_timer/` (domain : `RestTimer`, `effectiveRestSeconds` ; data : `RestTimerRepository`, `RestNotifications` ; presentation : `RestTimerController`, `RestLine`).

- L'état tient en trois valeurs : `setId` (la série validée, sous laquelle s'affiche le décompte), `endsAt` (heure de fin absolue) et `totalSeconds`. Elles sont enregistrées dans la table `settings` (clés `rest_*`), si bien que le minuteur survit à l'arrêt de l'app (RT-06). Le temps restant = `endsAt − maintenant`, recalculé chaque seconde par `clockTickProvider`, qui ne sert qu'à l'affichage.
- **Durée** : au moment de la validation, on calcule le temps de repos effectif de la série (RG-09 : série → exercice → réglage global de 2:00) et on le fige dans `totalSeconds`.
- **Affichage (RT-03)** : chaque série est suivie d'un widget `RestLine`. Son état se déduit sans rien stocker de plus : minuteur sur cette série et pas encore écoulé → **en cours** ; série validée → **terminé** ; sinon → **prévu**.
- **Démarrer** (validation d'une série) : on enregistre l'état, puis on programme une notification locale à `endsAt`, exprimée en UTC, ce qui évite de dépendre du fuseau du téléphone. L'identifiant est fixe, donc un nouveau repos remplace la notification précédente. **Arrêter** (dévalidation, suppression de la série, retrait de l'exercice, fin ou abandon de la séance) : on efface l'état et on annule la notification.
- **Fin du repos** : c'est toujours la notification qui prévient, que l'app soit ouverte ou non, avec l'importance maximale (son et vibration, affichage en haut de l'écran). Il n'y a donc ni double alerte ni code de vibration à part.
- **Android** : `POST_NOTIFICATIONS` est demandée au lancement de l'app (après le premier écran, dans `AppMuscu.initState`). Les **alarmes exactes** passent par `USE_EXACT_ALARM`, accordée d'office à partir d'Android 13 et adaptée à une app de minuteur publiée hors Play Store. `SCHEDULE_EXACT_ALARM` sert pour Android ≤ 12L. Si les alarmes exactes sont refusées, la notification est programmée en mode inexact, donc peut-être en retard. Le manifeste déclare le `ScheduledNotificationReceiver` du plugin. Gradle active le *core library desugaring*, requis par le plugin.
- ⚠️ **Xiaomi / HyperOS gèle l'app en arrière-plan** (constaté le 2026-09-26 sur le Redmi Note 13 Pro). Une dizaine de secondes après le passage en arrière-plan, `GreezeManager` gèle l'app (`FZ uid=… reason=tobg`). L'alarme de fin de repos est alors **mise de côté** (`cached alarm!`) et n'est livrée qu'à la réouverture de l'app. La notification n'arrive donc que si l'app est au premier plan. Pistes, de la plus simple à la plus solide : réglage « Économiseur de batterie → Aucune restriction » (docs/INSTALLATION.md, Dépannage) ; programmer la fin du repos comme un réveil (`AndroidScheduleMode.alarmClock`) ; une notification permanente pendant le repos (*foreground service*), que HyperOS ne gèle pas. Voir https://dontkillmyapp.com.
- **Toucher la notification (RT-10)** : `RestNotifications.listenToTaps(onTap)`, appelé par `AppMuscu` au premier affichage. Le plugin prévient quand on touche la notification app ouverte ou en arrière-plan (`onDidReceiveNotificationResponse`) ; au lancement, `getNotificationAppLaunchDetails()` dit si c'est ce geste qui a démarré l'app. `AppMuscu` pousse alors `/seance-en-cours`, sauf s'il n'y a pas de séance en cours ou si elle est déjà affichée (`router.state.matchedLocation` : l'écran en haut de la pile, y compris ceux ouverts par `push`, contrairement à `currentConfiguration.uri`).
- **Son et vibration (ST-02)** : Android fige le son et la vibration d'un canal de notifications à sa création. Il y a donc un canal par combinaison (`rest_timer`, `rest_timer_sound`, `rest_timer_vibration`, `rest_timer_silent`), choisi au moment de programmer la notification d'après les réglages.
- Tests : `testApp()` remplace les notifications par `FakeRestNotifications` (test/helpers), qui note les appels (avec son et vibration) ; `notificationsOf(tester)` la récupère, et `tap()` simule un toucher.

### Séance réduite et compteur compact (WO-20, RT-08)
- `ActiveWorkoutBar` est placée dans `HomeShell`, au-dessus de la `NavigationBar` : elle suit donc les trois onglets. Elle n'affiche rien sans séance en cours. `RestCountdown` (« ⏱ 1:12 ») et `RestProgressLine` (rest_timer/presentation) se masquent d'eux-mêmes quand aucun repos ne tourne.
- L'écran de séance est un `SingleChildScrollView` construit en entier (quelques dizaines de séries au plus), plutôt qu'une liste paresseuse : la ligne du repos en cours existe même hors de l'écran. Elle reçoit une `GlobalKey`. Après chaque image et à chaque défilement, on compare sa position à la zone visible : hors de l'écran → compteur dans l'en-tête. Le toucher, ou rouvrir la séance pendant un repos, appelle `Scrollable.ensureVisible` sur cette clé.

### Réglages (ST)
- `SettingsRepository` : une clé par réglage dans la table `settings`, un `StreamProvider` par réglage. Pour la notification, `readRestAlert()` fait une simple lecture (`get`).
- **Nutrition (D62)** : ses réglages (objectifs caloriques/macros, clé API Gemini, crédit Ciqual) n'apparaissent plus dans `SettingsScreen` tant que l'onglet est retiré — les providers (`dailyCalorieGoalProvider`, `geminiApiKeyProvider`…) et `SettingsRepository` restent inchangés, seule l'UI de cet écran a été retirée.
- **Version Pro retirée (D65)** : tout est gratuit, sans aucune limite — modèles perso illimités, historique complet, onglet Muscles et photo perso d'exercice accessibles à tous. Le code du verrouillage (D63) a été entièrement supprimé plutôt que désactivé par un réglage (contrairement à Nutrition, D62) : `lib/core/widgets/pro_lock.dart` supprimé, `SettingsRepository.watchIsPro()`/`isProProvider`/`unlockPro()`/`readIsPro()`/`setIsPro()` retirés, la section « Version Pro » de `SettingsScreen` retirée, et les limites retirées de `TemplateList._createTemplate` (3 modèles), `SessionsTab` (8 semaines) et `ExerciseFormScreen._takePhoto`.
- **Thème (ST-03)** : `AppMuscu.build()` lit le thème (`ref.watch(appThemeProvider).value ?? AppTheme.system`) — système en attendant, puis bascule sur le vrai thème dès qu'il arrive. `main()` ne l'attend plus avant `runApp` (D39, essayé puis abandonné) : l'idée était d'éviter un flash clair → sombre au démarrage, avec une seconde d'attente maximum sinon ; mesuré sur le téléphone de test (signalé lent par l'utilisateur), cette lecture ne se termine **jamais** à temps — même en portant l'attente à 10 s, elle ne débloque qu'une fois le délai écoulé, comme si l'attente elle-même retenait la réponse. Un coût garanti (jusqu'à 1 s à chaque lancement) pour un bénéfice qui n'arrivait jamais : supprimé plutôt qu'ajusté. Démarrage mesuré (`adb shell am start -W`) : ~2,3-2,6 s → ~1,4 s en version « profile » (proche de l'app publiée ; une version debug reste nettement plus lente qu'une version publiée, pour des raisons sans rapport avec ce correctif — compilation à la volée par la VM Dart, indépendante du thème).
- **Écran allumé (ST-04)** : par un **canal de plateforme** (`MethodChannel('appmuscu/screen')`, lib/core/platform/screen_awake.dart). Dart envoie `keepOn(true/false)`, et `MainActivity.kt` pose ou retire `FLAG_KEEP_SCREEN_ON` sur la fenêtre. Pas de dépendance à ajouter. `AppMuscu` écoute (`ref.listenManual`) « réglage activé ET séance en cours ». Les tests utilisent `FakeScreenAwake` (`screenAwakeOf(tester)`).
- **Note d'exercice (EX-11)** : `editExerciseNote` et `ExerciseNoteText` (exercises/presentation/exercise_note.dart), partagés par la séance, l'éditeur de modèle et la fiche. Dans l'éditeur, la note est écrite tout de suite (elle n'appartient pas au brouillon du modèle) et relue par `exerciseProvider`.
- **Langue (D64)** : `AppLanguage` (domain/app_language.dart, `fr`/`en`/`es`) ; `SettingsRepository.watchLanguage()`/`appLanguageProvider`, réglée par un `SegmentedButton` comme le thème (chaque langue affiche son propre nom, « English » pas « Anglais », convention habituelle d'un sélecteur de langue). `AppMuscu.build()` pose `locale: Locale(language.code)`.
  - **Infrastructure** : `flutter gen-l10n` (config `l10n.yaml`, racine du projet) lit `lib/l10n/*.arb` (un par langue, `app_fr.arb` comme gabarit qui fixe les clés) et génère `lib/l10n/generated/app_localizations.dart` (`flutter pub get` le refait si besoin ; `flutter gen-l10n` pour forcer sans tout retélécharger). Chaque texte converti utilise `AppLocalizations.of(context)!.maClé` (ou `.maClé(argument)` pour une clé avec un paramètre ICU, ex. `deleteTemplateTitle(name)`).
  - ⚠️ **Piège** : le fichier généré importe `package:flutter_localizations/flutter_localizations.dart` (donc cette dépendance doit être déclarée dans `pubspec.yaml`, sinon ça ne compile pas), et `AppLocalizations.localizationsDelegates` embarque ses délégués Material/Cupertino/Widgets — or ce sont des **copies incompatibles** de ceux de `material_ui` (même piège que `flutter/material.dart`, voir CLAUDE.md). `app.dart` n'utilise donc que `AppLocalizations.delegate` (seul, nos propres textes) combiné aux délégués de **material_ui** (`GlobalMaterialLocalizations.delegates`), jamais `AppLocalizations.localizationsDelegates` en entier.
  - **Conversion complète (D64)** : commencée par étapes (l'onglet Séance en premier), puis terminée d'un coup (« fait tout ») sur le reste de l'app : Exercices, Stats (Muscles, Séances, Corps, Activité), Réglages, éditeur de modèle, séance en cours et son résumé, widgets partagés (`core/widgets/confirm_dialog.dart`, `text_input_dialog.dart`, `undo_snack_bar.dart`, `reorder_list.dart`, `settings_button.dart`). Deux exclusions volontaires : les noms et instructions des 528 exercices intégrés (contenu, pas du code, D22) et l'onglet Nutrition (retiré de l'app, D62, donc inaccessible).
  - **Enums à libellé affiché** : un enum de `domain/` (`Equipment`, `BodyPart`, `TrackingType`, `AppTheme`, `ActivityMetric`, `BodyMeasurementField`, `StatsPeriod`, `ExerciseMetric`, `RecordKind`…) ne garde plus de champ `label` français en dur (`domain/` doit rester pur, sans Flutter) : le libellé traduit vient d'une **extension** `.label(BuildContext)` posée dans `presentation/` (ex. `exercises/presentation/exercise_enum_labels.dart`, `stats/presentation/exercise_stats_labels.dart`), qui fait `switch (this) { Valeur => l10n.maCle, ... }`. ⚠️ Piège : si le champ `label` existe encore sur l'enum en même temps que l'extension du même nom, Dart résout le champ (pas l'extension) à chaque appel `.label(context)` — « doesn't evaluate to a function » à la compilation. Il faut donc retirer le champ avant d'ajouter l'extension, pas le garder « au cas où ».
  - **Dates traduites sans `BuildContext`** (`core/utils/date_format.dart`, `relative_date_format.dart`) : ces fonctions sont pures, appelées parfois loin d'un widget (ex. notification de fin de repos, `rest_timer/data/rest_notifications.dart`, qui tourne hors de l'arbre Flutter). `date_format.dart` expose `currentLanguageCode` (variable globale, `'fr'` par défaut), tenue à jour par `AppMuscu.build()` à chaque lecture de `appLanguageProvider` ; les tableaux de mois/jours et les textes (« Semaine du… », « Il y a 3 jours ») choisissent leur langue dessus plutôt que de rester figés en français.
  - Tests : la locale par défaut des tests reste le français (comportement de `AppLanguage.fr`, inchangé), donc aucun test existant n'a besoin de connaître cette fonctionnalité ; un test dédié (`settings_screen_test.dart`) bascule la langue et vérifie les textes déjà traduits.

### Modèles (TP)
Code : `lib/features/templates/` (domain : `TemplateDetails`, `TemplateDraft`, `workoutDiffersFromTemplate`, `templatePreview` ; data : `TemplateRepository` ; presentation : `TemplateSection`, `TemplateEditorScreen`).

- **Éditeur = brouillon en mémoire.** Contrairement à la séance, écrite à chaque saisie, un modèle est modifié dans un `TemplateDraft` (objets Dart modifiables) et enregistré d'un bloc par « Enregistrer ». `saveTemplate` travaille dans une **transaction** : il remplace le nom, supprime les exercices du modèle (leurs séries partent avec, clé étrangère `ON DELETE CASCADE`) et réinsère tout le contenu. Un `PopScope` bloque le retour tant qu'il reste des modifications et demande confirmation.
- **Widgets partagés avec la séance** : `SetColumns` (colonnes « Précédent » et ✓ facultatives), `SetInputField` et `setFieldsOf` (champs selon le type de suivi), `PlainRestLine` et `showRestPicker` (ligne et choix du repos), `SwipeDeleteBackground`, `showConfirmDialog`.
- **`SetInputField` sélectionne tout au toucher (D34)** : `onTap` pose `controller.selection` sur tout le texte, dans les deux écrans qui le partagent (séance et éditeur de modèle). Sans ça, le texte étant centré (`textAlign: TextAlign.center`), un appui pas tout à fait au bord plaçait le curseur au milieu du nombre : la saisie suivante s'y insérait plutôt que de remplacer la valeur entière.
- **Faire disparaître le clavier (D34)** : deux façons, en plus du bouton du clavier lui-même. `AppMuscu.builder` (app.dart) enveloppe toute l'app dans un `GestureDetector(behavior: HitTestBehavior.translucent, onTap: unfocus)` — un tap n'importe où en dehors d'un champ referme le clavier, sans gêner les boutons (un `GestureDetector` de tap à la racine ne vole pas le geste à ses descendants, contrairement à un geste continu comme un drag). Sur la séance et l'éditeur de modèle, `keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag` (propriété native de `ListView`/`SingleChildScrollView`) referme le clavier dès qu'on commence à faire défiler — pas de `GestureDetector` de drag posé à la main, qui aurait sinon fait concurrence au défilement de chaque liste (un drag est une seule victoire dans l'arène de gestes, contrairement à un tap).
- **Démarrer (WO-01, TP-05)** : il n'y a plus de séance vide. `WorkoutRepository.startWorkout(templateId)` copie, dans une transaction, les exercices et les séries du modèle. Les kg/reps/durées prévus vont dans les colonnes `planned_*` de `workout_sets` : la séance ne dépend plus du modèle ensuite (modifié ou supprimé). `placeholdersOf` (domain) applique RG-11 champ par champ : prévu, sinon Précédent.
- **Liste (TP-02)** : une seule requête (modèles → exercices → séries) avec une **sous-requête corrélée** pour la dernière utilisation : `MAX(workouts.started_at)` des séances terminées du modèle. Drift surveille aussi les tables de la sous-requête : la carte se met à jour quand une séance se termine.
- **Fin de séance (TP-07)** : le résumé compare les séries validées au modèle (`workoutDiffersFromTemplate` : exercices et ordre, nombre de séries, valeurs du type de suivi, repos). « Mettre à jour le modèle » = `saveTemplate` avec `TemplateDraft.fromWorkout`.
- **Réorganiser (WO-15, TP-01, TP-08)** : `ReorderList` (core/widgets), partagé par la séance, l'éditeur et la liste des modèles (qui gère elle-même son défilement pour pouvoir laisser la place à la liste de réorganisation), remplace la liste tant que le mode est actif : une ligne par exercice dans un `ReorderableListView`, poignée ≡ (`ReorderableDragStartListener`, immédiat) ou appui long sur la ligne. Côté séance, l'ordre affiché est gardé en mémoire (`_order`) pendant que `reorderExercises` réécrit les positions : pas de saut en attendant la base.

### Statistiques (SA, EX-12 à EX-15, WO-23)
Code : `lib/features/stats/` (domain : `StatsPeriod`, `weekly_sessions.dart`, `muscle_load.dart`, `exercise_stats.dart` ; data : `StatsRepository` ; presentation : `StatsScreen`, `SessionsTab`, `MusclesTab`, `LineChart`, `WeeklyBarChart`, `BodySilhouette`, `ExerciseStatsTab`).

- **Séances par semaine (SA-02, SA-03)** : `groupByWeek` (domain) regroupe les séances terminées par lundi de semaine, sans trou (une semaine sans séance apparaît vide), sur au moins 12 semaines. Chaque bloc de `WeeklyBarChart` est un simple `Container` coloré (pas de dessin sur mesure) : plus facile à toucher qu'une forme peinte. Couleur d'une séance (RG-16) : `SessionColors`, une palette de 8 couleurs selon l'ordre des modèles (`paletteIndexes`, actifs puis supprimés), « Autres » en gris pour les séances sans modèle (d'avant D14). Touche une séance → résumé en lecture seule (`WorkoutSummaryScreen(readOnly: true)` : pas de bouton « OK » ni de mise à jour du modèle).
- **Supprimer une séance (WO-23)** : appui long sur une séance de la liste ouvre un `showMenu` sous le doigt ; pas de confirmation, `showUndoSnackBar` (core/widgets) propose « Annuler » et se referme tout seul après 3 s. `WorkoutRepository.deleteWorkout`/`restoreWorkout` posent/retirent juste `deleted_at` (suppression douce, RG-10, qui ne sert qu'à préparer une sync ; il n'y a pas d'autre moyen de récupérer la séance une fois le message disparu).
- **`showUndoSnackBar`** : le fond du message se remplit d'une teinte plus claire, de gauche à droite, pendant les 3 s (`AnimationController` géré à la main plutôt que `TweenAnimationBuilder`, qui ne rejoue pas son animation au premier affichage).
- **Courbe (EX-12, `LineChart`)** : dessinée à la main (`CustomPainter`), sans paquet de graphiques. `_Geometry` calcule une fois la position de chaque point et les graduations « rondes » (1, 2, 2,5 ou 5 × une puissance de 10), réutilisées pour peindre et pour retrouver le point touché (le plus proche horizontalement). `ExerciseMetric.of(TrackingType.weightReps)` propose aussi `maxReps`/`totalReps` (D35), déjà utilisés pour les exercices à reps seules : `_MetricFormat` (exercise_stats_tab.dart) sait déjà les formater (`switch` exhaustif par métrique), rien d'autre à changer pour les proposer aussi au poids + reps.
  - **Remplissage par repère (D61, RG-23)** : `LineChart.zones` (`ChartZones`, optionnel) découpe la surface sous la courbe en 3 bandes horizontales pleines (bas/optimal/élevé), plutôt qu'une teinte unie — un `Path` fermé (la courbe, puis la base du graphique) sert de `canvas.clipPath` pour peindre 3 rectangles pleine largeur, bornés par `ChartZones.low`/`high` convertis en position d'écran (`_Geometry.y`). Utilisé par le graphique « Fréquence » de l'onglet Muscles (`_weekSeriesChart`, muscles_tab.dart) seulement quand un muscle est mis en avant (`landmarkFor`, domain/muscle_load.dart, mêmes couleurs que la silhouette) : sans muscle précis, aucun repère commun n'existe pour le total de toutes les séries, `zones` reste `null` (pas de remplissage, comme avant D61). `EX-12` (courbe de poids/reps d'un exercice) ne passe jamais `zones` : ce repère n'a de sens que pour la charge musculaire.
- **Records (EX-13, EX-14)** : fonctions pures sur l'historique de l'exercice (EX-10, `ExerciseSession`) : `exerciseRecords` (1RM estimé, poids max, meilleure série, meilleur volume, ou l'équivalent reps/durée), `repRecords` (RG-18 : un poids par nombre de reps, seulement les vraies améliorations sur le nombre de reps).
- **Carte des muscles (SA-04, SA-05, RG-17)** : `muscleLoad` compte 1 par série validée pour le muscle principal de l'exercice et ½ par muscle secondaire (`Exercises.secondaryMuscles`, v5).
  - **Silhouette (D19, D20)** : plutôt que dessiner le corps à la main, `body_paths_data.dart` reprend les tracés SVG (`d="M…"`) d'un vrai dessin anatomique, adaptés du paquet open source [react-native-body-highlighter](https://github.com/HichamELBSI/react-native-body-highlighter) (licence MIT, copyright ELABBASSI Hicham 2022 — seules les données de tracé sont reprises, pas le code). Chaque tracé est converti en `Path` Flutter avec `path_parsing` (`writeSvgPathDataToPath`, qui ramène courbes et arcs à des lignes et des courbes cubiques) : `body_silhouette.dart` combine les tracés d'un même muscle en un seul `Path` (plusieurs morceaux : gauche/droite, segments d'abdos…), calculé une fois et gardé en mémoire. Repère commun aux deux vues, 724 × 1448 (`bodyWidth`/`bodyHeight`) ; la vue de dos, décalée de `bodyWidth` dans le SVG d'origine (un seul document pour les deux vues), est ramenée au même repère avec `Path.shift`.
  - Le muscle touché se retrouve avec une fonction **pure et testée séparément**, `bodyPartAt(view, point)` (`Path.contains`, même repère), appelée à la fois par le `GestureDetector` du widget et par les tests (pas de calcul de pixels à l'écran).
  - **Couleur par repère, pas relative (D22, RG-23)** : un premier essai colorait chaque muscle selon ses séries ÷ celles du muscle le plus travaillé de la période — une seule série pouvait donc s'afficher en rouge vif. `muscleVolumeLandmarks` (domain/muscle_load.dart) donne à chaque muscle un repère bas et haut (en séries par semaine, popularisés par le Dr Mike Israetel/RP à partir des méta-analyses de Schoenfeld, RG-23) ; `muscleZoneProgress(part, sets)` renvoie une position continue de 0 (jamais travaillé) à 3 (volume élevé, plafonné), et `muscleColor` (presentation) en tire l'une de 3 couleurs franches (pas de dégradé, essayé puis abandonné car moins lisible d'un coup d'œil) : gris (0), bleu `lowColor` (]0,1]), vert `optimalColor` (]1,2]), orange `highColor` (]2,3] — un rouge franc suggérait un problème, alors qu'un volume élevé n'en est pas forcément un). « Corps entier », « Cardio » et « Autre » n'ont pas de zone dédiée : ils comptent dans `muscleLoad` mais ne sont jamais dessinés. Les parties non suivies (tête, mains, pieds…) restent en gris neutre, jamais coloriées.
  - **Liste des muscles (SA-05)** : sous les silhouettes, chaque ligne (`_MuscleRow`, muscles_tab.dart) montre le nom et la valeur, puis une échelle à 3 tronçons égaux (`_ZoneBar`) alignée sur la même hauteur que le texte — un tronçon par tiers de `muscleZoneProgress` (donc toujours la même largeur par zone, quel que soit le repère du muscle), les 2 seuils chiffrés au-dessus des frontières, et un point plein à la position du muscle. Un `DecoratedBox`/`ColoredBox` sans enfant se réduit à hauteur 0 dans un `Row` sans `crossAxisAlignment: stretch` (`RenderProxyBox` sans enfant = `constraints.smallest`) : piège rencontré en construisant cette barre, d'où le `stretch` explicite sur le `Row` des 3 couleurs.
  - **Une semaine à la fois (D22)** : `MusclesTab` garde `_weekStart` (un lundi, `startOfWeek` de weekly_sessions.dart) plutôt qu'une des 5 périodes de l'exercice ou des séances. La silhouette suit le doigt dès le début du geste (`onHorizontalDragUpdate`/`onHorizontalDragEnd` sur un `Stack` de 3 semaines superposées, translatées avec `Transform.translate`) plutôt que des flèches ou une seule animation après relâchement ; un bouton « Revenir à cette semaine » apparaît quand on n'y est plus.
  - **Les 16 muscles toujours listés, même à 0 (D33)** : `muscleLoad` ne renvoie que les muscles avec au moins une série (voir plus haut) — `MusclesTab._content` complète ce résultat à `muscleMapBodyParts` entier avant `rankedMuscles` (`load[part] ?? 0.0`), pour qu'une semaine sans série, ou l'absence totale de séance, affiche quand même la silhouette (tout en gris) et les 16 lignes à 0, plutôt qu'un écran ou un message vide. La `TabBarView` des sous-onglets Stats désactive son propre balayage (`NeverScrollableScrollPhysics`) pour ne pas entrer en conflit avec celui de la silhouette.
  - **Deux vues, « Par muscle »/« Fréquence » (D58)** : sous la silhouette, un `SegmentedButton<int>` (deux `ButtonSegment`, comme le type de suivi du formulaire d'exercice) choisit la vue ; balayer horizontalement sur la vue elle-même fait pareil (`GestureDetector(onHorizontalDragEnd: ...)`, juste un seuil de vitesse — pas besoin de suivre le doigt comme la silhouette, deux vues seulement, synchronisé avec les boutons via le même état `_seriesView`). « Par muscle » reprend la liste des muscles de la semaine (`SectionTitle` renommé, le reste inchangé) ; « Fréquence » est un `LineChart` : un point par semaine (`weeklySetCounts`, domain/muscle_load.dart, au moins 12 semaines sans trou comme `groupByWeek`), la valeur du muscle mis en avant (`_highlighted`) cette semaine-là, ou le total de toutes les séries (sans pondération) si aucun. Le titre de cette vue (`SectionTitle`) évite le mot « Fréquence » seul : il collerait avec le bouton du même nom (deux `Text` identiques dans l'arbre), d'où « Fréquence des séries ».
  - **Couleur au repère corrigée (D59, RG-23)** : `muscleColor` comparait `t <= 1`/`t <= 2` (`t` = `muscleZoneProgress`), gardant la valeur exacte du repère bas ou haut dans la zone du dessous (8 séries de dorsaux, repère bas, restait bleu plutôt que vert) — alors que la documentation de `muscleZoneProgress` prévoyait déjà qu'atteindre un repère fait basculer dans la zone suivante. Comparaisons passées en `t < 1`/`t < 2`.
  - ⚠️ **Piège de test rencontré en l'ajoutant** : `swipeWeek` (muscles_tab_test.dart) vise la silhouette par sa position courante (`tester.fling` sur `tester.getRect`), après qu'un test précédent a fait défiler la liste pour voir un autre muscle. Tout contenu ajouté ailleurs dans le même `ListView` (même sans rapport, même invisible) peut décaler de quelques pixels l'endroit où `scrollUntilVisible` s'arrête, et donc la position visée par le geste suivant — jusqu'à rater complètement la silhouette (position hors écran). Fixé en remontant la liste tout en haut (position fixe, indépendante du contenu) juste avant de balayer, dans `swipeWeek` lui-même plutôt qu'à chaque appelant.
- **Groupes musculaires plus précis (D20)** : après un premier essai jugé trop grossier (« Dos » mélangeait trapèzes, dorsaux et lombaires), `BodyPart` distingue `trapezius`, `lats` (dorsaux) et `lowerBack` (lombaires), `abs` et `obliques`, `quads` et `adductors` — permis par les tracés déjà séparés dans la source. La migration v5 → v6 rebascule les exercices existants (voir plus bas) ; « Épaules » reste un seul groupe (front et rear delts).
- **Muscles secondaires (EX-04, EX-09)** : `muscleMapBodyParts` (exercise_enums.dart) liste les groupes qui ont une zone sur la silhouette (tous sauf `fullBody`, `cardio`, `other`) ; réutilisé par le formulaire d'exercice (choix en `FilterChip`, le groupe principal exclu et retiré automatiquement s'il redevient le principal) et par la carte des muscles.
- **Bibliothèque élargie et en anglais (D21, D22, D30)** : 528 exercices intégrés, avec les noms utilisés en salle (« Hip Thrust (Barbell) », pas une traduction) ; 445 d'entre eux viennent du jeu de données ouvert RepDB (D30). La liste d'exercices (bibliothèque et sélecteur, ExercisesScreen) est longue : un `Scrollbar(thumbVisibility: true)` autour du `ListView.builder` reste visible pour voir où on en est (D23). Les tests qui touchent un exercice par son nom (`tapExercise`/`checkExercise`/`findExerciseTile`, test/helpers/pump_app.dart) remontent d'abord la liste tout en haut avant de défiler vers le bas : sinon, chercher un nom plus tôt dans l'ordre alphabétique que le dernier trouvé ne le trouverait jamais (`scrollUntilVisible` ne défile que dans un sens) ; avec 528 exercices, `scrollUntilVisible` prend un grand pas (1000 px) et une limite d'essais relevée (100), sinon une recherche vers la fin de l'alphabet est très lente.
- **Illustrations d'exercice (D30)** : `lib/core/database/seed/exercise_media.dart` associe l'identifiant fixe d'un exercice intégré à une image dans `assets/exercises/images/` (WebP 512×512, style plat unique, même personnage, licence RepDB). `ExerciseMediaView` (features/exercises/presentation) l'affiche dans la bulle de la liste et dans l'onglet « À propos » (`BoxFit.cover`/`contain` selon le contexte), avec repli sur l'icône générique si l'exercice n'a pas d'image (exercices perso, ou les rares exercices intégrés sans équivalent RepDB). Licence : gratuite en usage commercial avec attribution, créditée une fois dans Réglages plutôt que sous chaque image. Remplace un essai précédent avec les photos de wger, abandonné : trop hétérogène (6 styles mélangés, cadrage 16:9 forcé qui coupait mal des images pourtant carrées).
- **Illustrations 3D (D66, en cours)** : `tools/illustrations/` (hors app, non embarqué). `model/` contient le pack 3D acheté (1,3 Go, **ignoré par git** : licence interdisant de redistribuer le modèle) ; `scripts/extract_masks.py` en tire un masque par groupe musculaire (`model/masks/<Groupe>.png`, partie rouge des textures de surbrillance du pack) ; `scripts/render_pack.py` (lancé par `blender -b model/Anatomy_Skeletal_Exercises.blend --python …`) pose le personnage sur une image d'un des 43 exercices animés, affiche son matériel, colore les groupes principaux/secondaires et rend un PNG transparent, avec le style par défaut de `style.json` ; `scripts/make_webp.py` (Python + Pillow, depuis PowerShell) assemble une séquence en WebP animé. Correspondance groupes de l'app → groupes du pack quasi directe (`chest`→`Chest`, `quads`→`Quadriceps`…) ; `trapeziusUpper`/`trapeziusLower` devront découper le masque `Trapezius` en hauteur. Rendus de travail dans `out/` (ignoré par git).
- **Machines du pack de matériel (D66)** : `model/machines/` (pack « Rigged Gym Equipment », licence Fab Standard, non versionné). `scripts/machine.py` remplace la machine simplifiée d'un exercice par l'une d'elles (`pack_exercises.json` → `machine`) : placement, corps calé par repères (`body.hips_to` = bassin dans le coin assise/dossier, `torso_angle` = inclinaison du dossier), pièce mobile pilotée par son os, deux modes — `follow: feet` (plateau qui suit les pieds, presse à cuisses) et `follow: body` (corps porté par le chariot, pieds fixes, hack squat : la distance bassin ↔ cheville de l'animation d'origine fixe la position du chariot, `depth` l'amplifie) —, mains sur des poignées mesurées sur le maillage avec l'orientation de poing de l'animation d'origine (la paume, pas le poignet, est amenée sur la barre), coudes orientés (`elbow_up/down/out`). **Vérifier avant de montrer** : `batch_pack.py check <clip>` (points du corps dans la machine par partie, écarts aux cibles, paume ↔ machine, angle du coude), `check_views.py <clip>` (8 vues), et pour les contacts une coupe de profil sans perspective (`ortho`, `cut_x`, grille de `side_grid.py`).
- **Illustrations 3D, mouvements construits (D66)** : un exercice absent du pack s'écrit dans `scripts/moves.py`, sur la base commune `scripts/movekit.py` (`Kit` : pose figée, pieds et mains fixes, coudes orientés, poignets droits, tapis ; `Band` : élastique tendu qui contourne le corps sans le traverser). La clé de `"fix"` dans `pack_exercises.json` est le nom de la fonction. Les mouvements plus anciens restent dans `machine.py`. `scripts/qa.py` contrôle chaque image en 3D (objet dans le corps, corps sous le sol, saut, à-coup ou retournement d'un coude ou d'un genou, poignet cassé, appui qui glisse, main enfoncée dans le corps, cheville pliée ou tendue à l’excès, main retournée (torsion de l’avant-bras, non jugée bras presque tendu), sortie du cadre) et sa fluidité (`motion.py`, testé par `python scripts/motion.py` : accélération → tremblements et saccades ; va-et-vient en trop) ; il tourne à chaque `batch_pack.py video`. Avant une vidéo : `batch_pack.py sheet <clip>` (planche 5 vues × 3 images + contrôle) ; pour régler : `batch_pack.py sweep <clip> "bend=60|70"`. Déclarer ce qui doit rester immobile : `"qa": {"still": {"Hand": 8}, "still_floor": {"Foot": 1}}` (cm permis par rapport au buste / au sol) ; un mouvement parasite fluide n'est visible que comme ça. Exception acceptée : clé `"qa": {"ignore": […], "press": {objet: cm}}` de l'exercice. Retoucher une animation du pack sans la refaire : `"fix": {"smooth": 4}` (lissage dans le temps) et `"arms"` (main et objet tenu décalés, `moves.py`) ; tractions : `even_elbow` fait avancer régulièrement l'angle du coude, pas la hauteur du corps (sinon le coude saute bras presque tendu).
- **Illustrations 3D, exercices avec charge (D66)** : `scripts/lifts.py` complète `movekit.py` pour les haltères, barres, poulies et machines construites (`Lift` : bras calculés directement, poignets droits ; `Tower` : tour à poulie dont le câble et la pile suivent la main ; `Rope`, `Handle`). `live=True` garde le corps d'une animation du pack et ne refait que les bras. Réglages utiles dans `pack_exercises.json` : `fix.hide_gear` (masque une pièce du matériel), `hang_pull.hang` (jambes relâchées en suspension). L'ordre des prochaines vidéos est dans `tools/illustrations/PRIORITES.md`. Ne jamais lancer deux rendus `video` en même temps : ils effacent leurs images l'un l'autre.
- **Illustrations 3D, exercices classiques (D66)** : `scripts/classics.py` ajoute à `lifts.py` la classe `Body` (bassin, pas, barre libre ou guidée, bras pendants) et des fonctions réglables partagées par plusieurs exercices : `press_bar`, `chest_fly`, `bar_hold`, `hinge`, `lunges`, `hip_machine`, `machine_preacher`… `grip(..., fit=True)` garde le poignet parfaitement droit. Un objet marqué `frame_me` compte dans le cadrage de la caméra. `fix.fingers_from_L` / `fingers_from_R` : doigts repris d'une autre animation, main par main. `qa.py` mesure aussi les longues barres tous les 2 cm (`dense`) et les bras enfoncés dans le buste ou les cuisses (défaut « bras » au-delà de 2,5 cm, réglable par `"qa": {"arm": cm}`). La charge montrée doit être celle de la fiche (haltères, barre…).
- **Capture de mouvement (D66)** : `tools/mocap/` (environnement `.venv` et modèle MediaPipe non versionnés). `detect.py <vidéo> <dossier>` détecte le squelette en local (MediaPipe Pose) et écrit `pose.json` + une vidéo de contrôle ; `extract.py` en tire une répétition (`reps/*.json` : avancée, direction des coudes, inclinaison du buste, position du poignet au plus loin). L'option `mocap` d'une machine en mode levier (`machine.py`) s'en sert pour le rythme et la fin du mouvement. Tirage vertical (« Lat Pulldown ») : barre en ligne droite de la poulie vers le haut des pecs (`drive.bar_line`, la corde garde son inclinaison), épaules immobiles (`shoulders_fixed`), avant-bras orientés au mieux dans l'axe du câble (`forearm: "cable"`, `elbow_out` pour écarter les coudes), buste penché en arrière.

### Corps (SA-06, SA-07)
Code : `lib/features/body/` (domain : `BodyMeasurementField`, `body_measurement_stats.dart` ; data : `BodyRepository` ; presentation : `NewMeasurementScreen`, `BodyTab`).

- **Une mesure par jour (RG-22)** : `BodyMeasurements` (migration v8 → v9) a une ligne par jour (`measured_at`, index unique), avec les 10 champs en colonnes nullables plutôt qu'une ligne par champ — en saisir un autre le même jour ne fait qu'écraser les colonnes fournies (`BodyRepository.addMeasurement`, `Value.absent()` pour les champs non touchés, comme `updateSet`). `BodyMeasurementField` (enum) centralise le libellé, l'unité et les bornes de chacun, et sait lire sa valeur dans une ligne (`valueOf`) : la liste des tours (SA-07) itère sur l'enum plutôt que de dupliquer 10 fois le même widget.
- **Moyenne lissée (RG-20) et écart (RG-21)** : fonctions pures sur `List<MeasurementPoint>` (record `{date, value}`, pas de dépendance à Drift). `smoothedWeight` fait, pour chaque pesée, la moyenne des pesées dans la fenêtre des 7 jours précédents (bornes incluses) — pas une moyenne glissante sur des jours fixes, puisque les pesées ne sont pas quotidiennes. `measurementDelta` calcule la référence selon la règle : poids/masse grasse/masse musculaire cherchent la mesure la plus récente d'au moins 30 jours, puis retombent sur la toute première ; les tours utilisent toujours la première.
- **Formulaire (SA-06)** : `NewMeasurementScreen` ne préremplit rien dans les champs (juste un indice grisé, `hintText`, via `BodyRepository.latestValues`) : contrairement aux séries d'une séance, valider sans toucher un champ n'enregistre rien pour lui.
- **Onglet Corps (SA-07)** réutilise `LineChart`/`StatsPeriod` de la fiche exercice plutôt que d'en refaire une variante. Masse grasse et masse musculaire restent des lignes (nom, valeur, écart) : plus simples à lire qu'une silhouette pour des chiffres seuls.
- **Silhouette annotée des tours (D26, D27, D31, D33)** : `AnnotatedBodySilhouette` réutilise la silhouette neutre de la carte des muscles (`BodySilhouette(load: {})`, tout gris puisque `muscleZoneProgress` vaut 0 partout) plutôt que d'en redessiner une. Les 9 tours (`BodyMeasurementField.circumferences`) sont toujours listés, même sans valeur encore saisie (D33) : `values` (`Map<BodyMeasurementField, double>`) ne contient que ceux déjà renseignés, `_CircumferenceLabel.value` (`double?`) affiche juste le nom quand il est absent (`values[field]`, pas de filtre en amont), en gris plutôt que dans la couleur de sélection ; sa zone tactile (étiquette ou dessin, `values.containsKey(field)`) ne fait rien tant qu'il n'y a rien à afficher. La hauteur de chaque étiquette (cou, poitrine, bras, avant-bras, taille, hanches, fesses, cuisse, mollet) n'est pas devinée à la main : `boundsOf(view, part)` (fonction publique de `body_silhouette.dart`) donne le rectangle englobant du tracé d'un muscle déjà connu de la carte des muscles (`Path.getBounds()`), dont le centre sert de repère (ex. tour de bras ↔ centre des biceps, tour d'avant-bras ↔ centre des avant-bras). Cou, hanches et fesses n'ont pas de tracé dédié en vue de face : au-dessus des trapèzes pour le premier, entre le bas des abdos et le haut des quadriceps pour les hanches, un peu plus bas encore pour les fesses (au dos sur la vraie silhouette). Chaque étiquette (nom, valeur, trait de rappel) occupe une ligne de hauteur fixe centrée exactement sur la hauteur calculée ; l'écart (RG-21), facultatif, s'ajoute en dessous sans décaler cet alignement. Colonnes de 132 px (et non 120) : assez large pour « Avant-bras » seul, le plus long des 9 noms, sans valeur à côté pour le raccourcir.
- **Onglet Corps : les tours d'abord, un graphique commun ensuite (D31, D33, D40, D45)** : la section « Tours » passe avant le graphique (plus qu'après, D26) et reste affichée même sans aucune mesure (D33 : `BodyTab._content` n'a plus de branche « vide » séparée, `rows` peut être `[]`), en tirant parti de la largeur libérée par la réduction du padding horizontal (16 → 8) pour agrandir la silhouette. `BodySilhouette` (déjà tactile par zone pour la carte des muscles, SA-04) est réutilisée telle quelle ici : toucher directement le dessin marche pour les 6 tours qui ont un tracé musculaire dédié (`_bodyPartOf` dans `annotated_silhouette.dart` : poitrine, bras, avant-bras, taille, cuisse, mollet) ; cou, hanches et fesses restent seulement tactiles sur leur étiquette, faute de tracé (mêmes limites que ci-dessus). Toucher une zone avec une valeur (dessin ou étiquette), le chiffre du poids, ou la ligne de masse grasse/masse musculaire (`_SummaryRow.onTap`, D45) — tout pose `_selectedField`, affiché dans un graphique unique en bas de page (titre, valeur, écart, courbe, période) ; celui du poids par défaut (ou du premier champ renseigné, s'il n'y a pas de poids ; un message invite à ajouter une mesure s'il n'y en a vraiment aucune). Ce graphique n'est plus tapotable (D40) : il n'y a plus de page séparée à ouvrir (`MeasurementDetailScreen` et sa route, supprimées en D45 avec `BodyRepository.updateValue`/`clearValue`, qui ne servaient qu'à elle — plus aucun moyen de corriger ou supprimer une mesure d'un jour passé, demandé explicitement).
- **Lissé ou brut, pour le poids seulement (D41)** : `_fieldSection` affiche un `SegmentedButton<bool>` (`_smoothWeight`) juste au-dessus de la courbe, uniquement quand le champ affiché est le poids. Le chiffre au-dessus (dernière valeur) et l'écart (RG-21) restent calculés sur les valeurs brutes dans tous les cas — seule la courbe elle-même bascule entre `smoothedWeight(points)` et les points bruts. Signalé après confusion : le dernier point de la courbe lissée (moyenne des 7 derniers jours, RG-20) peut tomber loin de la dernière pesée affichée au-dessus, sans que ce soit un bug de calcul des coordonnées.
- **Le poids, sous la silhouette : juste un chiffre qui sélectionne (D42-D44)** : essayé d'abord comme un `_SummaryRow` ouvrant une page de détail (comme masse grasse et masse musculaire, D42), puis simplifié à juste le chiffre et l'unité, centrés, sans nom ni écart (`Center(child: Text(...))` dans un `InkWell`, D43) — le poids n'a donc pas la même forme que masse grasse/masse musculaire juste en dessous, volontairement. Son `onTap` a changé une dernière fois (D44) : il pose `_selectedField = BodyMeasurementField.weight` (exactement comme toucher un tour sur la silhouette, D31) plutôt que de naviguer — naviguer donnait l'impression du graphique cliquable retiré en D40, en passant par une autre ligne (masse grasse et masse musculaire ont suivi le même chemin ensuite, D45). `_SummaryRow.trailing` (masse grasse, masse musculaire) reste posé dans un `ConstrainedBox(maxWidth: 140)`, et `_DeltaText` force une seule ligne (`maxLines: 1, overflow: TextOverflow.ellipsis`) : sans ça, un écart à référence longue (« depuis le 1 sept. », RG-21, quand les deux mesures ont moins de 30 jours d'écart) peut faire planter `ListTile` (sa propre vérification refuse qu'un widget de fin prenne toute la largeur de la ligne) — latent depuis la toute première utilisation de `_SummaryRow`, repéré en donnant au poids sa propre ligne (D42).

### Activité (D36, D37)
Code : `lib/features/activity/` (domain : `ActivityMetric`, `ActivitySummary`, `aggregateByDay` ; presentation : `ActivityTab`, `activity_providers.dart`, sous-onglet de `StatsScreen`) et `lib/core/platform/health_data.dart` (`HealthData`, `PlatformHealthData`).

- **Une seule dépendance pour les deux OS** : le paquet [`health`](https://pub.dev/packages/health) enveloppe Health Connect (Android) et HealthKit/Apple Santé (iOS) derrière une seule API (`Health()`, `HealthDataType`, `HealthDataPoint`). `PlatformHealthData` (`HealthData` implémenté, même patron que `ScreenAwake`/`RestNotifications` : interface + implémentation réelle + provider, erreurs avalées avec `debugPrint`, jamais remontées à l'utilisateur) lit 4 types (`STEPS`, `DISTANCE_DELTA`, `ACTIVE_ENERGY_BURNED`, `SLEEP_ASLEEP`) — les unités par défaut du paquet correspondent déjà à ce qu'on veut (pas, mètres, kcal, minutes), pas de conversion à préciser.
- **Agrégation par jour, en fonction pure testable** : `getHealthDataFromTypes` renvoie un échantillon par capteur/intervalle (`HealthDataPoint`, type du paquet). `PlatformHealthData` les convertit d'abord en `ActivitySample` (`{from, to, metric, value}`, un type maison) avant d'appeler `aggregateByDay` (domain), qui ne connaît donc jamais les types du paquet `health` — testable sans lui, sur le modèle « règles métier = fonctions pures ». Un échantillon à cheval sur deux jours (une nuit de sommeil) compte pour le jour de son début, faute de mieux.
- **Écran d'autorisation, pas un simple manque de donnée (D33 vs D36)** : contrairement à Corps/Muscles, où une mesure/série pas encore saisie n'empêche pas d'afficher le reste (D33), l'onglet Activité n'a vraiment rien à montrer sans l'autorisation santé : `ActivityTab` bascule sur un écran dédié (bouton « Autoriser l'accès », qui appelle `requestPermission()` puis invalide `activityPermissionProvider`) plutôt que d'afficher un contenu vide.
- **4 mesures, un graphique commun** : comme la fiche exercice (`ExerciseMetric`/`_Chips`) plutôt que la silhouette du Corps (pas de mapping anatomique pertinent pour des pas ou du sommeil) — des `ChoiceChip` choisissent la mesure affichée, `LineChart`/`StatsPeriod` (réutilisés tels quels) tracent son historique.
- **Configuration native, à vérifier sur un vrai appareil** : `AndroidManifest.xml` déclare les permissions `health.READ_*` (pas de `WRITE_*`, lecture seule) et `ACTIVITY_RECOGNITION` (requise par Health Connect pour les pas), plus le couple `activity-alias`/`intent-filter` que Health Connect exige pour afficher son propre écran d'autorisation ; `MainActivity` étend `FlutterFragmentActivity` (pas `FlutterActivity`) à partir d'Android 14, requis par le paquet pour `registerForActivityResult`. Côté iOS, `Info.plist` a sa clé `NSHealthShareUsageDescription`, et `Runner.entitlements` porte la capacité HealthKit — mais ce fichier seul ne suffit pas : l'activer réellement (case à cocher « Signing & Capabilities » dans Xcode, réglage de build `CODE_SIGN_ENTITLEMENTS`) demande un Mac, jamais fait à ce stade (développement sous Windows). Vérifié : `flutter analyze`, `flutter test`, `flutter build apk --debug`. Pas vérifié : usage réel sur téléphone (permission Health Connect, données Zepp Life), et tout le côté iOS.

### Migrations (NF-08)

La base installée sur le téléphone doit évoluer **sans perte de données** à chaque nouvelle version de l'app. On utilise l'outil officiel de Drift :

1. Modifier `tables.dart`, puis incrémenter `schemaVersion` dans `app_database.dart`.
2. `dart run build_runner build`, puis `dart run drift_dev make-migrations`. L'outil :
   - enregistre la nouvelle structure dans `drift_schemas/app_database/drift_schema_vN.json` (à committer) ;
   - génère `app_database.steps.dart`, dont la fonction `stepByStep(fromXToY: …)` donne accès à chaque version de la structure ;
   - génère `test/drift/app_database/` : tests qui vérifient que chaque migration aboutit **exactement** à la structure d'une base neuve.
3. Écrire l'étape `fromXToY` dans `app_database.dart` et compléter le test d'intégrité des données dans `test/drift/app_database/migration_test.dart`.

Configuration dans `build.yaml`. Historique des versions :

| Version | Changement |
|---|---|
| v1 | Structure initiale (M1) |
| v2 | Fiche exercice : `notes` → `instructions`, ajout de `weight_unit`, consignes des 10 exercices intégrés |
| v3 | Modèles : ajout de `planned_weight_kg`, `planned_reps`, `planned_duration_seconds` à `workout_sets` |
| v4 | Note d'exercice : ajout de `exercises.note`, remplie avec la note de séance la plus récente de chaque exercice |
| v5 | Carte des muscles : ajout de `exercises.secondary_muscles`, rempli pour les exercices intégrés d'après le tableau de la bibliothèque (SPEC §5.1) |
| v6 | Groupes musculaires plus précis (D20) : **aucune colonne ajoutée**, seulement des valeurs corrigées. « Dos » devient `lats` par défaut (`body_part` et `secondary_muscles`), puis Rowing et Pull-Up confirmés en `lats`, Soulevé de terre en `lowerBack` |
| v7 | Bibliothèque élargie (D21) : **aucune colonne ajoutée**, 73 exercices intégrés de plus (`builtInExercisesAddedInV7`), pour qu'aucun groupe musculaire de la carte ne reste sans exercice |
| v8 | Noms d'exercices en anglais (D22) : **aucune colonne ajoutée**, `name` et `name_normalized` des exercices intégrés réécrits (`builtInNames`), sans toucher aux exercices perso |
| v9 | Poids et mensurations (SA-06 à SA-08) : nouvelle table `body_measurements`, avec son index |
| v10 | Mensurations : ajout de `body_measurements.forearm_cm` et `glutes_cm` (D27) |
| v11 | Chest Dip et Tricep Dip passent en « poids + reps » (D28) : **aucune colonne ajoutée**, `tracking_type` corrigé pour ces deux exercices intégrés |
| v12 | Trapèzes scindés en haut et milieu/bas (D29) : **aucune colonne ajoutée**, `body_part`/`secondary_muscles` corrigés (exercices intégrés réattribués, exercices perso basculés par défaut vers le haut) |
| v13 | Bibliothèque élargie à 528 exercices (D30) : **aucune colonne ajoutée**, 445 exercices intégrés de plus (`builtInExercisesAddedInV13`), à partir du jeu de données ouvert RepDB |
| v14 | Nutrition (NU-01 à NU-08, D46/D47) : nouvelles tables `foods` et `food_entries` |
| v15 | Bibliothèque de ~3079 aliments génériques intégrés (D53) : ajout de `foods.is_built_in`, insertion de `builtInFoods` (table Ciqual 2020) |
| v16 | Doublons de granularité Ciqual retirés (D54) : **aucune colonne ajoutée**, suppression des ~1739 aliments intégrés devenus inutiles (`foodsRemovedInV16`), ~1340 restants |
| v17 | Photo perso pour un exercice créé (D56) : ajout de `exercises.photo_path` |
| v18 | Muscles secondaires d'exercices intégrés corrigés (D67) : **aucune colonne ajoutée**, `exercises.secondary_muscles` réécrit depuis `builtInSecondaryMuscles` pour les identifiants de `builtInSecondaryMusclesFixedInV18` (Chest-Supported Row (Machine) : + trapèze milieu/bas), jamais pour un exercice perso |
| v19 | Close Grip et V-Bar Lat Pulldown, même geste (poignée en V, prise neutre), mêmes muscles secondaires (D68) : **aucune colonne ajoutée**, `secondary_muscles` réécrit pour les identifiants de `builtInSecondaryMusclesFixedInV19` (biceps, épaules, trapèze milieu/bas), jamais pour un exercice perso |
| v20 | Familles et muscles pondérés (D69, D72, D76) : table `exercise_families` (78 familles intégrées), `exercises.muscle_weights` (converti de `body_part` à 100 % + `secondary_muscles` à 50 %, exercices perso compris) et `exercises.family_id` (exercices intégrés rattachés). Les 5 doublons de `builtInMergedDuplicates` sont fusionnés : séances et modèles rattachés à l'exercice gardé, note reprise, doublon supprimé. Une nouvelle installation n'a plus ces doublons (523 exercices) |
| v21 | Libellé court des variantes (D77) : ajout de `exercises.variant_label`, rempli pour les exercices intégrés depuis `builtInVariantLabel` |
| v22 | Un côté à la fois (D73) : `exercises.is_unilateral` (cochée pour les 47 exercices intégrés de `builtInUnilateral`) et `workout_sets.reps_right` ; libellés des variantes intégrées réappliqués (« Câble » → « Poulie », comme le matériel) |
| v23 | Un modèle prévoit aussi le côté droit (D73) : `template_sets.reps_right` et `workout_sets.planned_reps_right` |
| v24 | Fiche intégrée corrigée (D78) : Back Lever (groupe principal, muscles pondérés, consignes), données seulement |
| v25 | Fiche intégrée corrigée (D78) : Ball Pike (abdos en principal ; épaules, obliques, quadriceps en secondaires), données seulement |
| v26 | Fiches intégrées corrigées (D78) : muscles manquants de 6 exercices (`builtInExercisesFixedInV26`), données seulement |

### Bibliothèque initiale (EX-01)
- `lib/core/database/seed/built_in_exercises.dart` contient les 528 exercices intégrés (10 du MVP + 73 de plus en D21 + 445 de plus en D30) de [SPEC §5.1](SPEC.md#51-bibliothèque-dexercices-ex), insérés au premier lancement (`onCreate`). On a choisi un fichier Dart plutôt que JSON : les valeurs d'enum sont vérifiées à la compilation, et il n'y a aucun fichier à charger. Chaque exercice a un **UUID fixe**, ce qui permet aux versions suivantes d'ajouter ou corriger des exercices intégrés, par une migration, sans créer de doublons.
- **D21 (élargissement)** : `builtInExercisesAddedInV7` filtre `_builtIns` par un ensemble d'identifiants (`_addedInV7`), pour que la migration v6 → v7 n'insère que les nouveaux exercices (les 10 d'origine ne sont pas retouchés). Les tracés de la silhouette (SA-04) sont bien plus détaillés que les groupes musculaires principaux des exercices : chaque groupe a maintenant 2 à 8 exercices, dans plusieurs catégories (barre, haltères, machine, poulie, poids du corps…), pour que la carte des muscles ait de vraies données à afficher.
- **Filtres fusionnés, à choix multiples (D38)** : `ExerciseFilter` (exercise_providers.dart) garde `bodyParts`/`equipment` en `Set` plutôt qu'une valeur `?` unique ; `ExerciseFilterNotifier.toggleBodyPart`/`toggleEquipment` ajoutent/retirent une valeur du bon ensemble, `ExerciseRepository.watchExercises` filtre avec `isInValues(set)` (ensemble vide = pas de filtre, comme avant `== null`). Côté écran (`exercises_screen.dart`), un seul `_FilterButton` (plus une puce par catégorie) ouvre `_FilterSheet` : les deux catégories l'une sous l'autre, chacune en `FilterChip` à cocher dans un `Wrap`, sur le modèle de l'app Strong plutôt que la feuille à choix unique d'avant (une `ListTile` par valeur, `Navigator.pop` à la première touchée).
- **Un filtre laissé actif cachait un exercice qu'on venait de créer** (signalé par l'utilisateur) : recherche et filtres de `watchExercises` se combinent, sans indice visible sur lequel bloque. `ExercisesScreen._createExercise` passe de `context.go` à `context.push<String>` (attend l'identifiant créé, comme le sélecteur le faisait déjà) et, à la création, efface recherche et filtres (`_makeVisible`) pour que le nouvel exercice soit toujours visible juste après.
- **Photo perso (EX-04, EX-05, D56)** : `lib/features/exercises/data/exercise_photo_storage.dart` (`ExercisePhotoStorage`) enregistre la photo prise (`labelPhotoCaptureProvider`, réutilisé depuis le scan d'étiquette nutrition, D52) comme fichier `<documents>/exercise_photos/<id>.jpg`, son chemin posé dans `exercises.photo_path` (`ExerciseRepository.setPhotoPath`, réservé aux exercices perso). Écriture et suppression **synchrones** (`writeAsBytesSync`/`deleteSync`) : sous `flutter test`, les appels fichier asynchrones ne se terminent jamais (horloge simulée de `pumpAndSettle`, même avec `tester.runAsync`), alors que les synchrones n'ont pas ce problème — et les fichiers sont petits (photo compressée), le blocage bref. Priorité d'affichage : photo perso, puis illustration RepDB, puis icône/initiale générique (`exercises_screen.dart`, `ExerciseMediaView`).
- **Nombre de fois fait, et sélection dans le sélecteur (D57)** : `WorkoutRepository.watchExerciseUsageCounts` compte, par exercice, les lignes distinctes de `workout_exercises` ayant au moins une série validée dans une séance terminée non supprimée (même critère que `watchExerciseHistory`, EX-07) ; le résultat (`Map<String, int>`) n'a pas d'entrée pour un exercice jamais fait, donc rien n'est affiché à droite de sa ligne (`exerciseUsageCountsProvider`), plutôt qu'un zéro — dans l'onglet Exercices comme dans le sélecteur. Dans le sélecteur, ce chiffre prend la place de l'ancienne case à cocher : la sélection se voit par une coche (au lieu de la photo/illustration) et un fond teinté (`ListTile.tileColor`) sur toute la ligne, et toucher la ligne sélectionne/désélectionne au lieu d'ouvrir la fiche — réservée désormais à un appui long (`onLongPress`).

### Bibliothèque d'aliments (NU-02, D53)
- `lib/core/database/seed/built_in_foods.dart` contient ~3079 aliments génériques, convertis depuis la **table Ciqual 2020** (ANSES, licence ouverte, créditée dans Réglages), insérés au premier lancement (`onCreate`) et à la migration v13 → v14 (`builtInFoods`). Chaque aliment a un **UUID fixe** (dérivé du code Ciqual), comme les exercices intégrés (D21), pour qu'une migration future puisse les corriger sans créer de doublons. Énergie manquante dans la table source : estimée depuis les macronutriments (Atwater, 4/4/9) plutôt que l'aliment écarté.
- **`foods.is_built_in`** distingue ces aliments de ceux créés par l'utilisateur, mais `FoodRepository.watchFoods` ne s'en sert plus pour filtrer (D54) : l'écran « Aliments » affiche tout, triés par nom, avec ou sans recherche.
- **Réduction des doublons de granularité (D54)** : la table Ciqual source détaille chaque aliment par découpe/variante (24 entrées pour l'agneau seul). `reduce.py` (hors du dépôt, historique de conversion) regroupe les lignes source par sous-groupe Ciqual (`alim_ssssgrp_code`) et ne garde que l'« aliment moyen » le plus générique du groupe quand il existe (le moins de virgules dans son nom) ; les groupes sans aliment moyen gardent toutes leurs entrées, faute de représentant évident. `lib/core/database/seed/foods_removed_in_v16.dart` liste les identifiants retirés, pour purger ceux déjà insérés sur un appareil passé par la v15.

### Sauvegarde
- Pas d'export dans le MVP. La **sauvegarde automatique d'Android** (Auto Backup, activée par défaut) copie les données de l'app sur le compte Google du téléphone : jusqu'à 25 Mo, environ une fois par jour, en Wi-Fi et en charge. Elle les restaure si l'app est réinstallée ou si on change de téléphone.
- ✅ Vérifié au M1 : `drift_flutter` range `appmuscu.sqlite` dans `getApplicationDocumentsDirectory()`, c'est-à-dire `/data/data/com.maxime.app_muscu/app_flutter/` sur Android (un dossier créé par `Context.getDir`). Auto Backup l'inclut par défaut, et le manifeste ne désactive pas `allowBackup`.

## 5. Stratégie de test

| Niveau | Quoi | Outil |
|---|---|---|
| Unitaire (domaine) | Volume, numérotation, placeholder, temps de repos effectif, nettoyage de fin de séance, calculs du minuteur, différences séance / modèle, brouillon de modèle | `test` + horloge factice (`clock`) |
| Unitaire (données) | Requête Précédent, contrainte « une seule séance en cours », suppression douce, migrations, seed, enregistrement des modèles et démarrage depuis un modèle | Drift en mémoire (`NativeDatabase.memory()`) |
| Widget | Parcours complets à travers l'app : chercher et créer un exercice (M2) ; ajouter un exercice → remplir une série → valider → la ligne de repos sous la série passe « en cours » (M3-M4) ; créer un modèle → le démarrer → le mettre à jour depuis le résumé, réorganiser par glisser-déposer (M5) | `flutter_test` + `testApp()`, `checkExercise()`, `dragUp()` (test/helpers/pump_app.dart), `addWorkout()`, `addTemplate()` et `addEmptyTemplate()` (test/helpers/test_database.dart). Les tests de la séance démarrent d'un modèle vide, « Séance libre » |

**Pièges des tests de widgets avec Drift**, gérés par `testApp()` :
- l'app doit être **démontée à l'intérieur du test**, suivi d'un `pump(Duration.zero)`. Drift ferme ses flux avec un minuteur de durée nulle, sinon le test échoue avec « A Timer is still pending » ;
- ne jamais appeler `tester.pumpWidget` dans un `addTearDown` : le test reste bloqué ;
- une liste n'affiche que ses éléments visibles, donc l'écran de test fait 360 × 1200 dp ;
- lancer les tests avec `flutter test --timeout 60s`, pour qu'un test bloqué échoue vite au lieu d'attendre 10 minutes ;
- les chronomètres passent par `clockTickProvider`, que `testApp()` remplace par un flux immobile : sinon `pumpAndSettle` ne se termine jamais ;
- `tester.pageBack()` cherche le bouton retour de `flutter/material`, pas celui de `material_ui` : il faut utiliser `tester.tap(find.byType(BackButton))` ;
- après `enterText`, faire un `pump()` avant un geste qui dépend de l'écran redessiné (ex. le retour bloqué par `PopScope` dès la première modification) : sinon le geste part dans la même image, avec l'ancien état.
| Manuel (téléphone) | Minuteur écran verrouillé, app tuée en pleine séance, reprise | Checklist à chaque jalon |

## 6. Environnement de développement (Windows)

Un guide pas à pas sera donné au jalon M0. En résumé :

1. Installer le **SDK Flutter** (stable), l'ajouter au `PATH`, puis lancer `flutter doctor`.
2. Installer **Android Studio**, qui fournit le SDK Android et les outils de compilation, puis `flutter doctor --android-licenses`.
3. Dans VS Code : extensions **Flutter** et **Dart**.
4. Activer le **débogage USB** sur le téléphone Android et le brancher au PC. L'app s'y installe directement, avec le *hot reload* : les modifications du code apparaissent en une seconde, sans réinstaller.
5. `git init` avec le `.gitignore` généré par Flutter.

## 7. Plan de développement

Chaque jalon se termine par quelque chose de **testable sur le téléphone**. À chaque étape, j'écris le code et j'explique les nouveaux concepts, puis tu testes sur ton téléphone.

| Jalon | Contenu | Exigences | Concepts Flutter / Dart découverts | Résultat testable |
|---|---|---|---|---|
| **M0 — Setup** ✅ | Installation, `flutter create`, lints, arborescence, thème clair/sombre, 3 onglets vides avec go_router, git | — | Bases de Dart, widgets, `StatelessWidget` / `StatefulWidget`, *hot reload*, `Scaffold`, `NavigationBar`, routes go_router et `StatefulShellRoute` | L'app démarre sur le téléphone avec 3 onglets |
| **M1 — Données** ✅ | Schéma Drift, index, seed des 10 exercices, repositories, tests unitaires | NF-07, NF-08, RG-* | Classes Dart, `async` / `Future` / `Stream`, SQL avec Drift, génération de code, tests unitaires | Tests verts |
| **M2 — Exercices** ✅ | Liste, recherche, filtres, création / édition / archivage ; fiche exercice (À propos, Historique, préférences kg/lb et repos) ; migration v1 → v2 | EX-01 → EX-10 | `ListView`, formulaires et validation, routes avec paramètres (`/exercices/:id`), Riverpod (providers, `Notifier`, `.family`), onglets (`TabBar`), migrations de base | Parcourir, chercher, créer des exercices, consulter leur fiche |
| **M3 — Séance** ✅ (WO-16 abandonnée ; WO-15 fait au M5 ; WO-20 au M6) | Séance vide (retirée au M5), séries, Précédent, validation, fin, résumé, reprise après arrêt | WO-01 → WO-21 (M/S) | État complexe, flux de la base dans l'UI (`StreamProvider`), `TextEditingController`, gestes (balayage, glisser-déposer), dialogues | 🏋️ **Première vraie séance à la salle** |
| **M4 — Minuteur** ✅ | Ligne de repos sous chaque série, temps de repos par série, notification de fin de repos (compteur compact RT-08 reporté au M6) | RT-01 → RT-07 | Interfaces et fausses implémentations pour les tests, permissions Android, notifications locales programmées, configuration Gradle et manifeste | Repos notifié téléphone verrouillé |
| **M5 — Modèles** ✅ | Création, modification, duplication, suppression, démarrer depuis un modèle (aperçu puis « Démarrer »), mise à jour depuis le résumé ; plus de séance vide ; sélecteur = onglet Exercices ; réorganiser par glisser-déposer ; migration v2 → v3 | TP-01 → TP-07 (sauf TP-06, supprimée), WO-15 | Réutiliser des widgets, transactions en base, sous-requêtes, brouillon en mémoire et `PopScope`, renvoyer un résultat d'un écran | Lancer « Push » depuis l'onglet Séance |
| **M6 — Réglages et finitions** ✅ | Réglages, séance réduite, compteur compact du repos, note d'exercice ; migration v3 → v4. *L'APK release est reporté (D15).* | ST-01 → ST-04, WO-20, RT-08, EX-11 | Thèmes, préférences, conteneur Riverpod créé avant `runApp`, canal de plateforme (Dart ↔ Kotlin), `GlobalKey` et `Scrollable.ensureVisible` | Séance réduite pendant qu'on consulte une fiche ; réglages appliqués |
| **M7 — Dernières idées** ✅ | Réordonner les modèles, repos enregistré comme défaut de l'exercice, notification qui ouvre la séance. Pas de note de séance (D16) | TP-08, RT-09, RT-10 | Widget générique réutilisé (`ReorderList`), lien profond depuis une notification, pile de navigation go_router (`router.state`) | Toucher « Repos terminé » ramène à la séance |
| **M8a — Stats : séances et fiche exercice** ✅ | Onglet Stats (sous-onglet Séances : barres par semaine, séances de la semaine, résumé en lecture seule, suppression d'une séance WO-23) ; onglet « Statistiques » de la fiche exercice | SA-01 → SA-03, EX-12 → EX-15, WO-23 | Dessin sur mesure (`CustomPainter`, `Canvas`), gestes sur un dessin, calculs de statistiques en fonctions pures, dates et semaines, fond de message animé (`AnimationController`) | Voir ses semaines d'entraînement, supprimer une séance, la courbe du développé couché |
| **M8b — Stats : muscles** ✅ | Muscles secondaires des exercices (migration v4 → v5), silhouettes face/dos colorées, liste des séries par muscle | SA-04, SA-05, EX-04, EX-09 | Rectangles arrondis (`RRect`) et détection du toucher dans une forme via une fonction pure testée sans widget, convertisseur de type Drift (liste ↔ texte), sélection multiple (`FilterChip`) | Voir quels muscles ont travaillé ce mois-ci |
| **M8c — Stats : corps** ✅ | Table des mesures (migration v8 → v9), formulaire, sous-onglet Corps (courbe du poids lissée, masse grasse/musculaire en lignes, tours autour de la silhouette de la carte des muscles), page d'une mesure | SA-06 → SA-08 | Sélecteur de date, moyenne glissante, réutilisation de `LineChart`/`StatsPeriod`/`BodySilhouette` de la fiche exercice et de la carte des muscles | Saisir son poids et ses tours, les voir évoluer |

## 8. Risques

| Risque | Conséquence | Parade |
|---|---|---|
| Notification de repos en retard (alarmes exactes, économie de batterie Android) | Minuteur peu fiable écran éteint | Permission alarmes exactes, sinon plan B *foreground service* (§4) |
| Champs reconstruits pendant la frappe | Curseur qui saute, valeurs perdues | Contrôleurs texte locaux + écriture différée (§4) |
| Téléphone perdu ou cassé | Séances perdues | Sauvegarde automatique Android (§4). Export manuel en v2 |
| Courbe d'apprentissage Flutter (débutant) | Blocages, découragement | Jalons courts, un seul nouvel outil à la fois, explications à chaque étape |
