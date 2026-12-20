# AppMuscu — Spécification fonctionnelle (MVP)

> Statut : **brouillon à valider** · Dernière mise à jour : 2026-10-04
> Document compagnon : [ARCHITECTURE.md](ARCHITECTURE.md) (choix techniques, modèle de données, plan de développement)

---

## 1. Vision

Application mobile de suivi de musculation inspirée de **Strong** : noter vite ses séances en salle (exercices, séries, poids, répétitions), réutiliser des modèles de séance et gérer ses temps de repos. L'app fonctionne entièrement hors-ligne, répond vite et s'utilise d'une main entre deux séries.

### Objectifs du MVP

1. Enregistrer une séance complète plus vite que sur papier.
2. Toujours voir ce qu'on a fait **la dernière fois** sur un exercice (colonne « Précédent »).
3. Démarrer une séance type **en deux gestes** depuis un modèle (carte, puis « Démarrer »).
4. **Ne jamais perdre de données** (app fermée, batterie vide, appel entrant).

### Hors périmètre du MVP

Écran d'historique des séances, export/import, comptes / sync cloud, supersets, calculateur de disques, cardio avec distance, intégrations santé, iOS. Tout ça est listé dans la [roadmap v2](#8-roadmap-après-le-mvp).

> Même sans écran d'historique, les séances terminées sont **conservées en base** : c'est ce qui alimente la colonne « Précédent » et les statistiques.
>
> **Après le MVP** : l'onglet Stats (séances par semaine, carte des muscles, mesures corporelles) et l'onglet « Statistiques » de la fiche exercice (courbes, records) ont été ajoutés (§5.6, EX-12 à EX-15, D17).

## 2. Contexte et contraintes

| Contrainte | Valeur |
|---|---|
| Utilisateurs | 1 seul (usage perso / apprentissage), pas de compte |
| Technologie | Flutter (Dart) |
| Plateforme cible | **Android uniquement** (développement sous Windows, tests sur le téléphone Android du développeur) |
| Développeur | Débutant en Flutter : chaque jalon introduit et explique ses nouveaux concepts |
| Réseau | Aucun, 100 % hors-ligne, pour tout le reste de l'app. Données stockées localement (SQLite). **Exception** : le scan de code-barre d'un aliment (NU-07) interroge OpenFoodFacts en ligne — nécessite une connexion, échoue proprement sinon (D47) |
| Évolutivité | Modèle de données conçu pour permettre une sync cloud en v2 sans migration destructive |
| Langue / unités | Interface en français, poids en kg |

## 3. Glossaire

