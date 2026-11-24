// Dates pour les statistiques, dans la langue choisie (D64). Pas de paquet
// de traduction : quelques tableaux par langue suffisent.

/// Langue courante (D64), tenue à jour par `app.dart` à chaque changement de
/// réglage : ces fonctions sont pures (pas de `BuildContext`), utilisées
/// jusque dans `domain/`.
String currentLanguageCode = 'fr';

const _monthsByLanguage = {
  'fr': [
    'janvier',
    'février',
    'mars',
    'avril',
    'mai',
    'juin',
    'juillet',
    'août',
    'septembre',
    'octobre',
    'novembre',
    'décembre',
  ],
  'en': [
    'January',
    'February',
    'March',
    'April',
    'May',
    'June',
    'July',
    'August',
    'September',
    'October',
    'November',
    'December',
  ],
  'es': [
    'enero',
    'febrero',
    'marzo',
    'abril',
    'mayo',
    'junio',
    'julio',
    'agosto',
    'septiembre',
    'octubre',
    'noviembre',
    'diciembre',
  ],
};

const _shortMonthsByLanguage = {
  'fr': [
    'janv.',
    'févr.',
    'mars',
    'avr.',
    'mai',
    'juin',
    'juil.',
    'août',
    'sept.',
    'oct.',
    'nov.',
    'déc.',
  ],
  'en': [
    'Jan',
    'Feb',
    'Mar',
    'Apr',
    'May',
    'Jun',
    'Jul',
    'Aug',
    'Sep',
    'Oct',
    'Nov',
    'Dec',
  ],
  'es': [
    'ene.',
    'feb.',
    'mar.',
    'abr.',
    'may.',
    'jun.',
    'jul.',
    'ago.',
    'sept.',
    'oct.',
    'nov.',
    'dic.',
  ],
};

const _shortWeekdaysByLanguage = {
  'fr': ['lun.', 'mar.', 'mer.', 'jeu.', 'ven.', 'sam.', 'dim.'],
  'en': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
  'es': ['lun.', 'mar.', 'mié.', 'jue.', 'vie.', 'sáb.', 'dom.'],
};

const _weekdaysByLanguage = {
  'fr': [
    'Lundi',
    'Mardi',
    'Mercredi',
    'Jeudi',
    'Vendredi',
    'Samedi',
    'Dimanche',
  ],
  'en': [
    'Monday',
    'Tuesday',
    'Wednesday',
    'Thursday',
    'Friday',
    'Saturday',
    'Sunday',
  ],
  'es': [
    'Lunes',
    'Martes',
    'Miércoles',
    'Jueves',
    'Viernes',
    'Sábado',
    'Domingo',
  ],
};

const _weekOfByLanguage = {
  'fr': 'Semaine du',
  'en': 'Week of',
  'es': 'Semana del',
};

const _toByLanguage = {'fr': 'au', 'en': 'to', 'es': 'al'};

List<String> get _months => _monthsByLanguage[currentLanguageCode]!;
List<String> get _shortMonths => _shortMonthsByLanguage[currentLanguageCode]!;
List<String> get _shortWeekdays =>
    _shortWeekdaysByLanguage[currentLanguageCode]!;
List<String> get _weekdays => _weekdaysByLanguage[currentLanguageCode]!;

/// « 1er » pour le premier du mois en français, sinon le numéro seul.
String _day(DateTime date) =>
    date.day == 1 && currentLanguageCode == 'fr' ? '1er' : '${date.day}';

/// Mois abrégé : `'sept.'`.
String formatShortMonth(DateTime date) => _shortMonths[date.month - 1];

/// Jour et mois abrégé : `'12 sept.'`.
String formatDayMonth(DateTime date) =>
    '${_day(date)} ${formatShortMonth(date)}';

/// Jour, mois abrégé et année : `'12 sept. 2026'`.
String formatDayMonthYear(DateTime date) =>
    '${formatDayMonth(date)} ${date.year}';

/// Jour de la semaine complet, jour, mois complet et année (NU-03) :
/// `'Lundi 8 octobre 2026'`.
String formatFullDate(DateTime date) =>
    '${_weekdays[date.weekday - 1]} ${_day(date)} ${_months[date.month - 1]} '
    '${date.year}';

/// Jour de la semaine abrégé et numéro du jour : `'lun. 21'`.
String formatWeekday(DateTime date) =>
    '${_shortWeekdays[date.weekday - 1]} ${_day(date)}';

/// Titre d'une semaine, d'après son lundi : `'Semaine du 21 septembre'`.
String formatWeekOf(DateTime monday) =>
    '${_weekOfByLanguage[currentLanguageCode]} ${_day(monday)} '
    '${_months[monday.month - 1]}';

/// Semaine complète (lundi à dimanche), d'après son lundi : `'22 au 28
/// septembre'`, ou `'29 septembre au 5 octobre'` à cheval sur deux mois.
String formatWeekRange(DateTime monday) {
  final sunday = DateTime(monday.year, monday.month, monday.day + 6);
  final to = _toByLanguage[currentLanguageCode];
  if (monday.month == sunday.month && monday.year == sunday.year) {
    return '${_day(monday)} $to ${_day(sunday)} ${_months[monday.month - 1]}';
  }
  String full(DateTime date) {
    final year = date.year != monday.year ? ' ${date.year}' : '';
    return '${_day(date)} ${_months[date.month - 1]}$year';
  }

  return '${full(monday)} $to ${full(sunday)}';
}
