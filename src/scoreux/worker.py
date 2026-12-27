"""Internal local pipe protocol. Never imports PyAV or the viewer."""

import json
import sys

import numpy as np


def send(message):
    print(json.dumps(message, allow_nan=False), flush=True)


def main():
    try:
        import mediapipe as mp

        options = mp.tasks.vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_path=sys.argv[1], delegate=mp.tasks.BaseOptions.Delegate.CPU
            ),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_poses=2,
            min_pose_detection_confidence=0.5,
            min_pose_presence_confidence=0.5,
            min_tracking_confidence=0.5,
            output_segmentation_masks=False,
        )
        with mp.tasks.vision.PoseLandmarker.create_from_options(options) as model:
            send({"ready": True})
            while header := sys.stdin.buffer.readline():
                h, w, timestamp = json.loads(header)
                if not (0 < h * w <= 3840 * 2160):
                    raise ValueError("Invalid worker frame dimensions")
                raw = sys.stdin.buffer.read(h * w * 3)
                rgb = np.frombuffer(raw, dtype=np.uint8).reshape(h, w, 3)
                result = model.detect_for_video(
                    mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), timestamp
                )
                count = len(result.pose_landmarks)
                points = result.pose_landmarks[0] if count == 1 else []
                send(
                    {
                        "count": count,
                        "landmarks": [
                            {"x": p.x, "y": p.y, "visibility": p.visibility, "presence": p.presence}
                            for p in points
                        ],
                    }
                )
    except Exception as exc:
        send({"error": str(exc)})
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
