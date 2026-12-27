"""Actual model on explicitly synthetic blank footage; not tennis validation."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from scoreux.pipeline import analyze, load_result
from scoreux.schema import Config
from scoreux.video import VideoWriter

root = Path(__file__).resolve().parents[1]
path = root / "data/synthetic_blank_smoke.mp4"
path.parent.mkdir(exist_ok=True)
writer = VideoWriter(path, 640, 360)
for i in range(30):
    picture = Image.new("RGB", (640, 360), (235, 240, 246))
    draw = ImageDraw.Draw(picture)
    draw.text(
        (50, 150), "SYNTHETIC BLANK TEST", font=ImageFont.load_default(size=28), fill=(30, 50, 75)
    )
    draw.text(
        (50, 200),
        "No person / no serve footage",
        font=ImageFont.load_default(size=22),
        fill=(30, 50, 75),
    )
    writer.write(np.asarray(picture), i / 30, 1 / 30)
writer.close()
folder = analyze(path, Config(start_s=0, end_s=1, clip_role="synthetic_test"), root / "results")
result = load_result(folder)
assert result.valid_fraction == 0, "Unexpected pose on synthetic blank input; inspect result."
print(
    f"Synthetic blank smoke passed: {len(result.observations)} frames, "
    f"{result.processing_seconds:.3f}s processing. Output: {folder}"
)
