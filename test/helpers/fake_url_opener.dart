import 'package:app_muscu/core/platform/url_opener.dart';

/// Faux ouvreur de lien : n'ouvre rien, note juste les URI demandées.
class FakeUrlOpener implements UrlOpener {
  final List<Uri> opened = [];

  @override
  Future<void> open(Uri uri) async {
    opened.add(uri);
  }
}
