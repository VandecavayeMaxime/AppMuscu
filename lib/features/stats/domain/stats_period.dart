/// Périodes proposées par les statistiques. Chaque écran n'en montre que
/// quelques-unes (fiche exercice : 3 mois, 1 an, tout). Libellé traduit
/// (D64) : voir `.label(context)`, l'extension de
/// `presentation/exercise_stats_labels.dart`.
enum StatsPeriod {
  days7,
  days30,
  month1,
  months3,
  year1,
  all;

  /// Début de la période qui se termine aujourd'hui (à minuit), `null` pour
  /// « Tout ». « 7 j » = aujourd'hui et les 6 jours d'avant (RG-17).
  ///
  /// Les dates sont construites jour par jour (`DateTime(année, mois, jour)`)
  /// plutôt qu'en retirant des durées : un jour de changement d'heure dure
  /// 23 ou 25 heures. Dart accepte les jours et mois hors limites
  /// (le « 0 septembre » est le 31 août).
  DateTime? start(DateTime now) => switch (this) {
    days7 => DateTime(now.year, now.month, now.day - 6),
    days30 => DateTime(now.year, now.month, now.day - 29),
    month1 => DateTime(now.year, now.month - 1, now.day),
    months3 => DateTime(now.year, now.month - 3, now.day),
    year1 => DateTime(now.year - 1, now.month, now.day),
    all => null,
  };
}
