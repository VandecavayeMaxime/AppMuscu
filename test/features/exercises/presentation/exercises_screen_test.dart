import 'package:app_muscu/features/exercises/data/exercise_repository.dart';
import 'package:app_muscu/features/exercises/domain/exercise_enums.dart';
import 'package:app_muscu/features/exercises/presentation/exercise_media_view.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import '../../../helpers/pump_app.dart';
import '../../../helpers/test_database.dart';

void main() {
  Future<void> openExercisesTab(WidgetTester tester) async {
    await tester.tap(tab('Exercices'));
    await tester.pumpAndSettle();
  }

  Future<void> openNewExerciseForm(WidgetTester tester) async {
    await openExercisesTab(tester);
    await tester.tap(find.byTooltip('Nouvel exercice'));
    await tester.pumpAndSettle();
  }

  /// Ouvre la liste déroulante [label] et choisit [choice].
  Future<void> choose(WidgetTester tester, String label, String choice) async {
    // `warnIfMissed: false` : une fois une valeur choisie, le libellé se
    // réduit en petit label flottant, en dehors de sa zone tactile réelle
    // (le `InputDecorator` autour reste bien touché, lui).
    await tester.tap(find.text(label), warnIfMissed: false);
    await tester.pumpAndSettle();
    await tester.tap(find.text(choice).last);
    await tester.pumpAndSettle();
  }

  Finder nameField() => find.widgetWithText(TextFormField, 'Nom');

  group('liste (EX-02, EX-03)', () {
    testApp('affiche les 523 exercices de base par ordre alphabétique', (
      tester,
    ) async {
      await openExercisesTab(tester);

      // La bibliothèque est grande : seul le début de la liste est construit
      // (liste paresseuse), d'où des vérifications sur les tout premiers.
      expect(
        tester.getTopLeft(find.text(listedName('Ab Wheel Rollout'))).dy,
        lessThan(tester.getTopLeft(find.text('Arnold Press')).dy),
      );
      expect(
        find.descendant(
          of: find.widgetWithText(ListTile, listedName('Ab Wheel Rollout')),
          matching: find.text('Abdos · Roue, Barre'),
        ),
        findsOneWidget,
      );
      // Barre verticale toujours visible, pour voir où on en est.
      expect(
        tester.widget<Scrollbar>(find.byType(Scrollbar)).thumbVisibility,
        isTrue,
      );
    });

    testApp('recherche sans tenir compte des accents', (tester) async {
      await openExercisesTab(tester);

      await tester.enterText(find.byType(SearchBar), 'press');
      await tester.pumpAndSettle();

      // Liste triée par ordre alphabétique : seul le début est construit
      // (liste paresseuse), d'où des vérifications sur les tout premiers.
      expect(find.text('Arnold Press'), findsOneWidget);
      expect(find.text(listedName('Bench Press (Barbell)')), findsOneWidget);
      // Retiré par le filtre : ne contient pas « press ».
      expect(find.text(listedName('Ab Wheel Rollout')), findsNothing);
    });

    testApp(
      'affiche à droite le nombre de fois où l’exercice a été fait (EX-02)',
      setUp: (db) async {
        await addWorkout(
          db,
          day: DateTime(2026, 9, 21, 18),
          sets: [const TestSet(80, 8)],
        );
        await addWorkout(
          db,
          day: DateTime(2026, 9, 23, 18),
          sets: [const TestSet(82, 8)],
        );
      },
      (tester) async {
        await openExercisesTab(tester);
        await findExerciseTile(tester, 'Bench Press (Barbell)');

        expect(
          find.descendant(
            of: find.widgetWithText(
              ListTile,
              listedName('Bench Press (Barbell)'),
            ),
            matching: find.text('2'),
          ),
          findsOneWidget,
        );

        // Jamais fait : pas de zéro affiché.
        await findExerciseTile(tester, 'Arnold Press');
        expect(
          find.descendant(
            of: find.widgetWithText(ListTile, 'Arnold Press'),
            matching: find.text('0'),
          ),
          findsNothing,
        );
      },
    );

    testApp('une famille : une seule ligne, ses variantes en puces dans la '
        'fiche (D69, D77)', (tester) async {
      await openExercisesTab(tester);
      final tile = await findExerciseTile(tester, 'Bench Press (Barbell)');

      expect(
        find.descendant(
          of: tile,
          matching: find.textContaining('Barre, Haltères'),
        ),
        findsOneWidget,
      );
      await tester.tap(tile);
      await tester.pumpAndSettle();

      // Jamais faite : la fiche s'ouvre sur la variante principale.
      expect(find.widgetWithText(AppBar, 'Bench Press'), findsOneWidget);
      ChoiceChip chip(String label) =>
          tester.widget<ChoiceChip>(find.widgetWithText(ChoiceChip, label));
      expect(chip('Barre').selected, isTrue);

      await tester.tap(find.widgetWithText(ChoiceChip, 'Haltères'));
      await tester.pumpAndSettle();
      expect(chip('Haltères').selected, isTrue);
      expect(chip('Barre').selected, isFalse);

      // Sur l'onglet Historique, changer de variante y reste.
      await tester.tap(find.text('Historique'));
      await tester.pumpAndSettle();
      await tester.tap(find.widgetWithText(ChoiceChip, 'Barre'));
      await tester.pumpAndSettle();
      expect(chip('Barre').selected, isTrue);
      expect(find.text("Pas encore d'historique"), findsOneWidget);
    });

    testApp('la puce « + » de la fiche ajoute une variante ; un exercice seul '
        'devient une famille (D71, D77)', (tester) async {
      await openExercisesTab(tester);
      await tapExercise(tester, 'Arnold Press');

      // Exercice seul : une puce (son matériel), puis « + ».
      expect(find.widgetWithText(ChoiceChip, 'Haltères'), findsOneWidget);
      await tester.tap(find.byTooltip('Ajouter une variante'));
      await tester.pumpAndSettle();

      expect(find.text('Nouvelle variante'), findsOneWidget);
      expect(find.text('Variante de « Arnold Press »'), findsOneWidget);
      await tester.enterText(
        find.widgetWithText(TextFormField, 'Libellé de la variante'),
        'Machine',
      );
      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      // La fiche de la nouvelle variante, dans la famille « Arnold Press ».
      expect(find.widgetWithText(AppBar, 'Arnold Press'), findsOneWidget);
      final machine = tester.widget<ChoiceChip>(
        find.widgetWithText(ChoiceChip, 'Machine'),
      );
      expect(machine.selected, isTrue);
      expect(find.widgetWithText(ChoiceChip, 'Haltères'), findsOneWidget);
    });

    testApp('affiche un message quand rien ne correspond', (tester) async {
      await openExercisesTab(tester);

      await tester.enterText(find.byType(SearchBar), 'zzz');
      await tester.pumpAndSettle();

      expect(find.text('Aucun exercice trouvé'), findsOneWidget);
    });

    testApp('filtre par groupe musculaire et équipement (plusieurs choix à la '
        'fois), puis retire tous les filtres', (tester) async {
      await openExercisesTab(tester);

      await tester.tap(find.text('Filtres'));
      await tester.pumpAndSettle();
      await tester.tap(find.widgetWithText(FilterChip, 'Dorsaux'));
      await tester.pumpAndSettle();

      // Liste triée par ordre alphabétique : seul le début est construit
      // (liste paresseuse), d'où une vérification sur le tout premier. Le
      // texte reste trouvable même sous la feuille de filtres : elle ne
      // démonte pas l'écran en dessous.
      expect(find.text('Archer Pull Ups'), findsOneWidget);
      // Retiré par le filtre : pas un exercice de dos.
      expect(find.text(listedName('Ab Wheel Rollout')), findsNothing);

      // Un deuxième groupe musculaire s'ajoute, ne remplace pas le premier.
      await tester.tap(find.widgetWithText(FilterChip, 'Quadriceps'));
      await tester.pumpAndSettle();
      expect(find.text('Banded Terminal Knee Extension'), findsOneWidget);
      expect(find.text('Archer Pull Ups'), findsOneWidget);

      // Refermer la feuille (en touchant en dehors) : le bouton affiche le
      // nombre de filtres actifs.
      await tester.tapAt(const Offset(20, 20));
      await tester.pumpAndSettle();
      expect(find.text('Filtres (2)'), findsOneWidget);

      await tester.tap(find.byTooltip('Retirer tous les filtres'));
      await tester.pumpAndSettle();

      // Premier de la liste complète, revenu en tête.
      expect(find.text(listedName('Ab Wheel Rollout')), findsOneWidget);
    });
  });

  group('exercices perso (EX-04 à EX-06)', () {
    testApp('crée un exercice perso', (tester) async {
      await openNewExerciseForm(tester);

      await tester.enterText(nameField(), 'Exercice test');
      await choose(tester, 'Groupe musculaire', 'Fessiers');
      await choose(tester, 'Catégorie', 'Barre');
      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      expect(find.widgetWithText(AppBar, 'Exercices'), findsOneWidget);
      final tile = await findExerciseTile(tester, 'Exercice test');
      expect(tile, findsOneWidget);
      expect(
        find.descendant(of: tile, matching: find.text('Fessiers · Barre')),
        findsOneWidget,
      );
    });

    testApp('un filtre laissé actif n’empêche pas de retrouver l’exercice créé '
        '(EX-04)', (tester) async {
      await openExercisesTab(tester);

      // Un filtre sur un groupe musculaire différent, laissé actif.
      await tester.tap(find.text('Filtres'));
      await tester.pumpAndSettle();
      await tester.tap(find.widgetWithText(FilterChip, 'Pectoraux'));
      await tester.pumpAndSettle();
      await tester.tapAt(const Offset(20, 20));
      await tester.pumpAndSettle();

      await tester.tap(find.byTooltip('Nouvel exercice'));
      await tester.pumpAndSettle();
      await tester.enterText(nameField(), 'Exercice test');
      await choose(tester, 'Groupe musculaire', 'Biceps');
      await choose(tester, 'Catégorie', 'Barre');
      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      // Le filtre (Pectoraux) ne correspond pas à l'exercice créé
      // (Biceps) : il doit être retiré pour que l'exercice reste visible.
      expect(find.textContaining('Filtres ('), findsNothing);
      await tester.enterText(find.byType(SearchBar), 'exercice test');
      await tester.pumpAndSettle();
      expect(find.text('Exercice test'), findsOneWidget);
    });

    testApp('exige les champs obligatoires', (tester) async {
      await openNewExerciseForm(tester);

      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      expect(find.text('Le nom est obligatoire'), findsOneWidget);
      expect(find.text('Choisis un groupe musculaire'), findsOneWidget);
      expect(find.text('Choisis une catégorie'), findsOneWidget);
    });

    testApp('muscles secondaires : le groupe principal est exclu, retiré s’il '
        'redevient le principal (EX-04)', (tester) async {
      await openNewExerciseForm(tester);

      await tester.enterText(nameField(), 'Exercice test');
      await choose(tester, 'Groupe musculaire', 'Fessiers');
      // Le groupe principal ne se propose pas comme muscle secondaire.
      expect(find.widgetWithText(FilterChip, 'Fessiers'), findsNothing);

      await tester.tap(find.widgetWithText(FilterChip, 'Quadriceps'));
      await tester.pumpAndSettle();
      await tester.tap(find.widgetWithText(FilterChip, 'Ischios'));
      await tester.pumpAndSettle();

      // Changer le groupe principal retire le muscle devenu principal.
      await choose(tester, 'Groupe musculaire', 'Quadriceps');
      expect(find.widgetWithText(FilterChip, 'Quadriceps'), findsNothing);
      expect(
        tester
            .widget<FilterChip>(find.widgetWithText(FilterChip, 'Ischios'))
            .selected,
        isTrue,
      );

      await choose(tester, 'Catégorie', 'Barre');
      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      await tapExercise(tester, 'Exercice test');
      await scrollInFiche(tester, find.text('Ischios 50 %'));
      expect(find.text('Quadriceps 100 %'), findsOneWidget);
      expect(find.text('Ischios 50 %'), findsOneWidget);
    });

    testApp('refuse un nom déjà pris', (tester) async {
      await openNewExerciseForm(tester);

      await tester.enterText(nameField(), 'squat (BARBELL)');
      await choose(tester, 'Groupe musculaire', 'Quadriceps');
      await choose(tester, 'Catégorie', 'Barre');
      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      expect(find.text('Un exercice porte déjà ce nom'), findsOneWidget);
      // On reste sur le formulaire.
      expect(find.text('Nouvel exercice'), findsOneWidget);
    });

    testApp(
      'modifie puis supprime un exercice perso',
      setUp: (db) => ExerciseRepository(db).createCustom(
        name: 'Exercice test',
        equipment: Equipment.barbell,
        bodyPart: BodyPart.glutes,
        trackingType: TrackingType.weightReps,
      ),
      (tester) async {
        Future<void> openMenu(String item) async {
          await tester.tap(find.byTooltip("Plus d'options"));
          await tester.pumpAndSettle();
          await tester.tap(find.text(item));
          await tester.pumpAndSettle();
        }

        await openExercisesTab(tester);
        await tapExercise(tester, 'Exercice test');

        // Fiche → Modifier → formulaire → retour à la fiche.
        await openMenu('Modifier');
        expect(find.text("Modifier l'exercice"), findsOneWidget);
        await tester.enterText(nameField(), 'Exercice test (machine)');
        await tester.tap(find.text('Enregistrer'));
        await tester.pumpAndSettle();
        expect(
          find.widgetWithText(AppBar, 'Exercice test (machine)'),
          findsOneWidget,
        );

        // Fiche → Supprimer → confirmation → retour à la liste.
        await openMenu('Supprimer');
        await tester.tap(find.widgetWithText(TextButton, 'Supprimer'));
        await tester.pumpAndSettle();

        expect(find.widgetWithText(AppBar, 'Exercices'), findsOneWidget);
        expect(find.text('Exercice test (machine)'), findsNothing);
        expect(
          await findExerciseTile(tester, 'Ab Wheel Rollout'),
          findsOneWidget,
        );
      },
    );

    testApp('prend une photo en créant un exercice perso, à la place de '
        'l’initiale (EX-04)', (tester) async {
      await openNewExerciseForm(tester);

      await tester.enterText(nameField(), 'Exercice test');
      await choose(tester, 'Groupe musculaire', 'Fessiers');
      await choose(tester, 'Catégorie', 'Barre');

      expect(find.text('Prendre une photo'), findsOneWidget);
      await tester.tap(find.text('Prendre une photo'));
      await tester.pumpAndSettle();
      expect(find.text('Changer la photo'), findsOneWidget);
      expect(find.byTooltip('Retirer la photo'), findsOneWidget);

      await tester.tap(find.text('Enregistrer'));
      await tester.pumpAndSettle();

      final tile = await findExerciseTile(tester, 'Exercice test');
      final avatarFinder = find.descendant(
        of: tile,
        matching: find.byType(CircleAvatar),
      );
      expect(avatarFinder, findsOneWidget);
      expect(
        tester.widget<CircleAvatar>(avatarFinder).backgroundImage,
        isA<FileImage>(),
      );
    });

    testApp(
      'change puis retire la photo d’un exercice perso (EX-05)',
      setUp: (db) => ExerciseRepository(db).createCustom(
        name: 'Exercice test',
        equipment: Equipment.barbell,
        bodyPart: BodyPart.glutes,
        trackingType: TrackingType.weightReps,
      ),
      (tester) async {
        Future<void> openEditForm() async {
          await tester.tap(find.byTooltip("Plus d'options"));
          await tester.pumpAndSettle();
          await tester.tap(find.text('Modifier'));
          await tester.pumpAndSettle();
        }

        await openExercisesTab(tester);
        await tapExercise(tester, 'Exercice test');

        await openEditForm();
        expect(find.text('Prendre une photo'), findsOneWidget);
        await tester.tap(find.text('Prendre une photo'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Enregistrer'));
        await tester.pumpAndSettle();

        // Repasser par le formulaire confirme que la photo a été enregistrée.
        await openEditForm();
        expect(find.text('Changer la photo'), findsOneWidget);

        await tester.tap(find.byTooltip('Retirer la photo'));
        await tester.pumpAndSettle();
        expect(find.text('Prendre une photo'), findsOneWidget);
        await tester.tap(find.text('Enregistrer'));
        await tester.pumpAndSettle();

        // De retour sur la fiche : plus de photo, l'icône générique revient.
        expect(
          find.descendant(
            of: find.byType(ExerciseMediaView),
            matching: find.byIcon(Icons.fitness_center),
          ),
          findsOneWidget,
        );
      },
    );

    testApp('un exercice intégré ouvre sa fiche, sans menu Modifier', (
      tester,
    ) async {
      await openExercisesTab(tester);

      await tapExercise(tester, 'Squat (Barbell)');

      expect(
        find.widgetWithText(AppBar, listedName('Squat (Barbell)')),
        findsOneWidget,
      );
      expect(find.byTooltip("Plus d'options"), findsNothing);
    });
  });
}
