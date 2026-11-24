import 'package:app_muscu/core/database/seed/exercise_media.dart';
import 'package:app_muscu/features/exercises/presentation/exercise_media_view.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

// N'importe quelle image réellement présente dans les assets suffit ici.
const _asset =
    'assets/exercises/images/509d3ccf-bf4e-411b-a5db-2d2e491f586c.webp';

Future<double> _frameAspect(WidgetTester tester, ExerciseMedia? media) async {
  await tester.pumpWidget(
    MaterialApp(home: Scaffold(body: ExerciseMediaView(media))),
  );
  return tester.widget<AspectRatio>(find.byType(AspectRatio)).aspectRatio;
}

void main() {
  testWidgets('une mini-vidéo 3D impose son format au cadre (D66)', (
    tester,
  ) async {
    final aspect = await _frameAspect(
      tester,
      const ExerciseMedia(
        imageAsset: _asset,
        animationAsset: _asset,
        animationAspectRatio: 1,
      ),
    );
    expect(aspect, 1);
  });

  testWidgets('une image fixe ou rien : cadre en 16:9', (tester) async {
    expect(
      await _frameAspect(tester, const ExerciseMedia(imageAsset: _asset)),
      16 / 9,
    );
    expect(await _frameAspect(tester, null), 16 / 9);
  });
}
