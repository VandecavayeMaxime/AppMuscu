import 'date_format.dart';

/// Jour relatif à aujourd'hui, dans la langue choisie (D64) : « Aujourd'hui »,
/// « Hier », « Il y a 3 jours », « Il y a 2 semaines », « Il y a 4 mois »,
/// « Il y a 1 an ».
String formatRelativeDay(DateTime date, DateTime now) {
  // On compare des jours du calendrier, pas des durées : hier à 23 h, c'est
  // « Hier » même s'il est minuit et quart.
  final today = DateTime(now.year, now.month, now.day);
  final day = DateTime(date.year, date.month, date.day);
  // Arrondi : un jour de changement d'heure dure 23 ou 25 heures.
  final days = (today.difference(day).inHours / 24).round();

  switch (currentLanguageCode) {
    case 'en':
      if (days <= 0) return 'Today';
      if (days == 1) return 'Yesterday';
      if (days < 7) return '$days days ago';
      if (days < 30) return _ago(days ~/ 7, 'week', 'weeks');
      if (days < 365) return '${days ~/ 30} months ago';
      return _ago(days ~/ 365, 'year', 'years');
    case 'es':
      if (days <= 0) return 'Hoy';
      if (days == 1) return 'Ayer';
      if (days < 7) return 'Hace $days días';
      if (days < 30) return _hace(days ~/ 7, 'semana', 'semanas');
      if (days < 365) return 'Hace ${days ~/ 30} meses';
      return _hace(days ~/ 365, 'año', 'años');
    default:
      if (days <= 0) return "Aujourd'hui";
      if (days == 1) return 'Hier';
      if (days < 7) return 'Il y a $days jours';
      if (days < 30) return _ilYA(days ~/ 7, 'semaine', 'semaines');
      if (days < 365) return 'Il y a ${days ~/ 30} mois';
      return _ilYA(days ~/ 365, 'an', 'ans');
  }
}

String _ilYA(int count, String singular, String plural) =>
    'Il y a $count ${count == 1 ? singular : plural}';

String _ago(int count, String singular, String plural) =>
    '$count ${count == 1 ? singular : plural} ago';

String _hace(int count, String singular, String plural) =>
    'Hace $count ${count == 1 ? singular : plural}';
