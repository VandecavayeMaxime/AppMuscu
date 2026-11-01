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

  /// No description provided for @templateLimitMessage.
  ///
  /// In fr, this message translates to:
  /// **'Tu as déjà {limit} modèles : débloque la version Pro pour en créer autant que tu veux.'**
  String templateLimitMessage(int limit);

  /// No description provided for @proFeatureTitle.
  ///
  /// In fr, this message translates to:
  /// **'Fonctionnalité Pro'**
  String get proFeatureTitle;

  /// No description provided for @unlockProButton.
  ///
  /// In fr, this message translates to:
  /// **'Débloquer ({price})'**
  String unlockProButton(String price);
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