| Terme | Définition |
|---|---|
| **Exercice** | Mouvement de la bibliothèque (ex. « Bench Press (Barbell) »). |
| **Séance** | Entraînement daté, avec une heure de début et de fin. |
| **Série** | Une ligne « poids × reps » (ou durée) d'un exercice dans une séance. |
| **Modèle** | Séance type réutilisable (ex. « Push ») : exercices et séries prévues. |
| **Précédent** | Valeurs de la série de même rang lors de la dernière séance contenant cet exercice. |
| **Placeholder** | Valeur grisée affichée dans un champ vide, reprise si on valide sans rien saisir. |
| **Temps de repos** | Durée de repos **propre à chaque série**. Le compte à rebours démarre quand on valide la série et s'affiche sur la ligne juste en dessous. |
| **Volume** | Σ (kg × reps) des séries validées. |
| **1RM estimé** | Charge qu'on pourrait soulever une seule fois, estimée à partir d'une série (RG-13). |
| **Muscles secondaires** | Muscles qu'un exercice fait travailler en plus de son groupe musculaire principal (triceps et épaules pour le développé couché). |
| **Mesure** | Valeur corporelle datée, saisie à la main : poids, masse grasse, masse musculaire ou tour (bras, taille…). |
| **Aliment** | Entrée de la bibliothèque personnelle de nutrition : nom, calories et macros (protéines, glucides, lipides) pour une portion de référence propre à l'aliment (ex. « 100 g », « 1 œuf »). |
| **Repas** | Entrée du journal d'un jour : un aliment, une quantité (multiplicateur de sa portion de référence), un libellé optionnel (petit-déj, midi, soir, collation). |
| **Objectif calorique** | Valeur quotidienne fixe de calories visée, réglée dans Réglages. |
| **Bilan (calorique)** | Calories consommées (repas du jour) moins calories actives brûlées (lues dans l'onglet Activité, D36). |

## 4. Navigation et écrans

Barre d'onglets en bas, 4 entrées :

| Onglet | Contenu |
|---|---|
| **Séance** | Liste des modèles, création de modèle. Toute séance démarre d'un modèle |
| **Exercices** | Bibliothèque, recherche, filtres, exercices perso |
| **Stats** | Séances par semaine, carte des muscles travaillés, poids et mensurations, activité (§5.6) |
| **Nutrition** | Bibliothèque d'aliments, journal du jour, bilan calorique (§5.7) |
| **Réglages** | Temps de repos par défaut, son et vibration, écran allumé, thème, objectif calorique |

L'écran **Séance en cours** s'ouvre en plein écran par-dessus les onglets. On peut le réduire en une barre au-dessus des onglets, visible dans tous les onglets (WO-20) :

```
┌──────────────────────────────────┐
│ ▔▔▔▔▔▔▔▔▔▔▔▔▔░░░░░░░░░░ (repos)  │
│ Push                ⏱ 1:12    ˄  │
│ 32:15                            │
├──────────────────────────────────┤
│ Séance  Exercices  Stats Réglages│
└──────────────────────────────────┘
```

Toucher un exercice, dans la bibliothèque ou depuis une séance (WO-22), ouvre sa **fiche** avec une flèche de retour (EX-07) :

```
┌──────────────────────────────────┐      ┌──────────────────────────────────┐
│ ←  Bench Press (Barbell)   ⋯  │      │ ←  Bench Press (Barbell)   ⋯  │
│[À propos] Historique Statistiques│      │À propos [Historique] Statistiques│
├──────────────────────────────────┤      ├──────────────────────────────────┤
│      ┌────────────────────┐      │      │ ┌──────────────────────────────┐ │
│      │  (image générique) │      │      │ │ Push                         │ │
│      └────────────────────┘      │      │ │ mercredi 23 septembre 2026   │ │
│ Groupe musculaire    Pectoraux   │      │ │  1   80 kg × 8    ★          │ │
│ Muscles second.  Triceps, Épaules│      │ │  2   82,5 kg × 6             │ │
│ Catégorie                Barre   │      │ │  3   80 kg × 6               │ │
│ Instructions                     │      │ └──────────────────────────────┘ │
│ 1. Allonge-toi sur le banc…      │      │ ┌──────────────────────────────┐ │
│                                  │      │ │ Séance du soir               │ │
│ Préférences                      │      │ │ lundi 21 septembre 2026      │ │
│ Unité                 [kg | lb]  │      │ │  1   77,5 kg × 8  ★          │ │
│ Minuteur de repos  Réglage global│      │ └──────────────────────────────┘ │
└──────────────────────────────────┘      └──────────────────────────────────┘
```

Le menu ⋯ (Modifier, Supprimer) n'existe que pour les exercices perso. Le 3e onglet, « Statistiques », est décrit plus bas (EX-12 à EX-15).

### Maquette : modèles (onglet Séance et éditeur)

```
┌──────────────────────────────────┐      ┌──────────────────────────────────┐
│ Séance                           │      │ ←  Modifier le modèle  [Enreg.]  │
├──────────────────────────────────┤      ├──────────────────────────────────┤
│ Modèles              + Nouveau   │      │ Nom du modèle                    │
│ ┌──────────────────────────────┐ │      │ Push                             │
│ │ Push                      ⋯  │ │      │                                  │
│ │ 3 × Bench Press (Barbell) │ │      │ Bench Press (Barbell)      ⋯  │
│ │ 3 × Développé militaire      │ │      │ Série        kg        Reps      │
│ │ 4 × Squat (Barbell)            │ │      │   1       [ 80  ]    [  8  ]     │
│ │ Il y a 3 jours               │ │      │ ───────────── 2:00 ───────────── │
│ └──────────────────────────────┘ │      │   2       [ 80  ]    [  8  ]     │
│                                  │      │ ───────────── 2:00 ───────────── │
│                                  │      │        + Ajouter une série       │
│  toucher → aperçu + [▶ Démarrer] │      │    [ + Ajouter des exercices ]   │
└──────────────────────────────────┘      └──────────────────────────────────┘
```

Menu ⋯ d'une carte : Modifier, Dupliquer, Réorganiser, Supprimer (appui long sur une carte = Réorganiser). Menu ⋯ d'un exercice dans l'éditeur : Réorganiser, Retirer du modèle.

### Maquette : réorganiser les exercices (séance et éditeur de modèle)

```
Appui long sur le nom d'un exercice (ou ⋯ → Réorganiser) :
┌──────────────────────────────────┐
│ Glisse les exercices pour   [OK] │
│ changer leur ordre               │
├──────────────────────────────────┤
│ ≡  Bench Press (Barbell)      │
│ ≡  Squat (Barbell)                 │
│ ≡  Pull-Up                     │
└──────────────────────────────────┘
OK → les séries réapparaissent
```

### Maquette : onglet Stats (SA)

```
┌──────────────────────────────────┐      ┌──────────────────────────────────┐
│ Stats                            │      │ Stats                            │
│  [Séances]   Muscles     Corps   │      │   Séances   [Muscles]    Corps   │
├──────────────────────────────────┤      ├──────────────────────────────────┤
│ Séances par semaine              │      │ 7 j  [30 j]  3 mois  1 an  Tout  │
│                              ░   │      │                                  │
│         ▒         ▒     ▓    ▒   │      │       Face            Dos        │
│    ▒    ▓    ░    ▓     ▒    ▓   │      │   (silhouette)   (silhouette)    │
│    ▓    ░    ▒    ░     ▓    ░   │      │     Peu ░░▒▒▓▓██ Beaucoup        │
│   ─────────────────────────────  │      │                                  │
│    août             sept.        │      │ Séries sur 30 jours              │
│ ▓ Push    ▒ Pull    ░ Jambes     │      │ Pectoraux     18   ████████████  │
│                                  │      │ Dos           15   ██████████    │
│ Semaine du 21 septembre          │      │ Triceps      9,5   ██████        │
│ Push      lun. 21    52 min   ›  │      │ Quadriceps     8   █████         │
│ Pull      mer. 23    48 min   ›  │      │ …                                │
│ Jambes    ven. 25    61 min   ›  │      │                                  │
└──────────────────────────────────┘      └──────────────────────────────────┘
 une barre par semaine, un bloc par         muscles colorés du gris (rien) au
 séance, couleur = modèle (RG-16)           rouge foncé (le plus travaillé)
```

```
┌──────────────────────────────────┐      ┌──────────────────────────────────┐
│ Stats                            │      │ ←  Nouvelle mesure  [Enregistrer]│
│   Séances    Muscles    [Corps]  │      ├──────────────────────────────────┤
├──────────────────────────────────┤      │ Date           samedi 26 sept.   │
│ Poids                  78,4 kg › │      │                                  │
│ ▼ 1,2 kg en 30 jours             │      │ Poids (kg)             [ 78,4 ]  │
│ ‾‾╲__╱‾╲___╱‾╲____  (+ moyenne)  │      │ Masse grasse (%)       [ 15,2 ]  │
│ 1 mois  [3 mois]  1 an  Tout     │      │ Masse musculaire (kg)  [ 35,1 ]  │
│ Masse grasse     15,2 % ▼ 0,4  › │      │                                  │
│ Masse musculaire 35,1 kg ▲ 0,3 › │      │ Tours (cm)                       │
│                                  │      │ Cou                    [  38  ]  │
│  Cou 38 ────────  ◯              │      │ Poitrine               [ 102  ]  │
│  Poitrine 102 ── ╱█╲ ── Bras     │      │ Bras                   [ 38,5 ]  │
│  Taille 82 ▼1 ──  █     38,5 ▲0,5│      │ Taille                 [  82  ]  │
│  Hanches 96 ──── █ █             │      │ …                                │
│  Cuisse 58 ───── █ █ ── Mollet 38│      │                                  │
│                      [+ Mesure]  │      │ valeurs grisées = dernière mesure│
└──────────────────────────────────┘      └──────────────────────────────────┘
 toucher une mesure → sa page (SA-08)        seuls les champs remplis comptent
```

### Maquette : fiche exercice, onglet « Statistiques » (EX-12 à EX-15)

```
┌──────────────────────────────────┐
│ ←  Bench Press (Barbell)   ⋯  │
│À propos  Historique [Statistiques]
├──────────────────────────────────┤
│ [1RM estimé]  Poids max  Volume  │
│ 105 ┤                 •──•       │
│ 100 ┤       •──•──•──╱           │
│  95 ┤ •──•─╱                     │
│     └─────────────────────────   │
│ 3 mois   [1 an]   Tout           │
│                                  │
│ Records                          │
│ 1RM estimé     105 kg   12 sept. │
│ Poids max      92,5 kg   5 sept. │
│ Meilleure série 85 kg × 8        │
│ Meilleur volume 2 480 kg         │
│                                  │
│ Records par nombre de reps       │
│ Reps   Poids       Date          │
│  1     100 kg      12 sept.      │
│  5     90 kg       29 août       │
│  8     85 kg       12 sept.      │
│                                  │
│ Fréquence                        │
│ 24 séances · 1,8 par semaine     │
│ Dernière fois : il y a 3 jours   │
└──────────────────────────────────┘
```

### Maquette : séance en cours

```
┌────────────────────────────────────────────┐
│ ⌄   Séance du matin            [Terminer]  │
│     Durée 00:42:17                         │
├────────────────────────────────────────────┤
│ Bench Press (Barbell)              ⋯    │
│ Série   Précédent     kg     Reps     ✓    │
│  1      80 × 8        82,5   8       [✓]   │  ← série validée (colorée)
│  ─────────────── ✓ 1:30 ───────────────    │  ← repos terminé (surligné comme la série)
│  2      80 × 8        82,5   7       [✓]   │
│  ▓▓▓▓▓▓▓▓▓▓░░░░░░ 1:23 ░░░░░░░░░░░░░░░░    │  ← repos en cours (progression)
│  3      80 × 7        82,5   6       [ ]   │
│  ──────────────── 2:00 ────────────────    │  ← repos prévu
│  4      77,5 × 6      77,5   6       [ ]   │  ← placeholders grisés
│  ──────────────── 2:00 ────────────────    │  ← repos avant l'exercice suivant
│            + Ajouter une série             │
├────────────────────────────────────────────┤
│ Barbell Row                        ⋯    │
│  ...                                       │
│         [ + Ajouter des exercices ]        │
│         [ Annuler la séance ]              │
└────────────────────────────────────────────┘
```

**Légende des lignes de repos** (RT-03) : chaque série est suivie de sa ligne de repos.

| Dans la maquette | État | Dans l'app |
|---|---|---|
| `──── 2:00 ────` | prévu | Temps de repos de la série, affiché discrètement |
| `▓▓▓▓░░░░ 1:23` | en cours | Barre de progression qui se remplit (▓ = temps écoulé, ░ = temps restant) avec le temps restant |
| `── ✓ 1:30 ──` | terminé | ✓, ligne surlignée de la même couleur que la série validée |

Chaque série a son propre temps de repos : ici 1:30 après la 1re série, 2:00 après les suivantes.

## 5. Exigences fonctionnelles

Priorités : **M** = Must (indispensable au MVP) · **S** = Should (MVP si le temps le permet) · **C** = Could (bonus)

### 5.1 Bibliothèque d'exercices (EX)

| ID | Exigence | Prio |
|---|---|---|
| EX-01 | L'app est livrée avec les **10 exercices de base** listés ci-dessous. *Complétés à 83 par D21 : liste exhaustive dans `lib/core/database/seed/built_in_exercises.dart`, chaque groupe musculaire de la carte des muscles (SA-04) ayant au moins deux exercices.* | M |
| EX-02 | Liste alphabétique avec recherche par nom, insensible à la casse et aux accents (« developpe » trouve « Développé couché »). | M |
| EX-03 | Filtres par groupe musculaire et par équipement. | S |
| EX-04 | Créer un exercice perso : nom, groupe musculaire, muscles secondaires (facultatifs, plusieurs possibles), catégorie (= équipement), type de suivi, instructions (facultatif). | M |
| EX-05 | Modifier ou supprimer un exercice perso, depuis le menu ⋯ de sa fiche. Un exercice supprimé est **archivé** : il disparaît de la bibliothèque mais reste en base avec les séances et modèles qui l'utilisent. | M |
| EX-06 | Le nom d'un exercice actif est unique (sans tenir compte de la casse ni des accents). | S |
| EX-07 | **Fiche exercice.** Toucher n'importe quel exercice ouvre sa fiche (avec retour arrière), qui a trois onglets : « À propos » (EX-09), « Historique » (EX-10) et « Statistiques » (EX-12 à EX-15). | M |
| EX-08 | **Préférences par exercice**, réglables pour tous les exercices, intégrés compris : unité des poids (kg ou lb, kg par défaut, masquée pour les exercices sans poids) et minuteur de repos (réglage global, désactivé, ou de 0:30 à 5:00). | M |
| EX-09 | **Onglet « À propos »** : image du mouvement (générique pour l'instant), groupe musculaire, muscles secondaires, catégorie, note (EX-11), instructions (fournies pour les exercices intégrés, saisies pour les exercices perso), préférences (EX-08). | M |
| EX-10 | **Onglet « Historique »** : un bloc par séance terminée où l'exercice a au moins une série validée, de la plus récente à la plus ancienne. Chaque bloc affiche le nom de la séance, la date et les séries validées (RG-02), avec la meilleure série marquée ★ (RG-13). | M |
| EX-11 | **Note d'exercice** : une note libre (réglage de la machine, sensations…) attachée à l'exercice lui-même, intégré ou perso. Elle s'ajoute ou se modifie depuis la fiche (section « Note »), depuis la séance ou depuis l'éditeur de modèle (menu ⋯), et elle est enregistrée tout de suite. Elle s'affiche sous le nom de l'exercice en séance et dans l'éditeur. | M |
| EX-12 | **Onglet « Statistiques » : courbe d'évolution.** Un point par séance de l'historique (EX-10). La valeur suivie se choisit selon le type de suivi : poids + reps → 1RM estimé (de la meilleure série, RG-13), poids max, volume de la séance (RG-01) ; reps seules → reps max d'une série, reps de la séance ; durée → durée max d'une série, durée de la séance. Période : 3 mois, 1 an (au départ) ou tout. Toucher un point affiche sa date et sa valeur. Sans historique : « Pas encore de statistiques ». | S |
| EX-13 | **Records** : les meilleures valeurs de tout l'historique, avec leur date. Poids + reps : 1RM estimé (avec la série qui l'a donné), poids max, meilleure série en volume (kg × reps), meilleur volume sur une séance. Reps seules : reps max d'une série, reps max sur une séance. Durée : durée max d'une série, durée max sur une séance. | S |
| EX-14 | **Records par nombre de reps** (poids + reps seulement) : pour chaque nombre de reps, le meilleur poids soulevé et sa date, seulement pour les vrais records (RG-18). | C |
| EX-15 | **Fréquence** : nombre de séances avec l'exercice, moyenne par semaine (RG-19), dernière fois (« Il y a 3 jours »). | C |

**Bibliothèque initiale**

| Exercice | Groupe musculaire | Muscles secondaires | Équipement | Type de suivi |
|---|---|---|---|---|
| Bench Press (Barbell) | Pectoraux | Triceps, Épaules | Barre | Poids + reps |
| Squat (Barbell) | Quadriceps | Fessiers, Ischios | Barre | Poids + reps |
| Deadlift (Barbell) | Lombaires | Fessiers, Ischios, Avant-bras | Barre | Poids + reps |
| Overhead Press (Barbell) | Épaules | Triceps | Barre | Poids + reps |
| Barbell Row | Dorsaux | Biceps, Épaules | Barre | Poids + reps |
| Leg Press | Quadriceps | Fessiers, Ischios | Machine | Poids + reps |
| Bicep Curl (Dumbbell) | Biceps | Avant-bras | Haltères | Poids + reps |
| Tricep Pushdown (Cable) | Triceps | — | Poulie | Poids + reps |
| Pull-Up | Dorsaux | Biceps, Avant-bras | Poids du corps | Reps seules |
| Plank | Abdos | — | Poids du corps | Durée |

**Types de suivi (MVP)**

| Type | Colonnes saisies | Exemples |
|---|---|---|
| Poids + reps | kg, reps | Développé couché, Squat |
| Reps seules | reps | Pull-Up |
| Durée | mm:ss | Gainage |

*Lest/assistance (± kg) et distance + durée arrivent en v2.*

**Équipements** (appelés « Catégorie » dans l'interface) **:** Barre, Haltères, Machine, Poulie, Kettlebell, Poids du corps, Élastique, Autre.
**Groupes musculaires :** Pectoraux, Trapèzes, Dorsaux, Lombaires, Épaules, Biceps, Triceps, Avant-bras, Abdos, Obliques, Quadriceps, Adducteurs, Ischios, Fessiers, Mollets, Corps entier, Cardio, Autre. *Depuis D20, « Dos » et « Abdos » et « Quadriceps » sont chacun devenus plusieurs groupes plus précis.* Les muscles secondaires se choisissent dans la même liste (sans le groupe principal, sans « Corps entier », « Cardio » ni « Autre »).

### 5.2 Séance en cours (WO)

| ID | Exigence | Prio |
|---|---|---|
| WO-01 | Une séance démarre toujours **depuis un modèle** (TP-05) et prend son nom, qui reste modifiable. *Plus de séance vide (D14).* | M |
| WO-02 | Une seule séance en cours à la fois. Si on en démarre une autre, l'app propose : « Reprendre la séance en cours » ou « L'abandonner et démarrer ». | M |
| WO-03 | Un chronomètre affiche le temps écoulé depuis le début de la séance. | M |
| WO-04 | Ajouter un ou plusieurs exercices via un sélecteur multi-sélection : c'est **l'onglet Exercices** lui-même (recherche, filtres, création), avec une case à cocher par exercice. Toucher le nom d'un exercice ouvre sa fiche, la case le sélectionne ; la sélection est conservée au retour de la fiche. Un exercice créé depuis le sélecteur est coché d'office. Chaque exercice ajouté arrive avec 1 série vide. Même sélecteur dans l'éditeur de modèle. | M |
| WO-05 | Chaque exercice affiche un tableau de séries : Série, Précédent, colonnes du type de suivi, case de validation ✓. Chaque série est suivie de sa ligne de repos (RT-03). | M |
| WO-06 | La colonne **Précédent** affiche les valeurs de la série de même rang lors de la dernière séance contenant l'exercice (RG-03, RG-04), ou « — » si aucune. Taper dessus recopie ces valeurs dans la série. | M |
| WO-07 | Les nombres se saisissent au pavé numérique. Le poids accepte les décimales, avec la virgule ou le point. Un champ vide affiche un placeholder grisé (RG-11). | M |
| WO-08 | **Valider une série** (✓) enregistre l'heure de validation, colore la ligne et lance le minuteur de repos. Un champ vide qui a un placeholder prend sa valeur. S'il reste un champ vide sans placeholder, la validation est refusée et le champ est signalé. | M |
| WO-09 | Retaper ✓ dévalide la série. | M |
| WO-10 | « + Ajouter une série » ajoute une série vide en bas de l'exercice. Elle reprend le temps de repos de la série au-dessus (RG-12). | M |
| WO-11 | Supprimer une série en la balayant vers la gauche, depuis la colonne « Série » ou « Précédent » : sur un champ de saisie, le glissement sélectionne du texte. Les séries sont renumérotées automatiquement. | M |
| WO-13 | Le menu ⋯ d'un exercice permet d'ajouter ou modifier **sa note** (EX-11, celle de l'exercice, pas de la séance), de le réorganiser (WO-15) et de le retirer de la séance. | M |
| WO-14 | Remplacer un exercice par un autre en gardant les séries (depuis le menu ⋯). | C |
| WO-15 | Réordonner les exercices par glisser-déposer : un appui long sur le nom d'un exercice (ou ⋯ → « Réorganiser ») réduit tous les exercices à une ligne ; on les fait glisser par la poignée ≡, puis « OK » rend l'affichage normal. Même geste dans l'éditeur de modèle. | S |
| ~~WO-16~~ | ~~Ajouter une note à la séance.~~ *Abandonnée (D16) : seule la note d'exercice (EX-11) existe.* | — |
| WO-17 | **Terminer la séance.** Une série non validée est dite *remplie* si toutes les valeurs de son type de suivi sont saisies (kg et reps, reps, ou durée). Les séries non validées vides ou incomplètes sont supprimées sans rien demander. S'il reste des séries remplies, une fenêtre simple, sans détail série par série, propose « Compléter » (les valider), « Jeter » (seulement s'il y a déjà au moins une série validée) ou « Annuler ». Les exercices qui n'ont plus aucune série sont retirés. S'il n'y a ni série validée ni série remplie, la séance ne peut pas être terminée : l'app propose de l'abandonner. | M |
| WO-18 | Après la fin, un **écran de résumé** affiche le nom, la date et les horaires (début → fin), la durée, le nombre d'exercices et de séries, et le volume total. Puis, pour chaque exercice : toutes ses séries validées (★ = meilleure, RG-13) et la **comparaison avec la dernière fois**, c'est-à-dire l'évolution du total (volume en kg, reps ou durée selon le type de suivi) avec son écart, et celle de la meilleure série (▲ / ▼ / =), avec la meilleure série de la dernière fois. « Première fois avec cet exercice » s'il n'y a pas de séance précédente. | M |
| WO-19 | Abandonner la séance (avec confirmation) la supprime définitivement. | M |
| WO-20 | Réduire la séance (« ˅ ») en une barre au-dessus des onglets, visible dans tous les onglets tant que la séance est en cours : nom, chrono, compteur et barre de progression du repos en cours. La toucher rouvre la séance, à la hauteur du repos en cours s'il y en a un. | S |
| WO-21 | **Persistance :** chaque modification est enregistrée immédiatement. Si l'app est tuée, on retrouve la séance intacte au redémarrage, avec la barre de séance réduite (WO-20). | M |
| WO-22 | Toucher le nom d'un exercice en séance ouvre sa fiche (EX-07), pour revoir son historique entre deux séries. Le menu Modifier / Supprimer y est masqué, pour ne pas quitter la séance par erreur. | M |
| WO-23 | **Supprimer une séance terminée** : dans l'onglet Stats, appui long sur une séance de la liste de la semaine (SA-03) → petit menu → « Supprimer la séance ». Pas de confirmation : le message « Séance supprimée » propose « Annuler » et se referme de lui-même après 3 s ; son fond se remplit d'une teinte plus claire, de gauche à droite, pour montrer le temps restant. Une fois refermé, la séance ne peut plus être récupérée. Elle disparaît des statistiques, de l'historique des exercices, de la colonne « Précédent » et de la date de dernière utilisation du modèle (suppression douce, RG-10, qui ne sert qu'à préparer une future synchronisation). | S |

### 5.3 Minuteur de repos (RT)

| ID | Exigence | Prio |
|---|---|---|
| RT-01 | Le temps de repos se définit **par série**. Une série sans valeur propre prend celle de l'exercice en bibliothèque, sinon le réglage global (2:00 par défaut). Voir RG-09. La valeur 0 désactive le minuteur pour cette série. | M |
| RT-02 | Valider une série démarre le minuteur de repos **de cette série**, avec son temps de repos. Un seul minuteur tourne à la fois : si on valide une autre série, le repos en cours s'arrête et le nouveau démarre sous la série qu'on vient de valider. Dévalider une série dont le repos tourne arrête le minuteur. | M |
| RT-03 | **Une ligne de repos suit chaque série**, y compris la dernière d'un exercice. Elle a trois états : **prévu** (temps de repos affiché discrètement, avant validation), **en cours** (barre de progression et temps restant, après validation), **terminé** (✓, surligné de la même couleur que la série validée, une fois le temps écoulé). | M |
| RT-04 | La ligne de repos **n'a aucun bouton**. Pour écourter un repos, il suffit de valider la série suivante (RT-02). Terminer ou abandonner la séance arrête aussi le minuteur. | M |
| RT-05 | À la fin du repos, une notification « Repos terminé — Prochaine série : *exercice* » s'affiche avec le son et la vibration du téléphone, que l'app soit ouverte, en arrière-plan ou l'écran verrouillé. L'autorisation d'afficher des notifications est demandée au lancement de l'app (Android ne pose la question qu'une fois). Son et vibration se coupent dans les réglages (ST-02). | M |
| RT-06 | Le minuteur reste exact quand l'app passe en arrière-plan, est tuée ou que l'écran se verrouille, car il repose sur une heure de fin absolue et non sur un décompte. | M |
| RT-07 | Taper sur une ligne de repos permet de modifier le temps de repos **de cette série**, avec une option « Appliquer à toutes les séries de l'exercice ». | M |
| RT-08 | Si la ligne de repos en cours sort de l'écran (défilement) ou si la séance est réduite (WO-20), un compteur compact « ⏱ 1:12 » s'affiche dans l'en-tête ou la barre réduite. Un tap dessus ramène à la ligne. | S |
| RT-09 | Dans le réglage de RT-07 (séance ou éditeur de modèle), une case « Enregistrer comme défaut de l'exercice » met aussi à jour la bibliothèque, tout de suite. Quand elle est cochée, le choix « Par défaut » disparaît. | C |
| RT-10 | Toucher la notification « Repos terminé » ouvre la séance en cours, que l'app soit en arrière-plan, sur un autre onglet ou fermée. Rien ne change si la séance est déjà affichée ou s'il n'y a plus de séance en cours. | S |

### 5.4 Modèles (TP)

| ID | Exigence | Prio |
|---|---|---|
| TP-01 | Créer un modèle : nom, exercices ordonnés (glisser-déposer, comme WO-15), séries prévues (kg, reps ou durée, **temps de repos**), toutes facultatives. L'éditeur a la présentation de la séance, sans « Précédent » ni case ✓. Il faut un nom et au moins un exercice ; chaque exercice garde au moins une série. Les modifications ne sont enregistrées qu'avec « Enregistrer » ; quitter avant demande confirmation. | M |
| TP-02 | L'onglet Séance liste les modèles. Chaque carte affiche le nom, un aperçu des exercices, un par ligne (« 3 × Développé couché », « 4 × Squat »…) et la date de dernière utilisation (« Hier », « Il y a 3 jours », « Jamais utilisé »). | M |
| TP-03 | Modifier, renommer ou supprimer un modèle (avec confirmation), depuis le menu ⋯ de sa carte. Supprimer un modèle ne touche pas aux séances passées. | M |
| TP-04 | Dupliquer un modèle (« Push (copie) », en fin de liste). | S |
| TP-05 | **Démarrer une séance depuis un modèle** : toucher la carte ouvre un aperçu avec « Démarrer la séance » (WO-02 s'applique). La séance reprend le nom, les exercices et les séries (nombre, temps de repos) du modèle. Les kg/reps du modèle deviennent les placeholders (RG-11) ; ils sont copiés dans la séance, que modifier le modèle ensuite ne change pas. | M |
| ~~TP-06~~ | ~~Créer un modèle à partir d'une séance terminée.~~ *Supprimée (D14) : toute séance vient d'un modèle.* | — |
| TP-07 | Quand une séance issue d'un modèle diffère de ce modèle (exercices, ordre, nombre de séries, valeurs réalisées ou temps de repos), le résumé affiche « La séance diffère du modèle » avec un bouton « Mettre à jour le modèle ». Le modèle prend alors les séries validées de la séance. Sans action, il ne change pas. | S |
| TP-08 | Réordonner les modèles : appui long sur une carte (ou ⋯ → « Réorganiser »), les modèles se réduisent à une ligne, on les fait glisser par la poignée ≡, puis « OK » (même geste que WO-15). | C |

### 5.5 Réglages (ST)

| ID | Exigence | Prio |
|---|---|---|
| ST-01 | Régler le temps de repos global par défaut (2:00 au départ, « Sans repos » possible). Il vaut pour les exercices sans temps de repos propre (RG-09). | M |
| ST-02 | Activer ou désactiver le son et la vibration de fin de repos (deux interrupteurs, activés au départ). Le changement vaut à partir du repos suivant. | M |
| ST-03 | Thème clair, sombre ou selon le système (au départ). | S |
| ST-04 | Garder l'écran allumé tant qu'une séance est en cours (désactivé au départ). | C |
| ST-05 | **Objectif calorique quotidien** (NU-05) : une valeur fixe réglée par l'utilisateur. | M |

### 5.6 Onglet Stats (SA)

| ID | Exigence | Prio |
|---|---|---|
| SA-01 | Un onglet **Stats**, entre Exercices et Réglages, avec trois sous-onglets : « Séances », « Muscles » et « Corps ». | M |
| SA-02 | **Séances par semaine** : un diagramme en barres, une barre par semaine (du lundi au dimanche), qui empile un bloc de même hauteur par séance terminée. Chaque bloc prend la couleur du modèle de la séance (RG-16), avec une légende. Les 12 dernières semaines sont visibles, la semaine en cours à droite ; on glisse vers la gauche pour voir les plus anciennes. | M |
| SA-03 | Sous le diagramme, les séances de la semaine sélectionnée (la semaine en cours au départ ; toucher une barre en sélectionne une autre) : nom, jour, durée. Toucher une séance ouvre son résumé (WO-18) en lecture seule : flèche de retour, sans bouton « OK » ni proposition de mise à jour du modèle. Un appui long sur une séance permet de la supprimer (WO-23). | S |
| SA-04 | **Carte des muscles** : deux silhouettes (face et dos) dont chaque muscle est coloré selon ses séries de la semaine affichée (RG-17), avec un repère propre à chaque muscle plutôt qu'un maximum relatif (RG-23) : gris (pas travaillé), puis 3 couleurs franches sans dégradé (bleu : bas, vert : optimal, orange : élevé — l'orange plutôt qu'un rouge, un volume élevé n'étant pas forcément un problème). **Une semaine à la fois, du lundi au dimanche** : glisser sur les silhouettes change de semaine (vers la droite pour reculer, vers la gauche pour avancer, jamais de semaine future), avec un raccourci pour revenir à la semaine en cours. Légende : un point de chaque couleur, avec son mot (Bas / Optimal / Élevé). | M |
| SA-05 | Sous les silhouettes, les groupes musculaires travaillés sur la semaine, du plus au moins travaillé : nom, nombre de séries (RG-17), puis une échelle des 3 zones (RG-23) avec les 2 seuils chiffrés et un repère à la position du muscle. Toucher un muscle sur une silhouette met sa ligne en avant. Semaine sans aucune série validée : la carte reste affichée, tout en gris, avec un message sous la liste. | S |
| SA-06 | **Nouvelle mesure** : « + Mesure » ouvre un formulaire daté du jour (date modifiable) : poids (kg), masse grasse (%), masse musculaire (kg) et tours en cm (cou, poitrine, bras, avant-bras, taille, hanches, fesses, cuisse, mollet). Tous les champs sont facultatifs, mais il faut au moins une valeur (RG-22). Chaque champ affiche en grisé sa dernière valeur, qui n'est **pas** enregistrée si on n'y touche pas. | M |
| SA-07 | **Sous-onglet « Corps »** : la courbe du poids avec sa moyenne lissée (RG-20) et sa période (1 mois, 3 mois au départ, 1 an), la dernière valeur en gros et son écart (RG-21) ; la masse grasse et la masse musculaire (dernière valeur et écart) ; puis les tours, écrits autour de la silhouette neutre de la carte des muscles (D26), chacun avec sa valeur et son écart. Seules les mesures déjà saisies apparaissent ; sans aucune mesure, un message invite à en ajouter. | M |

### 5.7 Nutrition (NU)

| ID | Exigence | Prio |
|---|---|---|
| NU-01 | Un onglet **Nutrition**, au même niveau que Séance, Exercices, Stats et Réglages (D46). | M |
| NU-02 | **Bibliothèque d'aliments** personnelle (comme la bibliothèque d'exercices, EX) : nom, calories, protéines, glucides et lipides, pour une portion de référence propre à l'aliment (libellé libre, ex. « 100 g », « 1 œuf », « 1 part »). Créer, modifier, supprimer un aliment. | M |
| NU-03 | **Journal du jour** : ajouter un repas en choisissant un aliment de la bibliothèque et une quantité (multiplicateur de sa portion de référence), modifier ou supprimer un repas du jour. Navigation entre jours (comme le résumé des séances passées). | M |
| NU-04 | **Total du jour** : calories, protéines, glucides et lipides, somme des repas du journal de ce jour. | M |
| NU-05 | **Objectif calorique quotidien** (ST-05), une valeur fixe réglée par l'utilisateur dans Réglages. | M |
| NU-06 | **Bilan du jour** : calories consommées (NU-04) moins calories actives brûlées (réutilise l'onglet Activité, D36), comparé à l'objectif (NU-05). | M |
| NU-07 | **Scanner un code-barre** (depuis la création d'un aliment) : ouvre la caméra, décode le code, interroge OpenFoodFacts (D47). Trouvé → pré-remplit le formulaire (nom, calories, macros pour 100 g, portion de référence « 100 g »), code-barre enregistré sur l'aliment créé. Échec (pas de réseau, ou code inconnu d'OpenFoodFacts) → message d'erreur, retour au formulaire vide. | S |
| NU-08 | **Code-barre déjà connu** : scanner le code-barre d'un aliment déjà créé (NU-07) le retrouve directement dans la bibliothèque, sans nouvelle requête à OpenFoodFacts. | S |

## 6. Règles de gestion

| ID | Règle |
|---|---|
| RG-01 | **Volume** = Σ (kg × reps) des séries **validées**, toujours calculé en kg. Les exercices « reps seules » et « durée » ne comptent pas. |
| RG-02 | **Numérotation** : les séries d'un exercice sont numérotées 1, 2, 3… dans l'ordre. |
| RG-03 | **Correspondance « Précédent »** : la k-ième série d'un exercice (tous types confondus, dans l'ordre) correspond à la k-ième série du même exercice dans la séance de référence (RG-04). |
| RG-04 | **Séance de référence** d'un exercice : la séance terminée et non supprimée la plus récente (par date de début) qui contient au moins une série validée de cet exercice. La séance en cours est exclue. |
| RG-05 | **Nom d'une séance** = nom du modèle dont elle démarre. *(Le nom selon l'heure, « Séance du soir »…, a disparu avec la séance vide, D14.)* |
| RG-06 | **Bornes de saisie** : poids de 0 à 1 000 kg, au centième près. Reps : entier de 0 à 999. Durée : de 0 s à 23:59:59. Temps de repos : de 0 s à 10:00, par pas de 5 s. |
| RG-07 | **Durée de séance** = heure de fin − heure de début. |
| RG-08 | Une séance terminée contient au moins une série validée. |
| RG-09 | **Temps de repos effectif d'une série** = sa valeur propre si elle est définie, sinon le temps par défaut de l'exercice en bibliothèque, sinon le réglage global. |
| RG-10 | Les suppressions sont « douces » en base (marquées, pas effacées) pour préparer la sync. L'utilisateur ne voit pas la différence. Exception : une séance abandonnée est effacée pour de bon. |
| RG-11 | **Placeholder d'un champ**, champ par champ = valeur prévue dans le modèle si elle existe, sinon valeur « Précédent », sinon rien. |
| RG-12 | Une série ajoutée reprend le temps de repos propre de la série au-dessus. S'il n'y en a pas, elle n'a pas de valeur propre et RG-09 s'applique. |
| RG-13 | **Meilleure série** d'une séance (en cas d'égalité, la première) : poids + reps → le 1RM estimé le plus élevé (formule d'Epley : kg × (1 + reps / 30), ce qui permet de comparer 100 kg × 5 et 90 kg × 10) ; reps seules → le plus de reps ; durée → la plus longue. |
| RG-14 | **Unités** : les poids sont toujours enregistrés en kg. Ils sont saisis et affichés dans l'unité de l'exercice (1 lb = 0,45359237 kg), avec la virgule française et au plus 2 décimales. |
| RG-15 | Dans l'éditeur de modèle, une série ajoutée est la copie de celle du dessus (valeurs prévues et temps de repos). |
| RG-16 | **Couleur d'une séance** (SA-02) : celle de son modèle, prise dans une palette de 8 couleurs selon l'ordre des modèles (1er modèle → 1re couleur…, puis la palette recommence). Les modèles supprimés viennent après les modèles actifs. Réordonner les modèles change donc leurs couleurs. Une séance sans modèle (créée avant D14) est grise, « Autres » dans la légende. La légende donne le nom actuel du modèle. |
| RG-17 | **Séries par muscle** (SA-04, SA-05) : chaque série validée d'une séance terminée compte, pour chaque muscle de l'exercice, son implication (D76) : 1 à 100 %, ¾ à 75 %, ½ à 50 %, ¼ à 25 %. Sur les silhouettes, « Épaules » colore les deltoïdes (face et dos, un seul groupe) ; « Corps entier », « Cardio » et « Autre » n'apparaissent que dans la liste. |
| RG-18 | **Records par nombre de reps** (EX-14) : pour chaque nombre de reps N, le meilleur poids soulevé en exactement N reps (séries à 0 kg ou 0 rep ignorées). La ligne ne s'affiche que si ce poids dépasse celui de toutes les lignes à plus de reps : 100 kg × 5 rend inutile « 95 kg × 3 ». Date = la première fois que ce record a été atteint. |
| RG-19 | **Fréquence moyenne** (EX-15) = nombre de séances ÷ nombre de semaines entre la première séance et aujourd'hui (au moins 1), arrondi à une décimale. |
| RG-20 | **Moyenne lissée du poids** (SA-07) : pour chaque pesée, la moyenne des pesées des 7 derniers jours, celle-ci comprise. Elle gomme les variations d'un jour à l'autre (eau, repas). |
| RG-21 | **Écart d'une mesure** (▲ / ▼ / =) = dernière valeur − valeur de référence. Poids, masse grasse et masse musculaire : la référence est la dernière mesure datée d'il y a au moins 30 jours (« en 30 jours ») ; s'il n'y en a pas, la première mesure (« depuis le 12 sept. »). Tours : la première mesure. Pas d'écart avec une seule mesure. |
| RG-22 | **Bornes des mesures** : poids et masse musculaire de 1 à 500 kg, masse grasse de 1 à 100 %, tours de 1 à 300 cm, au centième près. Une mesure a au plus une valeur par jour et par type : en saisir une autre le même jour la remplace. |
| RG-23 | **Repère par muscle** (SA-04, SA-05, D22) : un nombre de séries par semaine bas et un haut, propres à chaque muscle (ex. pectoraux 6 et 20, épaules 6 et 26), plutôt qu'un maximum relatif entre muscles. En dessous du repère bas : insuffisant. Entre les deux : correct à optimal. Au-delà (jusqu'à une fois et demie le repère haut, où la couleur est plafonnée) : volume élevé. Popularisés par le Dr Mike Israetel (Renaissance Periodization) à partir des méta-analyses de Schoenfeld sur le volume d'entraînement : des repères de coach, pas une mesure exacte, ajustables dans `muscleVolumeLandmarks`. |

## 7. Exigences non fonctionnelles (NF)

| ID | Catégorie | Exigence |
|---|---|---|
| NF-01 | Hors-ligne | Toutes les fonctionnalités marchent sans réseau. L'app ne fait aucun appel réseau. |
| NF-02 | Durabilité | Chaque action est écrite en base immédiatement. Aucune perte de données si l'app est tuée. |
| NF-03 | Réactivité | Valider une série ou saisir une valeur donne un retour visuel en moins de 100 ms. Démarrage à froid en moins de 2 s sur un téléphone milieu de gamme. |
| NF-04 | Ergonomie | Utilisable d'une main. Cibles tactiles ≥ 48 dp. Valider une série déjà remplie tient en 1 tap. |
| NF-05 | Lisibilité | Mode sombre soigné (usage en salle), contrastes conformes WCAG AA. |
| NF-06 | Compatibilité | Android 8.0 (API 26) minimum. iOS hors périmètre. |
| NF-07 | Évolutivité | Identifiants UUID, horodatages de création et de modification, suppressions douces, pour une sync cloud en v2. |
| NF-08 | Migrations | Schéma de base versionné. Chaque mise à jour de l'app migre les données sans perte. |
| NF-09 | Qualité | Règles métier couvertes par des tests unitaires, parcours « séance complète » couvert par un test widget, `flutter analyze` sans avertissement. |
| NF-10 | Vie privée | L'app n'envoie aucune donnée. Seule la sauvegarde automatique d'Android (sur le compte Google de l'utilisateur) peut copier la base. |

