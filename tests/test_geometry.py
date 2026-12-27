import pytest
from pydantic import ValidationError

from scoreux.measurement import measure
from scoreux.schema import Config, Landmark, Measurement


def pose(points):
    values = [Landmark(x=0.5, y=0.5, visibility=1, presence=1) for _ in range(33)]
    for index, (x, y) in zip((23, 25, 27), points):
        values[index] = Landmark(x=x, y=y, visibility=1, presence=1)
    return values


CFG = Config(start_s=0, end_s=1)


@pytest.mark.parametrize(
    "points, expected",
    [([(0.5, 0.2), (0.5, 0.5), (0.5, 0.8)], 0), ([(0.2, 0.5), (0.5, 0.5), (0.5, 0.8)], 90)],
)
def test_known_angles(points, expected):
    assert measure(pose(points), 1, 1000, 500, CFG).flexion_deg == pytest.approx(expected)


def test_aspect_ratio_correction():
    # In pixels vectors are (-100,-100), (100,-100): 90 degrees.
    p = pose([(0.4, 0.3), (0.5, 0.5), (0.6, 0.3)])
    assert measure(p, 1, 1000, 500, CFG).flexion_deg == pytest.approx(90)


@pytest.mark.parametrize(
    "field,value,reason",
    [
        ("visibility", 0.69, "low_visibility"),
        ("presence", 0.69, "low_presence"),
        ("x", 1.2, "outside_frame"),
    ],
)
def test_quality_withheld(field, value, reason):
    p = pose([(0.5, 0.2), (0.5, 0.5), (0.5, 0.8)])
    setattr(p[25], field, value)
    m = measure(p, 1, 1000, 500, CFG)
    assert m.flexion_deg is None and reason in m.reasons and not m.valid


@pytest.mark.parametrize("count,reason", [(0, "no_pose"), (2, "multiple_people")])
def test_missing_people(count, reason):
    assert measure([], count, 1000, 500, CFG).reasons == [reason]


def test_degenerate_and_side():
    p = pose([(0.5, 0.5)] * 3)
    assert "degenerate_or_short_limb" in measure(p, 1, 1000, 500, CFG).reasons
    assert not measure([], 1, 100, 100, CFG).valid
    right = CFG.model_copy(update={"side": "right"})
    assert not measure(pose([(0.5, 0.2), (0.5, 0.5), (0.5, 0.8)]), 1, 1000, 500, right).valid


@pytest.mark.parametrize(
    "kwargs",
    [
        {"start_s": 2, "end_s": 1},
        {"start_s": 0, "end_s": 16},
        {"start_s": float("nan"), "end_s": 1},
    ],
)
def test_bad_config(kwargs):
    with pytest.raises(ValidationError):
        Config(**kwargs)


def test_schema_prevents_fabricated_missing_value():
    with pytest.raises(ValidationError):
        Measurement(valid=False, flexion_deg=0, reasons=["no_pose"])
