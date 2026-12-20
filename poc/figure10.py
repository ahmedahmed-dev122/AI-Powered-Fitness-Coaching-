"""Reproduce Figure 10. From poc/ run python fetch.py then python figure10.py."""
import argparse
from pathlib import Path

import cv2
import mediapipe as mp

vision = mp.tasks.vision


def render(root, clip, target, output):
    options = vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(root / "model.task")),
        running_mode=vision.RunningMode.VIDEO,
    )
    video = cv2.VideoCapture(str(root / f"{clip}.mp4"))
    try:
        fps = video.get(cv2.CAP_PROP_FPS)
        if not video.isOpened() or fps <= 0:
            raise ValueError(f"Cannot read clip {clip}. Run fetch.py first.")
        # Replay from frame zero to preserve the PoC's tracking history.
        with vision.PoseLandmarker.create_from_options(options) as model:
            for index in range(target + 1):
                ok, frame = video.read()
                if not ok:
                    raise ValueError(f"Missing frame {index} in clip {clip}")
                image = mp.Image(image_format=mp.ImageFormat.SRGB,
                                 data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                result = model.detect_for_video(image, round(index * 1000 / fps))
    finally:
        video.release()

    if not result.pose_landmarks or len(result.pose_landmarks[0]) != 33:
        raise ValueError(f"Expected 33 landmarks on clip {clip}, frame {target}")
    h, w = frame.shape[:2]
    points = [(round(p.x * w), round(p.y * h)) for p in result.pose_landmarks[0]]
    visible = sum(0 <= x < w and 0 <= y < h for x, y in points)
    print(f"Clip {clip}, frame {target}: {visible}/33 within the image")

    # OpenCV clips out-of-frame predictions without shifting them to the border.
    ink = (43, 26, 9)
    for width, color in [(15, ink), (9, (225, 252, 15))]:
        for edge in vision.PoseLandmarksConnections.POSE_LANDMARKS:
            thickness = width if edge.start >= 11 else width // 2
            cv2.line(frame, points[edge.start], points[edge.end], color,
                     thickness, cv2.LINE_AA)
    for index, xy in enumerate(points):
        radius = 7 if index < 11 else 13
        cv2.circle(frame, xy, radius + 4, ink, -1, cv2.LINE_AA)
        cv2.circle(frame, xy, radius, (35, 210, 255), -1, cv2.LINE_AA)
    if not cv2.imwrite(str(output), frame):
        raise OSError(f"Could not save {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, default=Path("inputs"))
    parser.add_argument("--out", type=Path, default=Path("evidence/figure10"))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    render(args.inputs, 1, 0, args.out / "side.png")
    render(args.inputs, 10, 24, args.out / "front.png")
