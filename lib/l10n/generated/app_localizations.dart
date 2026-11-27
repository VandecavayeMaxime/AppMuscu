import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_en.dart';
import 'app_localizations_es.dart';
import 'app_localizations_fr.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'generated/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations? of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations);
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('en'),
    Locale('es'),
    Locale('fr'),
  ];

  /// Titre de l'onglet Séance
  ///
  /// In fr, this message translates to:
  /// **'Séance'**
  String get workoutTab;

  /// No description provided for @templatesTitle.
  ///
  /// In fr, this message translates to:
  /// **'Modèles'**
  String get templatesTitle;

  /// No description provided for @newTemplate.
  ///
  /// In fr, this message translates to:
  /// **'Nouveau'**
  String get newTemplate;

  /// No description provided for @noTemplatesTitle.
  ///
  /// In fr, this message translates to:
  /// **'Aucun modèle'**
  String get noTemplatesTitle;

  /// No description provided for @noTemplatesMessage.
  ///
  /// In fr, this message translates to:
  /// **'Un modèle retient tes exercices et tes séries pour démarrer une séance en deux gestes.'**
  String get noTemplatesMessage;

  /// No description provided for @reorderTemplatesHint.
  ///
  /// In fr, this message translates to:
  /// **'Glisse les modèles pour changer leur ordre'**
  String get reorderTemplatesHint;

  /// No description provided for @neverUsed.
  ///
  /// In fr, this message translates to:
  /// **'Jamais utilisé'**
  String get neverUsed;

  /// No description provided for @templateOptionsTooltip.
  ///
  /// In fr, this message translates to:
  /// **'Options du modèle'**
  String get templateOptionsTooltip;

  /// No description provided for @editAction.
  ///
  /// In fr, this message translates to:
  /// **'Modifier'**
  String get editAction;

  /// No description provided for @duplicateAction.
  ///
  /// In fr, this message translates to:
  /// **'Dupliquer'**
  String get duplicateAction;

  /// No description provided for @reorderAction.
  ///
  /// In fr, this message translates to:
  /// **'Réorganiser'**
  String get reorderAction;

  /// No description provided for @deleteAction.
  ///
  /// In fr, this message translates to:
  /// **'Supprimer'**
  String get deleteAction;

  /// No description provided for @cancelAction.
  ///
  /// In fr, this message translates to:
  /// **'Annuler'**
  String get cancelAction;

  /// No description provided for @startWorkoutButton.
  ///
  /// In fr, this message translates to:
  /// **'Démarrer la séance'**
  String get startWorkoutButton;

  /// No description provided for @workoutAlreadyActiveTitle.
  ///
  /// In fr, this message translates to:
  /// **'Une séance est déjà en cours'**
  String get workoutAlreadyActiveTitle;

  /// No description provided for @workoutAlreadyActiveMessage.
  ///
  /// In fr, this message translates to:
  /// **'« {name} » n\'est pas terminée.'**
  String workoutAlreadyActiveMessage(String name);

  /// No description provided for @discardAndStart.
  ///
  /// In fr, this message translates to:
  /// **'L\'abandonner et démarrer'**
  String get discardAndStart;

  /// No description provided for @resumeActiveWorkout.
  ///
  /// In fr, this message translates to:
  /// **'Reprendre la séance en cours'**
  String get resumeActiveWorkout;

  /// No description provided for @deleteTemplateTitle.
  ///
  /// In fr, this message translates to:
  /// **'Supprimer « {name} » ?'**
  String deleteTemplateTitle(String name);

  /// No description provided for @deleteTemplateMessage.
  ///
  /// In fr, this message translates to:
  /// **'Les séances déjà faites avec ce modèle sont conservées.'**
  String get deleteTemplateMessage;

  /// No description provided for @equipmentBarbell.
  ///
  /// In fr, this message translates to:
  /// **'Barre'**
  String get equipmentBarbell;

  /// No description provided for @equipmentDumbbell.
  ///
  /// In fr, this message translates to:
  /// **'Haltères'**
  String get equipmentDumbbell;

  /// No description provided for @equipmentMachine.
  ///
  /// In fr, this message translates to:
  /// **'Machine'**
  String get equipmentMachine;

  /// No description provided for @equipmentCable.
  ///
  /// In fr, this message translates to:
  /// **'Poulie'**
  String get equipmentCable;

  /// No description provided for @equipmentKettlebell.
  ///
  /// In fr, this message translates to:
  /// **'Kettlebell'**
  String get equipmentKettlebell;

  /// No description provided for @equipmentBodyweight.
  ///
  /// In fr, this message translates to:
  /// **'Poids du corps'**
  String get equipmentBodyweight;

  /// No description provided for @equipmentBand.
  ///
  /// In fr, this message translates to:
  /// **'Élastique'**
  String get equipmentBand;

  /// No description provided for @equipmentOther.
  ///
  /// In fr, this message translates to:
  /// **'Autre'**
  String get equipmentOther;

  /// No description provided for @bodyPartChest.
  ///
  /// In fr, this message translates to:
  /// **'Pectoraux'**
  String get bodyPartChest;

  /// No description provided for @bodyPartTrapeziusUpper.
  ///
  /// In fr, this message translates to:
  /// **'Trapèzes (haut)'**
  String get bodyPartTrapeziusUpper;

  /// No description provided for @bodyPartTrapeziusLower.
  ///
  /// In fr, this message translates to:
  /// **'Trapèzes (bas)'**
  String get bodyPartTrapeziusLower;

  /// No description provided for @bodyPartLats.
  ///
  /// In fr, this message translates to:
  /// **'Dorsaux'**
  String get bodyPartLats;

  /// No description provided for @bodyPartLowerBack.
  ///
  /// In fr, this message translates to:
  /// **'Lombaires'**
  String get bodyPartLowerBack;

  /// No description provided for @bodyPartShoulders.
  ///
  /// In fr, this message translates to:
  /// **'Épaules'**
  String get bodyPartShoulders;

  /// No description provided for @bodyPartBiceps.
  ///
  /// In fr, this message translates to:
  /// **'Biceps'**
  String get bodyPartBiceps;

  /// No description provided for @bodyPartTriceps.
  ///
  /// In fr, this message translates to:
  /// **'Triceps'**
  String get bodyPartTriceps;

  /// No description provided for @bodyPartForearms.
  ///
  /// In fr, this message translates to:
  /// **'Avant-bras'**
  String get bodyPartForearms;

  /// No description provided for @bodyPartAbs.
  ///
  /// In fr, this message translates to:
  /// **'Abdos'**
  String get bodyPartAbs;

  /// No description provided for @bodyPartObliques.
  ///
  /// In fr, this message translates to:
  /// **'Obliques'**
  String get bodyPartObliques;

  /// No description provided for @bodyPartQuads.
  ///
  /// In fr, this message translates to:
  /// **'Quadriceps'**
  String get bodyPartQuads;

  /// No description provided for @bodyPartAdductors.
  ///
  /// In fr, this message translates to:
  /// **'Adducteurs'**
  String get bodyPartAdductors;

  /// No description provided for @bodyPartHamstrings.
  ///
  /// In fr, this message translates to:
  /// **'Ischios'**
  String get bodyPartHamstrings;

  /// No description provided for @bodyPartGlutes.
  ///
  /// In fr, this message translates to:
  /// **'Fessiers'**
  String get bodyPartGlutes;

  /// No description provided for @bodyPartCalves.
  ///
  /// In fr, this message translates to:
  /// **'Mollets'**
  String get bodyPartCalves;

  /// No description provided for @bodyPartFullBody.
  ///
  /// In fr, this message translates to:
  /// **'Corps entier'**
  String get bodyPartFullBody;

  /// No description provided for @bodyPartCardio.
  ///
  /// In fr, this message translates to:
  /// **'Cardio'**
  String get bodyPartCardio;

  /// No description provided for @bodyPartOther.
  ///
  /// In fr, this message translates to:
  /// **'Autre'**
  String get bodyPartOther;

  /// No description provided for @trackingTypeWeightReps.
  ///
  /// In fr, this message translates to:
  /// **'Poids + reps'**
  String get trackingTypeWeightReps;

  /// No description provided for @trackingTypeReps.
  ///
  /// In fr, this message translates to:
  /// **'Reps seules'**
  String get trackingTypeReps;

  /// No description provided for @trackingTypeDuration.
  ///
  /// In fr, this message translates to:
  /// **'Durée'**
  String get trackingTypeDuration;

  /// No description provided for @statsPeriodDays7.
  ///
  /// In fr, this message translates to:
  /// **'7 j'**
  String get statsPeriodDays7;

  /// No description provided for @statsPeriodDays30.
  ///
  /// In fr, this message translates to:
  /// **'30 j'**
  String get statsPeriodDays30;

  /// No description provided for @statsPeriodMonth1.
  ///
  /// In fr, this message translates to:
  /// **'1 mois'**
  String get statsPeriodMonth1;

  /// No description provided for @statsPeriodMonths3.
  ///
  /// In fr, this message translates to:
  /// **'3 mois'**
  String get statsPeriodMonths3;

  /// No description provided for @statsPeriodYear1.
  ///
  /// In fr, this message translates to:
  /// **'1 an'**
  String get statsPeriodYear1;

  /// No description provided for @statsPeriodAll.
  ///
  /// In fr, this message translates to:
  /// **'Tout'**
  String get statsPeriodAll;

  /// No description provided for @measurementWeight.
  ///
  /// In fr, this message translates to:
  /// **'Poids'**
  String get measurementWeight;

  /// No description provided for @measurementBodyFat.
  ///
  /// In fr, this message translates to:
  /// **'Masse grasse'**
  String get measurementBodyFat;

  /// No description provided for @measurementMuscleMass.
  ///
  /// In fr, this message translates to:
  /// **'Masse musculaire'**
  String get measurementMuscleMass;

  /// No description provided for @measurementNeck.
  ///
  /// In fr, this message translates to:
  /// **'Cou'**
  String get measurementNeck;

  /// No description provided for @measurementChest.
  ///
  /// In fr, this message translates to:
  /// **'Poitrine'**
  String get measurementChest;

  /// No description provided for @measurementArm.
  ///
  /// In fr, this message translates to:
  /// **'Bras'**
  String get measurementArm;

  /// No description provided for @measurementForearm.
  ///
  /// In fr, this message translates to:
  /// **'Avant-bras'**
  String get measurementForearm;

  /// No description provided for @measurementWaist.
  ///
  /// In fr, this message translates to:
  /// **'Taille'**
  String get measurementWaist;

  /// No description provided for @measurementHips.
  ///
  /// In fr, this message translates to:
  /// **'Hanches'**
  String get measurementHips;

  /// No description provided for @measurementGlutes.
  ///
  /// In fr, this message translates to:
  /// **'Fesses'**
  String get measurementGlutes;

  /// No description provided for @measurementThigh.
  ///
  /// In fr, this message translates to:
  /// **'Cuisse'**
  String get measurementThigh;

  /// No description provided for @measurementCalf.
  ///
  /// In fr, this message translates to:
  /// **'Mollet'**
  String get measurementCalf;

  /// No description provided for @metricOneRepMax.
  ///
  /// In fr, this message translates to:
  /// **'1RM estimé'**
  String get metricOneRepMax;

  /// No description provided for @metricMaxWeight.
  ///
  /// In fr, this message translates to:
  /// **'Poids max'**
  String get metricMaxWeight;

  /// No description provided for @metricVolume.
  ///
  /// In fr, this message translates to:
  /// **'Volume'**
  String get metricVolume;

  /// No description provided for @metricMaxReps.
  ///
  /// In fr, this message translates to:
  /// **'Reps max'**
  String get metricMaxReps;

  /// No description provided for @metricTotalReps.
  ///
  /// In fr, this message translates to:
  /// **'Reps totales'**
  String get metricTotalReps;

  /// No description provided for @metricMaxDuration.
  ///
  /// In fr, this message translates to:
  /// **'Durée max'**
  String get metricMaxDuration;

  /// No description provided for @metricTotalDuration.
  ///
  /// In fr, this message translates to:
  /// **'Durée totale'**
  String get metricTotalDuration;

  /// No description provided for @recordOneRepMax.
  ///
  /// In fr, this message translates to:
  /// **'1RM estimé'**
  String get recordOneRepMax;

  /// No description provided for @recordMaxWeight.
  ///
  /// In fr, this message translates to:
  /// **'Poids max'**
  String get recordMaxWeight;

  /// No description provided for @recordBestSetVolume.
  ///
  /// In fr, this message translates to:
  /// **'Meilleure série'**
  String get recordBestSetVolume;

  /// No description provided for @recordSessionVolume.
  ///
  /// In fr, this message translates to:
  /// **'Meilleur volume'**
  String get recordSessionVolume;

  /// No description provided for @recordMaxReps.
  ///
  /// In fr, this message translates to:
  /// **'Reps max en une série'**
  String get recordMaxReps;

  /// No description provided for @recordSessionReps.
  ///
  /// In fr, this message translates to:
  /// **'Reps max en une séance'**
  String get recordSessionReps;

  /// No description provided for @recordMaxDuration.
  ///
  /// In fr, this message translates to:
  /// **'Durée max d\'une série'**
  String get recordMaxDuration;

  /// No description provided for @recordSessionDuration.
  ///
  /// In fr, this message translates to:
  /// **'Durée max en une séance'**
  String get recordSessionDuration;

  /// No description provided for @themeSystem.
  ///
  /// In fr, this message translates to:
  /// **'Système'**
  String get themeSystem;

  /// No description provided for @themeLight.
  ///
  /// In fr, this message translates to:
  /// **'Clair'**
  String get themeLight;

  /// No description provided for @themeDark.
  ///
  /// In fr, this message translates to:
  /// **'Sombre'**
  String get themeDark;

  /// No description provided for @activityMetricSteps.
  ///
  /// In fr, this message translates to:
  /// **'Pas'**
  String get activityMetricSteps;

  /// No description provided for @activityMetricDistance.
  ///
  /// In fr, this message translates to:
  /// **'Distance'**
  String get activityMetricDistance;

  /// No description provided for @activityMetricCalories.
  ///
  /// In fr, this message translates to:
  /// **'Calories'**
  String get activityMetricCalories;

  /// No description provided for @activityMetricSleep.
  ///
  /// In fr, this message translates to:
  /// **'Sommeil'**
  String get activityMetricSleep;

  /// No description provided for @exerciseNotFoundTitle.
  ///
  /// In fr, this message translates to:
  /// **'Exercice introuvable'**
  String get exerciseNotFoundTitle;

  /// No description provided for @genericErrorTitle.
  ///
  /// In fr, this message translates to:
  /// **'Erreur'**
  String get genericErrorTitle;

  /// No description provided for @moreOptionsTooltip.
  ///
  /// In fr, this message translates to:
  /// **'Plus d\'options'**
  String get moreOptionsTooltip;

  /// No description provided for @aboutTab.
  ///
  /// In fr, this message translates to:
  /// **'À propos'**
  String get aboutTab;

  /// No description provided for @historyTab.
  ///
  /// In fr, this message translates to:
  /// **'Historique'**
  String get historyTab;

  /// No description provided for @statsTab.
  ///
  /// In fr, this message translates to:
  /// **'Statistiques'**
  String get statsTab;

  /// No description provided for @deleteExerciseTitle.
  ///
  /// In fr, this message translates to:
  /// **'Supprimer « {name} » ?'**
  String deleteExerciseTitle(String name);

  /// No description provided for @deleteExerciseMessage.
  ///
  /// In fr, this message translates to:
  /// **'Il disparaîtra de la bibliothèque, mais restera visible dans les séances et les modèles qui l\'utilisent.'**
  String get deleteExerciseMessage;

  /// No description provided for @bodyPartFieldLabel.
  ///
  /// In fr, this message translates to:
  /// **'Groupe musculaire'**
  String get bodyPartFieldLabel;

  /// No description provided for @newVariantTitle.
  ///
  /// In fr, this message translates to:
  /// **'Nouvelle variante'**
  String get newVariantTitle;

  /// No description provided for @variantOfLabel.
  ///
  /// In fr, this message translates to:
  /// **'Variante de « {name} »'**
  String variantOfLabel(String name);

  /// No description provided for @variantLabelFieldLabel.
  ///
  /// In fr, this message translates to:
  /// **'Libellé de la variante'**
  String get variantLabelFieldLabel;

  /// No description provided for @variantLabelHint.
  ///
  /// In fr, this message translates to:
  /// **'ex. Câble, Machine, Prise large'**
  String get variantLabelHint;

  /// No description provided for @variantLabelRequired.
  ///
  /// In fr, this message translates to:
  /// **'Donne un libellé à la variante'**
  String get variantLabelRequired;

  /// No description provided for @duplicateVariantLabelError.
  ///
  /// In fr, this message translates to:
  /// **'Cette famille a déjà une variante de ce nom'**
  String get duplicateVariantLabelError;

  /// No description provided for @addVariantTooltip.
  ///
  /// In fr, this message translates to:
  /// **'Ajouter une variante'**
  String get addVariantTooltip;

  /// No description provided for @standardVariantLabel.
  ///
  /// In fr, this message translates to:
  /// **'Standard'**
  String get standardVariantLabel;

  /// No description provided for @leftSideShort.
  ///
  /// In fr, this message translates to:
  /// **'G'**
  String get leftSideShort;

  /// No description provided for @rightSideShort.
  ///
  /// In fr, this message translates to:
  /// **'D'**
  String get rightSideShort;

  /// No description provided for @unilateralSwitchLabel.
  ///
  /// In fr, this message translates to:
  /// **'Un côté à la fois'**
  String get unilateralSwitchLabel;

  /// No description provided for @unilateralSwitchHint.
  ///
  /// In fr, this message translates to:
  /// **'Un bras ou une jambe : chaque série se note poids | G | D'**
  String get unilateralSwitchHint;

  /// No description provided for @musclesSectionTitle.
  ///
  /// In fr, this message translates to:
  /// **'Muscles'**
  String get musclesSectionTitle;

  /// No description provided for @secondaryMusclesLabel.
  ///
  /// In fr, this message translates to:
  /// **'Muscles secondaires'**
  String get secondaryMusclesLabel;

  /// No description provided for @equipmentFieldLabel.
  ///
  /// In fr, this message translates to:
  /// **'Catégorie'**
  String get equipmentFieldLabel;

  /// No description provided for @noteSectionTitle.
  ///
  /// In fr, this message translates to:
  /// **'Note'**
  String get noteSectionTitle;

  /// No description provided for @noNote.
  ///
  /// In fr, this message translates to:
  /// **'Aucune note'**
  String get noNote;

  /// No description provided for @instructionsSectionTitle.
  ///
  /// In fr, this message translates to:
  /// **'Instructions'**
  String get instructionsSectionTitle;

  /// No description provided for @noInstructions.
  ///
  /// In fr, this message translates to:
  /// **'Aucune instruction.'**
  String get noInstructions;

  /// No description provided for @preferencesSectionTitle.
  ///
  /// In fr, this message translates to:
  /// **'Préférences'**
  String get preferencesSectionTitle;

  /// No description provided for @unitLabel.
  ///
  /// In fr, this message translates to:
  /// **'Unité'**
  String get unitLabel;

  /// No description provided for @restTimerLabel.
  ///
  /// In fr, this message translates to:
  /// **'Minuteur de repos'**
  String get restTimerLabel;

  /// No description provided for @globalSetting.
  ///
  /// In fr, this message translates to:
  /// **'Réglage global'**
  String get globalSetting;

  /// No description provided for @disabledLabel.
  ///
  /// In fr, this message translates to:
  /// **'Désactivé'**
  String get disabledLabel;

  /// No description provided for @noHistoryTitle.
  ///
  /// In fr, this message translates to:
  /// **'Pas encore d\'historique'**
  String get noHistoryTitle;

  /// No description provided for @noHistoryMessage.
  ///
  /// In fr, this message translates to:
  /// **'Tes séances avec cet exercice apparaîtront ici.'**
  String get noHistoryMessage;

  /// No description provided for @historyLoadErrorTitle.
  ///
  /// In fr, this message translates to:
  /// **'Impossible de charger l\'historique'**
  String get historyLoadErrorTitle;

  /// No description provided for @bestSetSemanticLabel.
  ///
  /// In fr, this message translates to:
  /// **'Meilleure série'**
  String get bestSetSemanticLabel;

  /// No description provided for @saveAction.
  ///
  /// In fr, this message translates to:
  /// **'Enregistrer'**
  String get saveAction;

  /// No description provided for @editExerciseTitle.
  ///
  /// In fr, this message translates to:
  /// **'Modifier l\'exercice'**
  String get editExerciseTitle;

  /// No description provided for @newExerciseTitle.
  ///
  /// In fr, this message translates to:
  /// **'Nouvel exercice'**
  String get newExerciseTitle;

  /// No description provided for @nameFieldLabel.
  ///
  /// In fr, this message translates to:
  /// **'Nom'**
  String get nameFieldLabel;

  /// No description provided for @nameRequired.
  ///
  /// In fr, this message translates to:
  /// **'Le nom est obligatoire'**
  String get nameRequired;

  /// No description provided for @secondaryMusclesOptionalLabel.
  ///
  /// In fr, this message translates to:
  /// **'Muscles secondaires (facultatif)'**
  String get secondaryMusclesOptionalLabel;

  /// No description provided for @chooseBodyPart.
  ///
  /// In fr, this message translates to:
  /// **'Choisis un groupe musculaire'**
  String get chooseBodyPart;

  /// No description provided for @chooseEquipment.
  ///
  /// In fr, this message translates to:
  /// **'Choisis une catégorie'**
  String get chooseEquipment;

  /// No description provided for @trackingTypeFieldLabel.
  ///
  /// In fr, this message translates to:
  /// **'Type de suivi'**
  String get trackingTypeFieldLabel;

  /// No description provided for @instructionsOptionalLabel.
  ///
  /// In fr, this message translates to:
  /// **'Instructions (facultatif)'**
  String get instructionsOptionalLabel;

  /// No description provided for @takePhotoAction.
  ///
  /// In fr, this message translates to:
  /// **'Prendre une photo'**
  String get takePhotoAction;

  /// No description provided for @changePhotoAction.
  ///
  /// In fr, this message translates to:
  /// **'Changer la photo'**
  String get changePhotoAction;

  /// No description provided for @removePhotoTooltip.
  ///
  /// In fr, this message translates to:
  /// **'Retirer la photo'**
  String get removePhotoTooltip;

  /// No description provided for @duplicateNameError.
  ///
  /// In fr, this message translates to:
  /// **'Un exercice porte déjà ce nom'**
  String get duplicateNameError;

  /// No description provided for @exercisesTab.
  ///
  /// In fr, this message translates to:
  /// **'Exercices'**
  String get exercisesTab;

  /// No description provided for @addExercisesTitle.
  ///
  /// In fr, this message translates to:
  /// **'Ajouter des exercices'**
  String get addExercisesTitle;

  /// No description provided for @addAction.
  ///
  /// In fr, this message translates to:
  /// **'Ajouter'**
  String get addAction;

  /// No description provided for @addCountAction.
  ///
  /// In fr, this message translates to:
  /// **'Ajouter ({count})'**
  String addCountAction(int count);

  /// No description provided for @newExerciseTooltip.
  ///
  /// In fr, this message translates to:
  /// **'Nouvel exercice'**
  String get newExerciseTooltip;

  /// No description provided for @searchExercisePlaceholder.
  ///
  /// In fr, this message translates to:
  /// **'Rechercher un exercice'**
  String get searchExercisePlaceholder;

  /// No description provided for @clearSearchTooltip.
  ///
  /// In fr, this message translates to:
  /// **'Effacer la recherche'**
  String get clearSearchTooltip;

  /// No description provided for @noExerciseFoundTitle.
  ///
  /// In fr, this message translates to:
  /// **'Aucun exercice trouvé'**
  String get noExerciseFoundTitle;

  /// No description provided for @noExerciseFoundMessage.
  ///
  /// In fr, this message translates to:
  /// **'Essaie un autre nom ou retire les filtres.'**
  String get noExerciseFoundMessage;

  /// No description provided for @exercisesLoadErrorTitle.
  ///
  /// In fr, this message translates to:
  /// **'Impossible de charger les exercices'**
  String get exercisesLoadErrorTitle;

  /// No description provided for @filtersLabel.
  ///
  /// In fr, this message translates to:
  /// **'Filtres'**
  String get filtersLabel;

  /// No description provided for @filtersCountLabel.
  ///
  /// In fr, this message translates to:
  /// **'Filtres ({count})'**
  String filtersCountLabel(int count);

  /// No description provided for @clearAllFiltersTooltip.
  ///
  /// In fr, this message translates to:
  /// **'Retirer tous les filtres'**
  String get clearAllFiltersTooltip;

  /// No description provided for @clearAllAction.
  ///
  /// In fr, this message translates to:
  /// **'Tout effacer'**
  String get clearAllAction;

  /// No description provided for @equipmentSectionTitle.
  ///
  /// In fr, this message translates to:
  /// **'Équipement'**
  String get equipmentSectionTitle;

  /// No description provided for @statsLoadErrorTitle.
  ///
  /// In fr, this message translates to:
  /// **'Impossible de charger les statistiques'**
  String get statsLoadErrorTitle;

  /// No description provided for @frontViewLabel.
  ///
  /// In fr, this message translates to:
  /// **'Face'**
  String get frontViewLabel;

  /// No description provided for @backViewLabel.
  ///
  /// In fr, this message translates to:
  /// **'Dos'**
  String get backViewLabel;

  /// No description provided for @byMuscleButton.
  ///
  /// In fr, this message translates to:
  /// **'Par muscle'**
  String get byMuscleButton;

  /// No description provided for @frequencyButton.
  ///
  /// In fr, this message translates to:
  /// **'Fréquence'**
  String get frequencyButton;

  /// No description provided for @muscleSeriesListTitle.
  ///
  /// In fr, this message translates to:
  /// **'Séries par muscle'**
  String get muscleSeriesListTitle;

  /// No description provided for @frequencyOfSeriesTitle.
  ///
  /// In fr, this message translates to:
  /// **'Fréquence des séries'**
  String get frequencyOfSeriesTitle;

  /// No description provided for @muscleFrequencyTitle.
  ///
  /// In fr, this message translates to:
  /// **'{muscle}, fréquence'**
  String muscleFrequencyTitle(String muscle);

  /// No description provided for @seriesCountAtWeek.
  ///
  /// In fr, this message translates to:
  /// **'{count} séries · {week}'**
  String seriesCountAtWeek(String count, String week);

  /// No description provided for @backToThisWeek.
  ///
  /// In fr, this message translates to:
  /// **'Revenir à cette semaine'**
  String get backToThisWeek;

  /// No description provided for @lowLabel.
  ///
  /// In fr, this message translates to:
  /// **'Bas'**
  String get lowLabel;

  /// No description provided for @optimalLabel.
  ///
  /// In fr, this message translates to:
  /// **'Optimal'**
  String get optimalLabel;

  /// No description provided for @highLabel.
  ///
  /// In fr, this message translates to:
  /// **'Élevé'**
  String get highLabel;

  /// No description provided for @settingsTitle.
  ///
  /// In fr, this message translates to:
  /// **'Réglages'**
  String get settingsTitle;

  /// No description provided for @restTimerSectionTitle.
  ///
  /// In fr, this message translates to:
  /// **'Minuteur de repos'**
  String get restTimerSectionTitle;

  /// No description provided for @defaultRestTimeTitle.
  ///
  /// In fr, this message translates to:
  /// **'Temps de repos par défaut'**
  String get defaultRestTimeTitle;

  /// No description provided for @defaultRestTimeSubtitle.
  ///
  /// In fr, this message translates to:
  /// **'Pour les exercices sans temps de repos propre'**
  String get defaultRestTimeSubtitle;

  /// No description provided for @noRestLabel.
  ///
  /// In fr, this message translates to:
  /// **'Sans repos'**
  String get noRestLabel;

  /// No description provided for @soundLabel.
  ///
  /// In fr, this message translates to:
  /// **'Son'**
  String get soundLabel;

  /// No description provided for @atRestEndSubtitle.
  ///
  /// In fr, this message translates to:
  /// **'À la fin du repos'**
  String get atRestEndSubtitle;

  /// No description provided for @vibrationLabel.
  ///
  /// In fr, this message translates to:
  /// **'Vibration'**
  String get vibrationLabel;

  /// No description provided for @sessionSectionTitle.
  ///
  /// In fr, this message translates to:
  /// **'Séance'**
  String get sessionSectionTitle;

  /// No description provided for @keepScreenOnLabel.
  ///
  /// In fr, this message translates to:
  /// **'Garder l\'écran allumé'**
  String get keepScreenOnLabel;

  /// No description provided for @keepScreenOnSubtitle.
  ///
  /// In fr, this message translates to:
  /// **'Tant qu\'une séance est en cours'**
  String get keepScreenOnSubtitle;

  /// No description provided for @appearanceSectionTitle.
  ///
  /// In fr, this message translates to:
  /// **'Apparence'**
  String get appearanceSectionTitle;

  /// No description provided for @languageSectionTitle.
  ///
  /// In fr, this message translates to:
  /// **'Langue'**
  String get languageSectionTitle;

  /// No description provided for @aboutSectionTitle.
  ///
  /// In fr, this message translates to:
  /// **'À propos'**
  String get aboutSectionTitle;

  /// No description provided for @exerciseIllustrationsTitle.
  ///
  /// In fr, this message translates to:
  /// **'Illustrations des exercices'**
  String get exerciseIllustrationsTitle;

  /// No description provided for @exerciseIllustrationsSubtitle.
  ///
  /// In fr, this message translates to:
  /// **'Exercise data by RepDB (repdb.co)'**
  String get exerciseIllustrationsSubtitle;

  /// No description provided for @restTimeSheetTitle.
  ///
  /// In fr, this message translates to:
  /// **'Temps de repos'**
  String get restTimeSheetTitle;

  /// No description provided for @applyToAllSetsLabel.
  ///
  /// In fr, this message translates to:
  /// **'Appliquer à toutes les séries de l\'exercice'**
  String get applyToAllSetsLabel;

  /// No description provided for @saveAsExerciseDefaultLabel.
  ///
  /// In fr, this message translates to:
  /// **'Enregistrer comme défaut de l\'exercice'**
  String get saveAsExerciseDefaultLabel;

  /// No description provided for @defaultRestChoiceLabel.
  ///
  /// In fr, this message translates to:
  /// **'Par défaut ({seconds})'**
  String defaultRestChoiceLabel(String seconds);

  /// No description provided for @permissionCheckErrorTitle.
  ///
  /// In fr, this message translates to:
  /// **'Impossible de vérifier les autorisations'**
  String get permissionCheckErrorTitle;

  /// No description provided for @healthAccessTitle.
  ///
  /// In fr, this message translates to:
  /// **'Accès à tes données de santé'**
  String get healthAccessTitle;

  /// No description provided for @healthAccessMessage.
  ///
  /// In fr, this message translates to:
  /// **'Autorise l\'accès pour voir tes pas, ta distance, tes calories et ton sommeil, lus depuis Health Connect ou Apple Santé.'**
  String get healthAccessMessage;

  /// No description provided for @allowAccessButton.
  ///
  /// In fr, this message translates to:
  /// **'Autoriser l\'accès'**
  String get allowAccessButton;

  /// No description provided for @activityLoadErrorTitle.
  ///
  /// In fr, this message translates to:
  /// **'Impossible de charger tes données'**
  String get activityLoadErrorTitle;

  /// No description provided for @noDataForPeriod.
  ///
  /// In fr, this message translates to:
  /// **'Aucune donnée sur cette période.'**
  String get noDataForPeriod;

  /// No description provided for @stepsValue.
  ///
  /// In fr, this message translates to:
  /// **'{count} pas'**
  String stepsValue(String count);

  /// No description provided for @distanceValueKm.
  ///
  /// In fr, this message translates to:
  /// **'{km} km'**
  String distanceValueKm(String km);

  /// No description provided for @caloriesValueKcal.
  ///
  /// In fr, this message translates to:
  /// **'{value} kcal'**
  String caloriesValueKcal(String value);

  /// No description provided for @measurementsLoadErrorTitle.
  ///
  /// In fr, this message translates to:
  /// **'Impossible de charger les mesures'**
  String get measurementsLoadErrorTitle;

  /// No description provided for @addMeasurementHint.
  ///
  /// In fr, this message translates to:
  /// **'Ajoute ton poids ou tes tours pour suivre leur évolution.'**
  String get addMeasurementHint;

  /// No description provided for @measureButton.
  ///
  /// In fr, this message translates to:
  /// **'Mesure'**
  String get measureButton;

  /// No description provided for @smoothedLabel.
  ///
  /// In fr, this message translates to:
  /// **'Lissé (7 j)'**
  String get smoothedLabel;

  /// No description provided for @rawLabel.
  ///
  /// In fr, this message translates to:
  /// **'Brut'**
  String get rawLabel;

  /// No description provided for @deltaInThirtyDays.
  ///
  /// In fr, this message translates to:
  /// **'en 30 jours'**
  String get deltaInThirtyDays;

  /// No description provided for @deltaSinceDate.
  ///
  /// In fr, this message translates to:
  /// **'depuis le {date}'**
  String deltaSinceDate(String date);

  /// No description provided for @newMeasurementTitle.
  ///
  /// In fr, this message translates to:
  /// **'Nouvelle mesure'**
  String get newMeasurementTitle;

  /// No description provided for @dateLabel.
  ///
  /// In fr, this message translates to:
  /// **'Date'**
  String get dateLabel;

  /// No description provided for @fieldRangeError.
  ///
  /// In fr, this message translates to:
  /// **'{field} : entre {min} et {max} {unit}.'**
  String fieldRangeError(String field, String min, String max, String unit);

  /// No description provided for @atLeastOneValueError.
  ///
  /// In fr, this message translates to:
  /// **'Saisis au moins une valeur.'**
  String get atLeastOneValueError;

  /// No description provided for @circumferencesLabel.
  ///
  /// In fr, this message translates to:
  /// **'Tours (cm)'**
  String get circumferencesLabel;

  /// No description provided for @greyedValuesHint.
  ///
  /// In fr, this message translates to:
  /// **'Valeurs grisées = dernière mesure ; seuls les champs remplis comptent.'**
  String get greyedValuesHint;

  /// No description provided for @noStatsYetTitle.
  ///
  /// In fr, this message translates to:
  /// **'Pas encore de statistiques'**
  String get noStatsYetTitle;

  /// No description provided for @noStatsYetMessage.
  ///
  /// In fr, this message translates to:
  /// **'Elles apparaîtront après ta première séance avec cet exercice.'**
  String get noStatsYetMessage;

  /// No description provided for @exerciseStatsLoadErrorTitle.
  ///
  /// In fr, this message translates to:
  /// **'Impossible de charger les statistiques'**
  String get exerciseStatsLoadErrorTitle;

  /// No description provided for @noSessionsForPeriod.
  ///
  /// In fr, this message translates to:
  /// **'Aucune séance sur cette période.'**
  String get noSessionsForPeriod;

  /// No description provided for @recordsSectionTitle.
  ///
  /// In fr, this message translates to:
  /// **'Records'**
  String get recordsSectionTitle;

  /// No description provided for @recordsByRepsSectionTitle.
  ///
  /// In fr, this message translates to:
  /// **'Records par nombre de reps'**
  String get recordsByRepsSectionTitle;

  /// No description provided for @frequencySectionTitle.
  ///
  /// In fr, this message translates to:
  /// **'Fréquence'**
  String get frequencySectionTitle;

  /// No description provided for @sessionsLabel.
  ///
  /// In fr, this message translates to:
  /// **'Séances'**
  String get sessionsLabel;

  /// No description provided for @perWeekLabel.
  ///
  /// In fr, this message translates to:
  /// **'Par semaine'**
  String get perWeekLabel;

  /// No description provided for @perWeekAverage.
  ///
  /// In fr, this message translates to:
  /// **'{value} en moyenne'**
  String perWeekAverage(String value);

  /// No description provided for @lastTimeLabel.
  ///
  /// In fr, this message translates to:
  /// **'Dernière fois'**
  String get lastTimeLabel;

  /// No description provided for @volumeValueKg.
  ///
  /// In fr, this message translates to:
  /// **'{value} kg'**
  String volumeValueKg(String value);

  /// No description provided for @repsValueShort.
  ///
  /// In fr, this message translates to:
  /// **'{count} reps'**
  String repsValueShort(String count);

  /// No description provided for @repsColumnHeader.
  ///
  /// In fr, this message translates to:
  /// **'Reps'**
  String get repsColumnHeader;

  /// No description provided for @weightColumnHeader.
  ///
  /// In fr, this message translates to:
  /// **'Poids'**
  String get weightColumnHeader;

  /// No description provided for @dateColumnHeader.
  ///
  /// In fr, this message translates to:
  /// **'Date'**
  String get dateColumnHeader;

  /// No description provided for @statsScreenTitle.
  ///
  /// In fr, this message translates to:
  /// **'Stats'**
  String get statsScreenTitle;

  /// No description provided for @statsMusclesTab.
  ///
  /// In fr, this message translates to:
  /// **'Muscles'**
  String get statsMusclesTab;

  /// No description provided for @statsSessionsTab.
  ///
  /// In fr, this message translates to:
  /// **'Séances'**
  String get statsSessionsTab;

  /// No description provided for @statsBodyTab.
  ///
  /// In fr, this message translates to:
  /// **'Corps'**
  String get statsBodyTab;

  /// No description provided for @statsActivityTab.
  ///
  /// In fr, this message translates to:
  /// **'Activité'**
  String get statsActivityTab;

  /// No description provided for @noSessionsYetTitle.
  ///
  /// In fr, this message translates to:
  /// **'Pas encore de séance'**
  String get noSessionsYetTitle;

  /// No description provided for @noSessionsYetMessage.
  ///
  /// In fr, this message translates to:
  /// **'Tes séances terminées apparaîtront ici, semaine par semaine.'**
  String get noSessionsYetMessage;

  /// No description provided for @sessionsLoadErrorTitle.
  ///
  /// In fr, this message translates to:
  /// **'Impossible de charger les séances'**
  String get sessionsLoadErrorTitle;

  /// No description provided for @deleteSessionAction.
  ///
  /// In fr, this message translates to:
  /// **'Supprimer la séance'**
  String get deleteSessionAction;

  /// No description provided for @sessionDeletedMessage.
  ///
  /// In fr, this message translates to:
  /// **'Séance supprimée'**
  String get sessionDeletedMessage;

  /// No description provided for @sessionsPerWeekTitle.
  ///
  /// In fr, this message translates to:
  /// **'Séances par semaine'**
  String get sessionsPerWeekTitle;

  /// No description provided for @noSessionThisWeek.
  ///
  /// In fr, this message translates to:
  /// **'Aucune séance cette semaine.'**
  String get noSessionThisWeek;

  /// No description provided for @otherTemplatesLabel.
  ///
  /// In fr, this message translates to:
  /// **'Autres'**
  String get otherTemplatesLabel;

  /// No description provided for @undoAction.
  ///
  /// In fr, this message translates to:
  /// **'Annuler'**
  String get undoAction;

  /// No description provided for @okAction.
  ///
  /// In fr, this message translates to:
  /// **'OK'**
  String get okAction;

  /// No description provided for @reorderExercisesHint.
  ///
  /// In fr, this message translates to:
  /// **'Glisse les exercices pour changer leur ordre'**
  String get reorderExercisesHint;

  /// No description provided for @reduceTooltip.
  ///
  /// In fr, this message translates to:
  /// **'Réduire'**
  String get reduceTooltip;

  /// No description provided for @noActiveWorkoutTitle.
  ///
  /// In fr, this message translates to:
  /// **'Aucune séance en cours'**
  String get noActiveWorkoutTitle;

  /// No description provided for @finishAction.
  ///
  /// In fr, this message translates to:
  /// **'Terminer'**
  String get finishAction;

  /// No description provided for @discardWorkoutAction.
  ///
  /// In fr, this message translates to:
  /// **'Annuler la séance'**
  String get discardWorkoutAction;

  /// No description provided for @renameWorkoutTitle.
  ///
  /// In fr, this message translates to:
  /// **'Nom de la séance'**
  String get renameWorkoutTitle;

  /// No description provided for @noValidatedSetTitle.
  ///
  /// In fr, this message translates to:
  /// **'Aucune série validée'**
  String get noValidatedSetTitle;

  /// No description provided for @noValidatedSetMessage.
  ///
  /// In fr, this message translates to:
  /// **'Valide au moins une série pour terminer la séance, ou abandonne-la.'**
  String get noValidatedSetMessage;

  /// No description provided for @continueWorkoutAction.
  ///
  /// In fr, this message translates to:
  /// **'Continuer la séance'**
  String get continueWorkoutAction;

  /// No description provided for @abandonAction.
  ///
  /// In fr, this message translates to:
  /// **'Abandonner'**
  String get abandonAction;

  /// No description provided for @unfinishedSetsTitle.
  ///
  /// In fr, this message translates to:
  /// **'Séries inachevées'**
  String get unfinishedSetsTitle;

  /// No description provided for @unfinishedSetsMessageOne.
  ///
  /// In fr, this message translates to:
  /// **'1 série est remplie mais pas validée.'**
  String get unfinishedSetsMessageOne;

  /// No description provided for @unfinishedSetsMessageMany.
  ///
  /// In fr, this message translates to:
  /// **'{count} séries sont remplies mais pas validées.'**
  String unfinishedSetsMessageMany(int count);

  /// No description provided for @discardSetsAction.
  ///
  /// In fr, this message translates to:
  /// **'Jeter'**
  String get discardSetsAction;

  /// No description provided for @completeSetsAction.
  ///
  /// In fr, this message translates to:
  /// **'Compléter'**
  String get completeSetsAction;

  /// No description provided for @finishWorkoutTitle.
  ///
  /// In fr, this message translates to:
  /// **'Terminer la séance ?'**
  String get finishWorkoutTitle;

  /// No description provided for @continueAction.
  ///
  /// In fr, this message translates to:
  /// **'Continuer'**
  String get continueAction;

  /// No description provided for @discardWorkoutTitle.
  ///
  /// In fr, this message translates to:
  /// **'Annuler la séance ?'**
  String get discardWorkoutTitle;

  /// No description provided for @discardWorkoutMessage.
  ///
  /// In fr, this message translates to:
  /// **'La séance et toutes ses séries seront supprimées.'**
  String get discardWorkoutMessage;

  /// No description provided for @exerciseOptionsTooltip.
  ///
  /// In fr, this message translates to:
  /// **'Options de l\'exercice'**
  String get exerciseOptionsTooltip;

  /// No description provided for @replaceExerciseAction.
  ///
  /// In fr, this message translates to:
  /// **'Remplacer l\'exercice'**
  String get replaceExerciseAction;

  /// No description provided for @removeFromWorkoutAction.
  ///
  /// In fr, this message translates to:
  /// **'Retirer de la séance'**
  String get removeFromWorkoutAction;

  /// No description provided for @removeFromTemplateAction.
  ///
  /// In fr, this message translates to:
  /// **'Retirer du modèle'**
  String get removeFromTemplateAction;

  /// No description provided for @addSetAction.
  ///
  /// In fr, this message translates to:
  /// **'Ajouter une série'**
  String get addSetAction;

  /// No description provided for @setColumnHeader.
  ///
  /// In fr, this message translates to:
  /// **'Série'**
  String get setColumnHeader;

  /// No description provided for @previousColumnHeader.
  ///
  /// In fr, this message translates to:
  /// **'Précédent'**
  String get previousColumnHeader;

  /// No description provided for @removeExerciseTitle.
  ///
  /// In fr, this message translates to:
  /// **'Retirer « {name} » ?'**
  String removeExerciseTitle(String name);

  /// No description provided for @removeExerciseMessage.
  ///
  /// In fr, this message translates to:
  /// **'Ses séries seront supprimées de la séance.'**
  String get removeExerciseMessage;

  /// No description provided for @removeAction.
  ///
  /// In fr, this message translates to:
  /// **'Retirer'**
  String get removeAction;

  /// No description provided for @noteHint.
  ///
  /// In fr, this message translates to:
  /// **'Réglage de la machine, sensations…'**
  String get noteHint;

  /// No description provided for @addNoteAction.
  ///
  /// In fr, this message translates to:
  /// **'Ajouter une note'**
  String get addNoteAction;

  /// No description provided for @editNoteAction.
  ///
  /// In fr, this message translates to:
  /// **'Modifier la note'**
  String get editNoteAction;

  /// No description provided for @discardChangesTitle.
  ///
  /// In fr, this message translates to:
  /// **'Abandonner les modifications ?'**
  String get discardChangesTitle;

  /// No description provided for @newTemplateTitle.
  ///
  /// In fr, this message translates to:
  /// **'Nouveau modèle'**
  String get newTemplateTitle;

  /// No description provided for @editTemplateTitle.
  ///
  /// In fr, this message translates to:
  /// **'Modifier le modèle'**
  String get editTemplateTitle;

  /// No description provided for @templateNotFoundTitle.
  ///
  /// In fr, this message translates to:
  /// **'Modèle introuvable'**
  String get templateNotFoundTitle;

  /// No description provided for @templateNameFieldLabel.
  ///
  /// In fr, this message translates to:
  /// **'Nom du modèle'**
  String get templateNameFieldLabel;

  /// No description provided for @templateNameRequiredError.
  ///
  /// In fr, this message translates to:
  /// **'Donne un nom au modèle'**
  String get templateNameRequiredError;

  /// No description provided for @templateNeedsExerciseError.
  ///
  /// In fr, this message translates to:
  /// **'Ajoute au moins un exercice'**
  String get templateNeedsExerciseError;

  /// No description provided for @finishedWorkoutTitle.
  ///
  /// In fr, this message translates to:
  /// **'Séance terminée'**
  String get finishedWorkoutTitle;

  /// No description provided for @durationLabel.
  ///
  /// In fr, this message translates to:
  /// **'Durée'**
  String get durationLabel;

  /// No description provided for @setsLabel.
  ///
  /// In fr, this message translates to:
  /// **'Séries'**
  String get setsLabel;

  /// No description provided for @templateDiffersMessage.
  ///
  /// In fr, this message translates to:
  /// **'La séance diffère du modèle « {name} ».'**
  String templateDiffersMessage(String name);

  /// No description provided for @templateUpdatedMessage.
  ///
  /// In fr, this message translates to:
  /// **'Modèle « {name} » mis à jour'**
  String templateUpdatedMessage(String name);

  /// No description provided for @updateTemplateAction.
  ///
  /// In fr, this message translates to:
  /// **'Mettre à jour le modèle'**
  String get updateTemplateAction;

  /// No description provided for @firstTimeWithExercise.
  ///
  /// In fr, this message translates to:
  /// **'Première fois avec cet exercice'**
  String get firstTimeWithExercise;

  /// No description provided for @totalRepsLabel.
  ///
  /// In fr, this message translates to:
  /// **'Reps au total'**
  String get totalRepsLabel;

  /// No description provided for @totalDurationLabel.
  ///
  /// In fr, this message translates to:
  /// **'Durée totale'**
  String get totalDurationLabel;

  /// No description provided for @lastTimeValueLabel.
  ///
  /// In fr, this message translates to:
  /// **'Dernière fois : {value}'**
  String lastTimeValueLabel(String value);

  /// No description provided for @trendUpLabel.
  ///
  /// In fr, this message translates to:
  /// **'En hausse'**
  String get trendUpLabel;

  /// No description provided for @trendDownLabel.
  ///
  /// In fr, this message translates to:
  /// **'En baisse'**
  String get trendDownLabel;

  /// No description provided for @trendStableLabel.
  ///
  /// In fr, this message translates to:
  /// **'Stable'**
  String get trendStableLabel;

  /// No description provided for @repsUnit.
  ///
  /// In fr, this message translates to:
  /// **'Reps'**
  String get repsUnit;

  /// No description provided for @durationColumnHeader.
  ///
  /// In fr, this message translates to:
  /// **'Durée'**
  String get durationColumnHeader;

  /// No description provided for @cancelCompletionTooltip.
  ///
  /// In fr, this message translates to:
  /// **'Annuler la validation'**
  String get cancelCompletionTooltip;

  /// No description provided for @completeSetTooltip.
  ///
  /// In fr, this message translates to:
  /// **'Valider la série'**
  String get completeSetTooltip;

  /// No description provided for @missingWeightAndRepsError.
  ///
  /// In fr, this message translates to:
  /// **'Saisis le poids et les reps'**
  String get missingWeightAndRepsError;

  /// No description provided for @missingRepsError.
  ///
  /// In fr, this message translates to:
  /// **'Saisis les reps'**
  String get missingRepsError;

  /// No description provided for @missingDurationError.
  ///
  /// In fr, this message translates to:
  /// **'Saisis la durée'**
  String get missingDurationError;

  /// No description provided for @resumeWorkoutTooltip.
  ///
  /// In fr, this message translates to:
  /// **'Reprendre la séance'**
  String get resumeWorkoutTooltip;

  /// No description provided for @restInProgressTooltip.
  ///
  /// In fr, this message translates to:
  /// **'Repos en cours'**
  String get restInProgressTooltip;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en', 'es', 'fr'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return AppLocalizationsEn();
    case 'es':
      return AppLocalizationsEs();
    case 'fr':
      return AppLocalizationsFr();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
