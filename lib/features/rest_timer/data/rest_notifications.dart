import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:timezone/timezone.dart' as tz;

import '../../../core/utils/date_format.dart';

/// Notification de fin de repos (RT-05). Les tests la remplacent par une
/// fausse implémentation qui se contente de noter les appels.
final restNotificationsProvider = Provider<RestNotifications>(
  (ref) => LocalRestNotifications(),
);

abstract interface class RestNotifications {
  /// Demande l'autorisation d'afficher des notifications (Android 13+).
  Future<void> requestPermission();

  /// Programme la notification « Repos terminé » à l'heure [at], avec ou
  /// sans son et vibration (ST-02).
  Future<void> scheduleRestEnd(
    DateTime at, {
    required String nextExercise,
    bool sound = true,
    bool vibration = true,
  });

  /// Annule la notification programmée, s'il y en a une.
  Future<void> cancelRestEnd();

  /// Appelle [onTap] quand on touche la notification (RT-10), y compris si
  /// c'est ce geste qui a lancé l'app.
  Future<void> listenToTaps(void Function() onTap);
}

/// Implémentation réelle, avec flutter_local_notifications.
///
/// La notification s'affiche que l'app soit ouverte ou non : avec le son et
/// la vibration du téléphone (sauf si on les coupe dans les réglages), elle
/// prévient dans les deux cas.
class LocalRestNotifications implements RestNotifications {
  final _plugin = FlutterLocalNotificationsPlugin();
  Future<void>? _initialization;
  void Function()? _onTap;

  /// Toujours le même identifiant : programmer un nouveau repos remplace
  /// la notification précédente.
  static const _restEndId = 1;

  /// Android fige le son et la vibration d'un « canal » de notifications à
  /// sa création : il faut donc un canal par combinaison (ST-02). Noms et
  /// description dans la langue choisie (D64) : ce code tourne hors de
  /// l'arbre Flutter (pas de `BuildContext`), d'où `currentLanguageCode`
  /// plutôt que `AppLocalizations.of(context)`.
  static NotificationDetails _details({
    required bool sound,
    required bool vibration,
  }) {
    final names = switch (currentLanguageCode) {
      'en' => (
        both: 'Rest finished',
        sound: 'Rest finished (sound only)',
        vibration: 'Rest finished (vibration only)',
        silent: 'Rest finished (silent)',
        description: 'Notifies when the rest time is over',
      ),
      'es' => (
        both: 'Fin del descanso',
        sound: 'Fin del descanso (solo sonido)',
        vibration: 'Fin del descanso (solo vibración)',
        silent: 'Fin del descanso (silencioso)',
        description: 'Avisa cuando se acaba el tiempo de descanso',
      ),
      _ => (
        both: 'Fin du repos',
        sound: 'Fin du repos (son seul)',
        vibration: 'Fin du repos (vibration seule)',
        silent: 'Fin du repos (silencieuse)',
        description: 'Prévient quand le temps de repos est écoulé',
      ),
    };
    final (channelId, channelName) = switch ((sound, vibration)) {
      (true, true) => ('rest_timer', names.both),
      (true, false) => ('rest_timer_sound', names.sound),
      (false, true) => ('rest_timer_vibration', names.vibration),
      (false, false) => ('rest_timer_silent', names.silent),
    };
    return NotificationDetails(
      android: AndroidNotificationDetails(
        channelId,
        channelName,
        channelDescription: names.description,
        importance: Importance.max,
        priority: Priority.high,
        icon: 'ic_stat_rest',
        playSound: sound,
        enableVibration: vibration,
      ),
    );
  }

  AndroidFlutterLocalNotificationsPlugin? get _android => _plugin
      .resolvePlatformSpecificImplementation<
        AndroidFlutterLocalNotificationsPlugin
      >();

  Future<void> _ensureInitialized() => _initialization ??= _plugin
      .initialize(
        settings: const InitializationSettings(
          android: AndroidInitializationSettings('ic_stat_rest'),
        ),
        // Notification touchée pendant que l'app tourne (même en arrière-plan).
        onDidReceiveNotificationResponse: (_) => _onTap?.call(),
      )
      .then((_) {});

  @override
  Future<void> requestPermission() async {
    await _ensureInitialized();
    await _android?.requestNotificationsPermission();
  }

  @override
  Future<void> scheduleRestEnd(
    DateTime at, {
    required String nextExercise,
    bool sound = true,
    bool vibration = true,
  }) async {
    try {
      await _ensureInitialized();
      // À la seconde près si les alarmes exactes sont permises, sinon
      // « à peu près » (Android peut alors retarder un peu la notification).
      final exact = await _android?.canScheduleExactNotifications() ?? false;
      await _plugin.zonedSchedule(
        id: _restEndId,
        // Heure absolue exprimée en UTC : pas besoin du fuseau du téléphone.
        scheduledDate: tz.TZDateTime.from(at.toUtc(), tz.UTC),
        notificationDetails: _details(sound: sound, vibration: vibration),
        androidScheduleMode: exact
            ? AndroidScheduleMode.exactAllowWhileIdle
            : AndroidScheduleMode.inexactAllowWhileIdle,
        title: switch (currentLanguageCode) {
          'en' => 'Rest finished',
          'es' => 'Descanso terminado',
          _ => 'Repos terminé',
        },
        body: switch (currentLanguageCode) {
          'en' => 'Next exercise: $nextExercise',
          'es' => 'Siguiente ejercicio: $nextExercise',
          _ => 'Prochaine série : $nextExercise',
        },
      );
    } catch (error) {
      // Le minuteur reste visible dans l'app même sans notification.
      debugPrint('Notification de repos impossible : $error');
    }
  }

  @override
  Future<void> listenToTaps(void Function() onTap) async {
    _onTap = onTap;
    try {
      await _ensureInitialized();
      // App fermée : c'est le toucher de la notification qui l'a lancée.
      final launch = await _plugin.getNotificationAppLaunchDetails();
      if (launch?.didNotificationLaunchApp ?? false) onTap();
    } catch (error) {
      debugPrint('Écoute des notifications impossible : $error');
    }
  }

  @override
  Future<void> cancelRestEnd() async {
    try {
      await _ensureInitialized();
      await _plugin.cancel(id: _restEndId);
    } catch (error) {
      debugPrint('Annulation de la notification impossible : $error');
    }
  }
}
