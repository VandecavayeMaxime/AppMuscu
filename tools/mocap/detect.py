"""Détection du squelette sur une vidéo (MediaPipe Pose, en local).

    .venv/Scripts/python detect.py <video> <dossier de sortie>

Écrit dans le dossier :
  - pose.json : par image, 33 points « monde » (mètres, origine entre les hanches)
    et 33 points « image » (0..1), avec leur visibilité ;
  - overlay.mp4 : la vidéo avec le squelette détecté dessiné par-dessus ;
  - sheet.jpg : planche de 12 images de l'aperçu (pour juger d'un coup d'œil).
"""
import json
import sys
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision

MODEL = Path(__file__).parent / "models" / "pose_landmarker_heavy.task"

# liaisons dessinées (indices MediaPipe)
BONES = [(11, 12), (11, 13), (13, 15), (12, 14), (14, 16), (11, 23), (12, 24), (23, 24),
         (23, 25), (25, 27), (24, 26), (26, 28), (0, 11), (0, 12)]


def main():
    video, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    opts = vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL)),
        running_mode=vision.RunningMode.VIDEO, num_poses=1,
        min_pose_detection_confidence=0.3, min_tracking_confidence=0.3)
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    w, h = int(cap.get(3)), int(cap.get(4))
    writer = cv2.VideoWriter(str(out / "overlay.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    frames, previews = [], []
    with vision.PoseLandmarker.create_from_options(opts) as det:
        i = 0
        while True:
            ok, img = cap.read()
            if not ok:
                break
            res = det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,
                                                data=cv2.cvtColor(img, cv2.COLOR_BGR2RGB)),
                                       int(i * 1000 / fps))
            rec = {"t": i / fps, "world": None, "image": None}
            if res.pose_world_landmarks:
                rec["world"] = [[p.x, p.y, p.z, p.visibility] for p in res.pose_world_landmarks[0]]
                rec["image"] = [[p.x, p.y, p.visibility] for p in res.pose_landmarks[0]]
                pts = [(int(p[0] * w), int(p[1] * h), p[2]) for p in rec["image"]]
                for a, b in BONES:
                    vis = min(pts[a][2], pts[b][2])
                    col = (0, 255, 0) if vis > 0.6 else (0, 165, 255) if vis > 0.3 else (0, 0, 255)
                    cv2.line(img, pts[a][:2], pts[b][:2], col, 3)
            cv2.putText(img, "%.1fs" % rec["t"], (10, 30), 0, 1, (0, 0, 255), 2)
            writer.write(img)
            previews.append(img)
            frames.append(rec)
            i += 1
    writer.release()
    (out / "pose.json").write_text(json.dumps({"fps": fps, "size": [w, h], "frames": frames}))
    idx = np.linspace(0, len(previews) - 1, 12).astype(int)
    tiles = [cv2.resize(previews[k], (400, int(400 * h / w))) for k in idx]
    cv2.imwrite(str(out / "sheet.jpg"), np.vstack([np.hstack(tiles[k:k + 4]) for k in range(0, 12, 4)]))
    found = sum(1 for f in frames if f["world"])
    print(f"{found}/{len(frames)} images avec un squelette, {fps:.1f} i/s")


if __name__ == "__main__":
    main()