## 8. Roadmap après le MVP

- **Historique :** liste des séances, détail, modification, suppression, refaire une séance
- **Données :** export/import JSON, export CSV
- **Fiche exercice :** vraies images ou vidéos des mouvements ; badge « PR » pendant la séance *(courbes et records : faits, EX-12 à EX-15)*
- **Statistiques :** volume par semaine, records récents, exercices les plus faits, durée moyenne des séances *(séances par semaine, carte des muscles : faits, SA)*
- **Mesures corporelles :** photos de progression *(poids, masse grasse, masse musculaire, tours : faits, SA-06, SA-07 ; SA-08 retiré, D45)*
- **Séance :** supersets et circuits, calculateur de disques, séries d'échauffement suggérées
- **Types de suivi :** lest/assistance (± kg), distance + durée (cardio)
- **Organisation :** dossiers de modèles, programmes sur plusieurs semaines
- **Bibliothèque :** enrichir la liste d'exercices intégrés
- **Cloud :** comptes et synchronisation multi-appareils (ex. Supabase)
- **Plateformes et intégrations :** widget d'écran d'accueil *(iOS : ébauche en place, jamais testée en vrai sans Mac ; Health Connect/Apple Santé : faits, D36)*
- **Nutrition :** historique/tendance du bilan calorique sur plusieurs jours *(bibliothèque d'aliments, journal, objectif, bilan du jour : D46, NU-01 à NU-06)*

## 9. Décisions

| # | Question | Décision (2026-09-26) |
|---|---|---|
| D1 | Plateforme | Flutter, Android uniquement |
| D2 | Stockage | Local d'abord (SQLite), sync cloud possible en v2 |
| D3 | Périmètre MVP | Séance + modèles + minuteur de repos. Historique et export repoussés en v2 |
| D4 | Temps de repos | Défini par série, affiché sur une ligne sous chaque série, sans bouton −15 s / +15 s / Passer |
| D5 | Bibliothèque initiale | 10 exercices de base (§5.1) |
| D6 | Niveau du développeur | Débutant en Flutter → concepts expliqués au fil des jalons |
| D7 | Navigation | go_router, appris dès le début (très utilisé dans les projets pros) |
| D8 | Fiche exercice | Ajoutée au MVP (EX-07 à EX-10) : onglets « À propos » et « Historique », pour tous les exercices |
| D9 | Catégorie | « Catégorie » = équipement (comme dans Strong) |
| D10 | Unités | Choix kg / lb **par exercice** (kg par défaut), pas de réglage global. Les lb entrent donc dans le MVP |
| D11 | Idées retenues | Ouvrir la fiche pendant une séance (WO-22), meilleure série ★ (RG-13), onglets Records et Graphique en v2 |
| D12 | Types de série | **Retirés** (échauffement, drop set, échec : WO-12 supprimée). Toutes les séries sont « normales ». La colonne `set_type` reste en base avec la valeur `normal`, ce qui évite une migration et permet de les réintroduire un jour |
| D13 | Modèles | Séries avec kg/reps prévus (comme Strong), copiés dans la séance au démarrage. Toucher une carte ouvre un aperçu avec « Démarrer » (pas de démarrage en 1 tap). La mise à jour du modèle se propose dans le résumé, sans fenêtre supplémentaire |
| D14 | Après les premiers essais du M5 | **Plus de séance vide** : toute séance démarre d'un modèle (WO-01), d'où la suppression de TP-06 et du nom selon l'heure (RG-05). Le **sélecteur d'exercices est l'onglet Exercices** en mode sélection, pour que les deux évoluent ensemble (WO-04). Réordonner les exercices par **glisser-déposer après réduction**, comme Strong (WO-15, TP-01). Carte de modèle : un exercice par ligne (TP-02) |
| D15 | M6 | La **note est attachée à l'exercice**, où qu'on la saisisse, et non plus à la séance (EX-11). La séance réduite remplace la carte « Séance en cours » de l'onglet Séance. Écran allumé désactivé au départ. **Pas d'APK release** pour l'instant : d'autres fonctionnalités passent avant |
| D16 | Dernières idées du MVP | **Pas de note de séance** (WO-16 abandonnée, pas de note de modèle non plus) : la note d'exercice suffit. Faits : réordonner les modèles (TP-08), repos enregistré comme défaut de l'exercice (RT-09), notification qui ouvre la séance (RT-10). APK release toujours reporté |
| D17 | Onglet Stats (M8) | Un onglet **Stats** entre Exercices et Réglages, en trois sous-onglets : **Séances** (une barre par semaine, un bloc par séance coloré selon son modèle), **Muscles** (silhouettes face/dos colorées selon les séries, muscles secondaires comptés pour ½, d'où leur ajout aux exercices) et **Corps** (poids, masse grasse, masse musculaire, tours ; courbe du poids, voir D26 pour la présentation des tours). La fiche exercice gagne un onglet **Statistiques** : courbes, records, records par nombre de reps, fréquence. Pas de calendrier, d'objectif hebdomadaire ni de photos |
| D18 | Après le premier essai du M8a | On peut **supprimer une séance terminée** (WO-23) : appui long sur la séance dans l'onglet Stats → menu → « Supprimer la séance », avec « Annuler » dans le message plutôt qu'une confirmation. Le message se referme tout seul après 3 s (son fond se remplit d'une teinte plus claire pour le montrer) ; passé ce délai, la séance n'est plus récupérable dans l'app. La suppression douce (RG-10) ne sert qu'à préparer une future synchronisation |
| D19 | Après le premier essai du M8b | La silhouette dessinée à la main a été jugée moche : elle est remplacée par de vrais tracés anatomiques, repris d'un projet open source (licence MIT) plutôt que dessinés par Claude |
| D20 | Après le premier essai du M8b | Les groupes musculaires de la carte étaient trop globaux : **« Dos » devient Trapèzes / Dorsaux / Lombaires, « Abdos » gagne Obliques, « Quadriceps » gagne Adducteurs** (migration v5 → v6). Rowing et Pull-Up passent en Dorsaux, Soulevé de terre en Lombaires. « Épaules » reste un seul groupe |
| D21 | Pour essayer la carte des muscles | **Bibliothèque élargie à 83 exercices** (migration v6 → v7) : 73 exercices de plus, pour qu'aucun groupe musculaire n'en manque. Les noms restent ceux utilisés en salle (ex. « Hip thrust », pas une traduction) |
| D22 | Après le premier essai avec 83 exercices | **Noms d'exercices en anglais** (migration v7 → v8, ex. « Hip Thrust (Barbell) ») : c'est ce que tout le monde utilise en salle. **Carte des muscles** : un repère par muscle plutôt qu'un maximum relatif (RG-23), pour qu'une seule série ne colore pas un muscle en rouge vif. **Une semaine à la fois** (lundi à dimanche), navigable, pour vérifier semaine par semaine si chaque muscle a été assez travaillé, plutôt que 7 j / 30 j / 3 mois / 1 an / tout |
| D23 | Idem | **Barre de défilement** toujours visible sur la liste d'exercices (83, c'est long) pour voir où on en est |
| D24 | Après le premier essai du M8b | **Navigation par glissement** sur la silhouette (au lieu de flèches), qui suit le doigt dès le début du geste. **Couleurs à 3 zones franches, sans dégradé** (bleu = bas, vert = optimal, orange = élevé — pas de rouge, qui suggérerait un problème) : un dégradé continu essayé d'abord, jugé moins lisible d'un coup d'œil. Sous chaque muscle, une échelle (seuils bas/haut chiffrés, repère à la position du muscle) plutôt qu'une simple barre proportionnelle |
| D25 | Pendant le M8c | **Une série ajoutée sans équivalent la dernière fois** (WO-10) reprend le préremplissage de la série d'avant dans la séance en cours, en chaîne, plutôt que de rester vide. **Terminer une séance sans rien de validé mais avec une série remplie** propose désormais d'abandonner (au lieu de rien) |
| D26 | M8c | **Carte du corps** : le poids, la masse grasse et la masse musculaire en lignes (nom, valeur, écart), plus simples à lire qu'une silhouette pour des chiffres seuls. Les tours, eux, reprennent la silhouette de la carte des muscles (D19), neutre et annotée : chaque étiquette est placée à la hauteur du tracé du muscle correspondant (`boundsOf`), pas devinée à la main |
| D27 | Après le premier essai du M8c | **Tours de fesses et d'avant-bras** en plus (migration v9 → v10). Sans tracé dédié en vue de face pour les fesses (au dos), l'étiquette se place entre les hanches et le haut des cuisses |
| D28 | Hors jalon, sur demande | **Chest Dip et Tricep Dip passent en « poids + reps »** (migration v10 → v11) : poids du corps, mais une ceinture de lest permet d'ajouter une charge, comme pour les tractions lestées. Les autres exercices au poids du corps (Pull-Up compris) restent en reps seules : pas de règle générale, juste ces deux-là pour l'instant |
| D29 | Hors jalon, sur demande | **Trapèzes scindés en haut et milieu/bas** (migration v11 → v12) : la silhouette n'a qu'un seul tracé par côté pour tout le trapèze, découpé en deux zones par un simple recadrage géométrique (pas de nouveau dessin) |
| D30 | Hors jalon, sur demande | **Bibliothèque élargie à 528 exercices** (445 de plus, migration v12 → v13) à partir du jeu de données ouvert RepDB, avec illustration par exercice. Remplace les photos wger (style incohérent d'un exercice à l'autre, cadrage parfois mauvais) : RepDB propose un style plat unique, un seul personnage, pour toute la bibliothèque. Licence gratuite en usage commercial avec attribution (affichée dans Réglages), pas de retouche lourde des images |
| D31 | Hors jalon, sur demande | **Carte du corps (onglet Corps)** : les tours passent avant le graphique (plus qu'après, D26), silhouette agrandie, tactile directement sur le dessin pour les tours qui ont un tracé musculaire dédié (poitrine, bras, avant-bras, taille, cuisse, mollet — cou/hanches/fesses restent seulement sur l'étiquette, faute de tracé). Toucher une zone (dessin ou étiquette) affiche son historique dans un graphique unique en bas de page (plus qu'un graphique fixe pour le poids) ; toucher ce graphique ouvre toujours sa page complète (SA-08) |
| D32 | Hors jalon, sur demande | **Réglages n'est plus un 4e onglet du bas** : une icône (sans texte) en haut à droite de Séance, Exercices et Stats y mène aussi vite, tout en gardant 3 onglets en bas |
| D33 | Hors jalon, sur demande | **Corps toujours complet, même sans donnée** : les 9 tours (onglet Corps) et les 16 muscles (onglet Muscles) restent tous affichés, avec la silhouette, même sans aucune mesure ou série encore saisie (valeur manquante en gris, pas de suppression de la ligne ou de tout l'écran) — pour montrer d'emblée ce qu'on peut suivre plutôt qu'un écran vide |
| D34 | Hors jalon, sur demande | **Toucher un champ poids/reps/durée sélectionne tout son texte** : les champs sont centrés, donc un appui au milieu plaçait le curseur au milieu du nombre et la saisie suivante s'y insérait plutôt que de remplacer — signalé comme gênant à l'usage. **Faire disparaître le clavier** : toucher en dehors d'un champ (n'importe où dans l'app), ou glisser sur la liste de la séance ou de l'éditeur de modèle — en plus du bouton déjà là |
| D35 | Hors jalon, sur demande | **Courbe de la fiche exercice (poids + reps) : reps max/totales en plus** des choix déjà là (1RM estimé, poids max, volume), comme pour les exercices à reps seules — un exercice au poids du corps garde ainsi sa progression en reps visible sans changer d'onglet |
| D36 | Hors jalon, sur demande | **Onglet « Activité »** : pas, distance, calories actives et sommeil, lus sur le téléphone (Health Connect sur Android, Apple Santé sur iOS, montre Xiaomi/Zepp Life en amont) via le paquet `health`, pas saisis à la main comme le reste de l'app. Contrôler l'app depuis la montre est écarté (bracelet Xiaomi classique, pas de Wear OS). Un seul écran d'autorisation bloque tout, à la différence de Corps/Muscles (D33) : sans elle il n'y a vraiment rien à montrer. Développé sans Mac ni iPhone : le code et la config Android sont vérifiés (tests, compilation), la config iOS (Info.plist, `Runner.entitlements`) est préparée mais pas la capacité Xcode elle-même, à finaliser sur Mac |
| D37 | Après le premier essai du D36 | **Activité rejoint les sous-onglets de Stats** (Séances/Muscles/Corps/Activité) plutôt que de rester un 5ᵉ onglet du bas : plus cohérent avec le reste des statistiques, et un onglet de moins dans la barre de navigation |
| D38 | Hors jalon, sur demande | **Filtres d'exercices fusionnés et à choix multiples** : un seul bouton « Filtres » (au lieu d'un par catégorie) ouvre une feuille avec groupe musculaire et équipement l'un sous l'autre, chacun en puces à cocher — plusieurs valeurs à la fois par catégorie, comme l'app Strong, plutôt qu'une seule avant |
| D39 | Signalé lent par l'utilisateur, mesuré (`adb shell am start -W`) | **Démarrage : plus d'attente du thème avant le premier affichage.** `main()` lisait le thème choisi (ST-03) avant `runApp`, pour éviter un bref flash en clair avant de passer en sombre — sur le téléphone de test, cette lecture ne se termine jamais à temps (testé jusqu'à 10 s d'attente, toujours bloquée), un coût garanti (avant : jusqu'à 1 s à chaque lancement) pour un bénéfice qui n'arrive jamais. Démarrage mesuré : ~2,3-2,6 s → ~1,4 s (version « profile », proche de ce qu'aurait l'app publiée) |
| D40 | Signalé gênant par l'utilisateur | **Le graphique de l'onglet Corps n'ouvre plus la page de la mesure en le touchant** (c'était le cas depuis D31). Masse grasse et masse musculaire (en liste, pas en graphique) restent tapotables, elles |
| D41 | Après discussion sur D40/le lissage (RG-20) | **Choix lissé/brut pour la courbe du poids** : un bouton à 2 positions au-dessus de sa courbe (lissé sur 7 jours par défaut, comme avant). Signalé après confusion sur un point du graphique qui ne correspondait pas à la dernière pesée affichée au-dessus — en fait la moyenne des 7 derniers jours, pas la dernière valeur seule. Les tours et les autres mesures ne sont jamais lissés (RG-20), donc pas de ce choix pour eux |
| D42 | Suite à D40 (clic sur le graphique retiré) | **Le poids reçoit sa propre ligne** (comme masse grasse et masse musculaire), juste sous la silhouette : seul moyen restant d'ouvrir sa page (modifier/supprimer une pesée précise) depuis que le graphique ne le permet plus (D40). Au passage, corrigé : une référence longue (« depuis le 1 sept. ») dans l'écart (RG-21) pouvait faire planter l'affichage d'une de ces lignes (largeur de la colonne de droite non bornée) |
| D43 | Après le premier essai de D42, revu plus simple | **La ligne du poids devient juste son chiffre, centré** (plus de nom « Poids » ni d'écart à côté, à la différence de masse grasse et masse musculaire) — reste tapotable, toujours pour ouvrir sa page |
| D44 | Signalé gênant par l'utilisateur, suite à D43 | **Toucher le chiffre du poids sélectionne le poids pour le graphique commun** (comme un tour sur la silhouette, D31), au lieu d'ouvrir la page du poids — ouvrir une page redonnait justement l'impression du graphique cliquable retiré en D40 |
| D45 | Demandé explicitement par l'utilisateur | **Plus de page séparée par mesure (SA-08 retiré)** : masse grasse et masse musculaire sélectionnent désormais aussi le champ pour le graphique commun en les touchant (comme le poids, D44, et les tours, D31), au lieu d'ouvrir `MeasurementDetailScreen` — supprimé, avec sa route et les méthodes de modification/suppression d'une valeur précise (`BodyRepository.updateValue`/`clearValue`) qui ne servaient qu'à lui. Plus aucun moyen de corriger ou supprimer une mesure d'un jour passé dans l'app, en échange d'un onglet Corps plus simple |
| D46 | Demandé explicitement par l'utilisateur | **Nutrition (NU-01 à NU-06)** : bilan calorique (consommé − brûlé), pas juste les calories actives déjà lues dans l'onglet Activité (D36). Saisie via une **bibliothèque d'aliments personnelle** (pas de recherche en ligne, l'app étant 100 % hors-ligne) plutôt qu'une base externe, chaque aliment ayant sa propre portion de référence (libellé libre, ex. « 100 g » ou « 1 œuf », pas toujours 100 g — plus flexible pour les aliments comptés à l'unité). Calories **et** les 3 macros (protéines, glucides, lipides) suivis, pas seulement les calories. Objectif calorique **fixe**, réglé à la main (ST-05), pas calculé automatiquement. **Nouvel onglet dédié** plutôt qu'un sous-onglet de Stats ou d'Activité — à l'inverse du choix fait pour Activité (D37, un onglet de moins), la nutrition est jugée assez distincte (bibliothèque + journal, pas juste une courbe) pour justifier le sien. Historique/tendance du bilan sur plusieurs jours reporté à plus tard (roadmap, §8), ce premier jalon se limitant au bilan du jour |
| D47 | Demandé explicitement par l'utilisateur | **Scan de code-barre pour un aliment (NU-07, NU-08)**, en interrogeant **OpenFoodFacts** en ligne — première **exception** à la contrainte « 100 % hors-ligne » (§2) du projet. Choisi plutôt que de rester 100 % hors-ligne (biblothèque perso uniquement, pas de code-barre reconnu automatiquement) pour éviter la ressaisie manuelle des infos nutritionnelles d'un produit du commerce. En cas d'échec (pas de réseau, code inconnu), juste un message d'erreur — pas de repli automatique vers un formulaire pré-rempli, l'utilisateur recrée l'aliment à la main si besoin. Un aliment déjà créé via un scan retrouve son code-barre directement, sans nouvel appel réseau |
| D52 | Demandé explicitement par l'utilisateur | **Lecture d'étiquette nutritionnelle par photo, via Gemini (Google)**, deuxième exception à la contrainte « 100 % hors-ligne » (§2) : la photo et une clé API Gemini (réglée à la main dans Réglages, avec tutoriel et lien vers aistudio.google.com) sont envoyées à `gemini-3.8-flash`, qui renvoie directement les valeurs nutritionnelles en JSON structuré (`responseSchema`), plutôt que de tenter un OCR + une analyse du texte en local. En cas d'échec, le message affiché reprend la raison exacte renvoyée par Gemini (réseau, clé invalide, étiquette illisible…), pas un message générique |
| D53 | Demandé explicitement par l'utilisateur | **Bibliothèque de ~3000 aliments génériques intégrés**, importés de la table **Ciqual 2020** (ANSES, licence ouverte, créditée dans Réglages comme RepDB, D30) plutôt que d'OpenFoodFacts (orienté produits de marque avec code-barre, pas aliments génériques) (colonne `is_built_in`, migration v14 → v15) |
| D54 | Demandé explicitement par l'utilisateur | **« Aliments » affiche tout, pas seulement les siens** (retour sur la 2ᵉ moitié de D53) — avec ou sans recherche, les aliments de l'utilisateur et ceux de Ciqual se mélangent, triés par nom. **Doublons de granularité Ciqual retirés** (ex. 24 découpes d'agneau ramenées à 2 : cru/cuit) : par sous-groupe Ciqual, seul l'« aliment moyen » le plus générique est gardé quand il existe, le reste n'a pas de doublon à retirer (migration v15 → v16, ~1340 aliments intégrés restants sur ~3079) |
| D55 | Demandé explicitement par l'utilisateur | **Page dédiée à un repas** : toucher le nom d'un repas (Petit-déjeuner, Déjeuner…) dans le journal ouvre une page avec son résumé (même carte que l'onglet Nutrition : anneau, macros) et la liste de ses seuls aliments. Le repli/dépli de la liste d'aliments dans le journal (D48), qui se faisait en touchant le repas, passe donc à une flèche dédiée à côté du bouton « + » |
| D56 | Demandé explicitement par l'utilisateur | **Photo perso pour un exercice créé (EX-04, EX-05)**, à la place de l'image générique : prise à la création ou depuis le formulaire de modification, enregistrée comme fichier sur l'appareil (`exercises.photo_path`, migration v16 → v17), affichée dans la liste et la fiche. Réservée aux exercices perso, comme leur modification |
| D57 | Demandé explicitement par l'utilisateur | **Remplacer un exercice (WO-21)** : dans le menu « ⋮ » d'un exercice, aussi bien dans une séance en cours que dans l'éditeur de modèle (même en modifiant un modèle sans démarrer de séance), « Remplacer l'exercice » ouvre le même sélecteur que « Ajouter des exercices » ; l'exercice choisi prend sa place, ses séries déjà saisies restées telles quelles (seul l'exercice change) ; si plusieurs sont choisis, ils prennent tous la place de l'ancien (un seul garde ses séries, les autres en partent d'une vide, comme un ajout normal), plutôt que d'être ajoutés à la fin. **Nombre de fois fait, à droite de chaque exercice** (EX-02), dans l'onglet Exercices et le sélecteur : séances terminées, non supprimées, avec au moins une série validée ; rien n'est affiché pour un exercice jamais fait, plutôt qu'un zéro. Dans le sélecteur, ce chiffre remplace la case à cocher ; la sélection se voit par une coche à la place de la photo/illustration et un fond teinté sur la ligne, et c'est désormais tout le tapotement de la ligne qui sélectionne — ouvrir la fiche d'un exercice depuis le sélecteur se fait par un appui long |
| D58 | Demandé explicitement par l'utilisateur | **Graphique de fréquence dans l'onglet Muscles (SA-04)** : sous la silhouette, deux vues choisies par deux boutons côte à côte (ou en balayant horizontalement) — **« Par muscle »** (la liste des muscles de la semaine affichée, comme avant, juste renommée) et **« Fréquence »** (un graphique avec un point par semaine, au moins 12, montrant le nombre de séries du muscle mis en avant cette semaine-là — ½ pour un muscle secondaire, comme la liste — ou le total de toutes les séries si aucun muscle n'est mis en avant) |
| D59 | Signalé par l'utilisateur, en testant D58 | **Couleur d'un muscle corrigée à son repère bas (RG-23)** : à 8 séries de dorsaux (repère bas = 8), la silhouette et la ligne du muscle restaient en bleu (insuffisant) plutôt que de passer en vert (optimal) — `muscleColor` comparait avec `<=` au lieu de `<`, gardant pile le repère dans la zone du dessous. Atteindre un repère (bas ou haut) fait maintenant basculer dans la zone suivante, comme le prévoyait déjà la documentation de `muscleZoneProgress`, pas le code |
| D60 | Demandé explicitement par l'utilisateur | **Sous-onglets de Stats réordonnés** : Muscles passe avant Séances (Corps et Activité inchangés) |
| D61 | Demandé explicitement par l'utilisateur | **Surface sous la courbe du graphique « Fréquence » coloriée par repère (RG-23)** : quand un muscle est mis en avant, la zone sous la courbe se remplit de 3 bandes horizontales (bas/optimal/élevé, mêmes couleurs que la silhouette et la liste des muscles) selon ses propres repères, plutôt qu'une teinte unie ; sans muscle mis en avant (total), pas de remplissage — aucun repère ne vaut pour tous les muscles à la fois |
| D62 | Demandé explicitement par l'utilisateur | **Nutrition (NU-01 à NU-08, D46 à D55) retirée de l'app pour le moment, sans rien supprimer** : plus d'onglet, de routes (`/nutrition/…`, `/scanner-code-barre`), ni de réglages (objectifs, clé API Gemini, crédit Ciqual) — le code reste tel quel (`lib/features/nutrition/`, tables `foods`/`food_entries`, migrations v14 à v16), ses tests aussi, juste ignorés (`@Skip` en tête de fichier, ou `skip:` sur le groupe pour ceux mêlés à d'autres réglages). But : remettre l'onglet et ses routes suffira à la faire réapparaître telle quelle |
| D63 | Demandé explicitement par l'utilisateur | **Version Pro, achat unique à vie (4,99 €), premier modèle économique de l'app** : décidé après une recherche sur le modèle des apps concurrentes (Strong, Hevy, JEFIT, StrongLifts, Fitbod — toutes en freemium + abonnement, avec souvent une option « à vie » en à-côté) ; un achat unique plutôt qu'un abonnement a été choisi parce que l'app reste 100 % locale sans aucun coût serveur à couvrir (contrairement à ces concurrents), donc rien à financer en continu — un abonnement serait aussi bien plus complexe à développer seul. La sauvegarde cloud, elle, viendra plus tard (une fois un premier revenu en poche) et justifiera alors un abonnement, puisqu'elle a un vrai coût récurrent. 4 fonctionnalités verrouillées : modèles perso illimités (3 gratuits), historique des séances au-delà de 8 semaines, tout l'onglet Muscles (silhouette, liste, fréquence), et la photo perso d'un exercice. Achat simulé pour l'instant (réglage local) en attendant un compte Google Play Console pour un vrai achat intégré (Google Play Billing). **Revenu en D65** |
| D64 | Demandé explicitement par l'utilisateur | **App traduisible (anglais, espagnol), pour viser d'autres marchés** : infrastructure mise en place (`lib/l10n/*.arb`, générée par `flutter gen-l10n`), réglage de langue dans Réglages (`AppLanguage`, un `SegmentedButton`, les noms de langue restant dans leur propre langue). Conversion faite d'abord par étapes (l'onglet Séance en premier), puis **« fait tout » : toute l'app traduite** (tous les écrans, enums à libellé affiché, dates — mois/jours/« Semaine du… »/« Il y a 3 jours » — et notification de fin de repos), à deux exceptions volontaires : les noms et instructions des 528 exercices intégrés restent en anglais/français tels qu'ils sont (contenu, pas du code, D22), et l'onglet Nutrition reste en français (retiré de l'app, D62, donc inaccessible) |
| D65 | Demandé explicitement par l'utilisateur | **Version Pro (D63) entièrement revenue en arrière : toute l'app redevient gratuite, sans aucune mention d'une version payante.** Contrairement à Nutrition (D62, désactivée mais gardée), le code du verrou a été supprimé plutôt que désactivé : `lib/core/widgets/pro_lock.dart` (le dialogue de déblocage et l'écran verrouillé), `SettingsRepository.watchIsPro()`/`isProProvider`/`unlockPro()`/`readIsPro()`/`setIsPro()`, la section « Version Pro » des Réglages, la limite de 3 modèles perso, celle de 8 semaines d'historique et le verrou sur la photo perso d'un exercice |
| D66 | Demandé explicitement par l'utilisateur | **Illustrations d'exercice en 3D (en cours)** : pour remplacer les dessins RepDB par des images au style « planche anatomique » (corps gris, muscles travaillés en rouge, matériel visible), rendues avec Blender à partir d'un modèle 3D acheté sur CGTrader (« Muscle Anatomy Rigged Animated – 43 Exercise Highlights », licence Royalty Free : seules les images rendues sont distribuées, jamais le modèle). Essai précédent avec l'atlas libre Z-Anatomy abandonné (corps trop mince, aspect « dissection »). Style retenu par l'utilisateur parmi 3 essais (« version 2 ») : volume musculaire augmenté (formes `Muscle_Bulk` ×3 et `Flex_*` ×2 du modèle), contours arrondis, éclairage rasant ; muscles principaux en rouge, secondaires en orange. Mini-vidéos possibles (WebP animé en boucle, ~500 Ko) pour les 43 exercices animés du pack ; les autres exercices seront posés à partir de l'exercice animé le plus proche. Outils dans `tools/illustrations/` |
| D67 | Demandé explicitement par l'utilisateur | **Chest-Supported Row (Machine) : trapèze milieu/bas ajouté en muscle secondaire** (grand dorsal reste le principal, biceps reste secondaire) : la rétraction des omoplates le fait travailler. Corrigé dans la bibliothèque et dans les bases existantes (migration v18), donc aussi dans la carte des muscles et dans l'illustration 3D, dont les couleurs viennent de la bibliothèque |
| D68 | Demandé explicitement par l'utilisateur | **Close Grip Lat Pulldown et V-Bar Lat Pulldown : mêmes muscles secondaires**, car c'est le même geste (poignée en V, prise neutre) : biceps, épaules (deltoïde arrière) et trapèze milieu/bas (omoplates ramenées) ; le haut des trapèzes est retiré (il ne travaille pas dans un tirage vertical). Corrigé dans la bibliothèque et les bases existantes (migration v19), donc dans la carte des muscles et les illustrations 3D |
| D69 | Demandé explicitement par l'utilisateur | **Familles d'exercices, regroupement à l'affichage** : les variantes d'un exercice (prise ou matériel différents, D74) sont rangées sous une famille (ex. Tricep Pushdown : barre droite, V-bar). L'onglet Exercices et la recherche montrent la famille ; en la touchant on voit ses variantes. Les données ne sont **pas fusionnées** : chaque variante garde son historique, ses records, sa vidéo et sa propre manière de compter (type de suivi). Règle : voir D74. Liste : `docs/FAMILLES.md`, source `tools/families/families.py` |
| D70 | Demandé explicitement par l'utilisateur | **Développé incliné et décliné : familles à part** (pas des variantes de Bench Press) |
| D71 | Demandé explicitement par l'utilisateur | **L'utilisateur peut créer des familles et des variantes** : le bouton + de l'onglet Exercices crée un exercice (seul) ; dans sa fiche, la rangée des variantes se termine par une puce **« + »** qui ouvre « Nouvelle variante », préremplie avec la variante affichée : on saisit son **libellé** (unique dans la famille) et on ajuste le reste. Un exercice seul (même intégré) devient alors une famille à son nom, où il prend pour libellé son matériel. Une variante perso s'appelle « Famille (Libellé) » en interne ; la modifier permet de changer son libellé. La puce « + » n'apparaît pas dans une fiche ouverte depuis une séance ou un modèle (WO-22) |
| D72 | Demandé explicitement par l'utilisateur | **Doublons de la bibliothèque fusionnés** : Preacher Curl → Preacher Curl (Barbell) ; Overhead Tricep Extension → Overhead Tricep Extension (Dumbbell) ; Incline Dumbbell Press → Incline Bench Press (Dumbbell) ; Dumbbell Reverse Fly → Rear Delt Fly (Dumbbell) ; Dumbbell Sumo Squat → Sumo Squat. Les séances déjà enregistrées sur le doublon sont rattachées à l'exercice gardé. On garde toujours le plus ancien (bibliothèque d'origine v7, noms à la Strong) |
| D73 | Demandé explicitement par l'utilisateur | **Exercices à un bras / une jambe : côté gauche et droit distingués** dans la saisie des séries : **une ligne par série, `poids | reps G | reps D`** (même poids des deux côtés). Un exercice a pour cela une case « Un côté à la fois » (formulaire ; cochée pour les exercices intégrés à un bras / une jambe, fentes sur place, pistol…). Les deux côtés sont requis pour valider. Volume et total de reps additionnent les deux côtés ; records, 1RM estimé et meilleure série prennent le meilleur côté. Affichage « 20 kg × 10/9 » (gauche/droite). Le modèle montre les mêmes colonnes que la séance (`poids | G | D`, demandé : « voir ce que je vais voir pendant ma séance ») ; ses valeurs prévues s'affichent en gris de chaque côté en séance |
| D74 | Demandé explicitement par l'utilisateur | **Règle des familles : variante = seules la prise et/ou le matériel changent.** Tout le reste est une famille à part : pause, déficit, un bras / une jambe, position du corps, appui, angle, écartement des pieds, trajectoire. Remplace une première règle « même mouvement = variante », jugée trop floue (elle mettait Curl, Hammer et Preacher Curl ensemble). Précisions de l'utilisateur : Hammer Curl et Reverse Curl (et donc Reverse Wrist Curl) sont des mouvements différents du curl, donc des familles ; Chin-Ups reste une variante de Pull-Up. Close-Grip Bench Press (vise surtout les triceps) est une famille à part (barre, haltères, EZ). Close Grip Push Ups et Diamond Push Ups restent des variantes de Push-Up. |
| D75 | Demandé explicitement par l'utilisateur | **Chaque variante a ses propres muscles et sa propre vidéo** : la vidéo change dès que le matériel et/ou la prise change ; les muscles peuvent changer dès que quelque chose est différent. Pas d'harmonisation forcée dans une famille : on vérifie plutôt que les muscles de chaque exercice sont justes (ex. squat barre et squat haltères : quadriceps en principal dans les deux cas, la bibliothèque avait une erreur) |
| D76 | Demandé explicitement par l'utilisateur | **Muscles pondérés** : au lieu de « principal / secondaires », chaque muscle d'un exercice a un degré d'implication. La fiche d'un exercice montre, sous la vidéo, une section « Muscles » : deux petites silhouettes (face, dos, celles de l'onglet Muscles des statistiques) où chaque muscle est coloré en orange plus ou moins plein selon son implication (gris à 0 %), puis la liste des muscles avec leur pourcentage, le principal en gras ; elle remplace les lignes « Groupe musculaire » et « Muscles secondaires ». Échelle à 5 niveaux : **0 % (non sollicité, pas coloré), 25 % léger, 50 % moyen, 75 % important, 100 % principal**. Statistiques (RG-17) : une série compte pour le poids de chaque muscle. Départ : conversion de l'existant (principal 100 %, secondaires 50 %, autres 0 %), puis poids affinés exercice par exercice (recherche web), en commençant par ceux qui ont une vidéo |
| D77 | Demandé explicitement par l'utilisateur | **Affichage des familles** : l'onglet Exercices montre une seule ligne par famille (ex. « Bench Press », variantes en sous-titre, nombre de fois fait toutes variantes confondues à droite, sans flèche). La toucher ouvre la fiche de sa variante la plus faite (la principale sinon), avec en titre le nom de la famille et, juste dessous, une puce par variante (Barre, Haltères, Barre EZ…) pour passer de l'une à l'autre. Dans le sélecteur (séance, modèle), toucher une famille ouvre une feuille où l'on coche une ou plusieurs variantes. La recherche porte aussi sur le nom de la famille et le libellé de la variante. Un exercice seul a aussi sa rangée (une puce) dans la fiche de l'onglet Exercices : son matériel (« Standard » si « Autre »). Ailleurs (séance, modèles, résumé, notification), une variante se nomme **« Famille · Libellé »** (ex. « Bench Press · Haltères ») ; chaque variante a pour cela un libellé court (`exercises.variant_label`, liste dans `docs/FAMILLES.md`) |
| D78 | Demandé explicitement par l'utilisateur | **Fiches intégrées corrigées quand la vidéo 3D révèle une erreur** : Back Lever se fait ventre vers le sol (la consigne disait « dos vers le sol », qui est le front lever), dorsaux en groupe principal (et non lombaires), épaules, biceps, abdos et fessiers en secondaires ; consignes décrivant l'entrée genoux en boule. Migration v24 (données seulement, exercices perso jamais modifiés). Ball Pike : abdos en principal (pas les obliques), épaules, obliques et quadriceps en secondaires (plus les pectoraux), migration v25. Muscles manquants ajoutés (migration v26) : quadriceps en secondaires pour Front Squat, Dumbbell Split Squat et Reverse Lunge ; abdos en secondaires pour Russian Twist et Bicycle Crunch ; Reverse Grip Lat Pulldown : grand dorsal en principal, biceps en secondaire |
