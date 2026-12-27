import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .measurement import point_reasons


def annotate(rgb, observation, config):
    image = Image.fromarray(rgb)
    draw = ImageDraw.Draw(image)
    w, h = image.size
    m = observation.measurement
    if observation.pose_count == 1 and len(observation.landmarks) == 33:
        points = observation.landmarks
        connections = [
            (0, 1),
            (1, 2),
            (2, 3),
            (3, 7),
            (0, 4),
            (4, 5),
            (5, 6),
            (6, 8),
            (9, 10),
            (11, 12),
            (11, 13),
            (13, 15),
            (15, 17),
            (15, 19),
            (15, 21),
            (17, 19),
            (12, 14),
            (14, 16),
            (16, 18),
            (16, 20),
            (16, 22),
            (18, 20),
            (11, 23),
            (12, 24),
            (23, 24),
            (23, 25),
            (25, 27),
            (27, 29),
            (29, 31),
            (27, 31),
            (24, 26),
            (26, 28),
            (28, 30),
            (30, 32),
            (28, 32),
        ]

        def pixel(p):
            return round(p.x * w), round(p.y * h)

        for a, b in connections:
            if not point_reasons([points[a], points[b]], config):
                draw.line([pixel(points[a]), pixel(points[b])], fill=(20, 170, 130), width=3)
        for p in points:
            if not (0 <= p.x <= 1 and 0 <= p.y <= 1):
                continue
            x, y = pixel(p)
            if point_reasons([p], config):
                draw.line((x - 3, y - 3, x + 3, y + 3), fill=(240, 160, 40), width=2)
                draw.line((x - 3, y + 3, x + 3, y - 3), fill=(240, 160, 40), width=2)
            else:
                draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(20, 170, 130))
    lines = [
        f"Frame {observation.frame_index} | {observation.timestamp_s:.3f}s | "
        + (
            "FULL CLIP"
            if config.segment_selection == "automatic_full_clip"
            else "PREPARATION"
            if observation.in_preparation
            else "PLAYBACK"
        ),
        f"Selected {config.side} knee: {m.flexion_deg:.1f} deg"
        if m.valid
        else "WITHHELD: " + ", ".join(m.reasons),
    ]
    if config.segment_selection == "automatic_full_clip":
        lines = lines[:1] + ["Whole-body tracking | green: tracked | amber x: uncertain"]
    if config.clip_role == "synthetic_test":
        lines.append("SYNTHETIC TEST - NOT A TENNIS ANALYSIS")
    font = ImageFont.load_default(size=max(10, min(22, w // 35)))
    for i, line in enumerate(lines):
        draw.text(
            (8, 8 + i * 27), line, font=font, fill="white", stroke_width=2, stroke_fill="black"
        )
    return np.asarray(image)
