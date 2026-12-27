from fractions import Fraction
from types import SimpleNamespace

import numpy as np
import pytest

from scoreux.errors import AnalysisError
from scoreux.video import frames


class FakeFrame:
    width = 32
    height = 24
    rotation = 0
    time_base = Fraction(1, 1000)
    duration = 40

    def __init__(self, pts):
        self.pts = pts

    def to_ndarray(self, format):
        return np.zeros((self.height, self.width, 3), dtype=np.uint8)


class FakeContainer:
    def __init__(self, values, aspect=Fraction(1)):
        self.values = values
        self.streams = SimpleNamespace(
            video=[SimpleNamespace(width=32, height=24, sample_aspect_ratio=aspect, metadata={})]
        )

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def decode(self, stream):
        yield from self.values


@pytest.mark.parametrize(
    "case,code",
    [
        ("missing", "missing_timestamp"),
        ("duplicate", "timestamp_order"),
        ("reversed", "timestamp_order"),
        ("rotated", "rotation"),
        ("aspect", "pixel_aspect"),
        ("duration", "missing_duration"),
        ("resolution", "resolution_change"),
    ],
)
def test_bad_video_metadata_is_rejected(tmp_path, monkeypatch, case, code):
    values = [FakeFrame(100), FakeFrame(140)]
    aspect = Fraction(1)
    if case == "missing":
        values[0].pts = None
    elif case == "duplicate":
        values[1].pts = 100
    elif case == "reversed":
        values[1].pts = 99
    elif case == "rotated":
        values[0].rotation = 90
    elif case == "aspect":
        aspect = Fraction(4, 3)
    elif case == "duration":
        values[-1].duration = 0
    elif case == "resolution":
        values[-1].width = 64
    path = tmp_path / "synthetic_metadata.mp4"
    path.write_bytes(b"synthetic")
    monkeypatch.setattr("scoreux.video.av.open", lambda *a, **kw: FakeContainer(values, aspect))
    with pytest.raises(AnalysisError) as error:
        list(frames(path))
    assert error.value.code == code


def test_nonzero_source_origin_is_preserved(tmp_path, monkeypatch):
    path = tmp_path / "synthetic_metadata.mp4"
    path.write_bytes(b"synthetic")
    monkeypatch.setattr(
        "scoreux.video.av.open", lambda *a, **kw: FakeContainer([FakeFrame(4000), FakeFrame(4040)])
    )
    values = list(frames(path))
    assert values[0].pts == 4000
    assert values[0].timestamp == 0
    assert values[1].timestamp == pytest.approx(0.04)
