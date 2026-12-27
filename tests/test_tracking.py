import numpy as np
import pytest
from scoreux.errors import AnalysisError
from scoreux.schema import Config, Landmark
from scoreux.tracking import PoseStabilizer
from scoreux.measurement import measure_all


def pose(x=0.5, y=0.5):
    return [Landmark(x=x, y=y, visibility=1, presence=1) for _ in range(33)]


def cfg(**kwargs):
    return Config(start_s=0, end_s=1, **kwargs)


def test_stationary_jitter_is_reduced():
    stabilizer = PoseStabilizer(1920, 1080, cfg())
    raw = 0.5 + np.random.default_rng(2).normal(0, 0.003, 100)
    filtered = [stabilizer.update(pose(float(x)), 1, i / 25)[0][0].x for i, x in enumerate(raw)]
    assert np.std(filtered[10:]) < 0.65 * np.std(raw[10:])


def test_fast_motion_responds_faster_than_fixed_low_pass():
    dynamic = PoseStabilizer(1000, 1000, cfg())
    fixed = PoseStabilizer(1000, 1000, cfg(smoothing_beta=0))
    dynamic.update(pose(0.2), 1, 0)
    fixed.update(pose(0.2), 1, 0)
    d = dynamic.update(pose(0.35), 1, 0.04)[0][0].x
    f = fixed.update(pose(0.35), 1, 0.04)[0][0].x
    assert 0.2 < f < d < 0.35


def test_isolated_jump_is_withheld_without_mutating_raw():
    stabilizer = PoseStabilizer(1000, 1000, cfg())
    stabilizer.update(pose(0.1), 1, 0)
    raw = pose(0.9)
    filtered, events = stabilizer.update(raw, 1, 0.04)
    assert filtered[25].tracking_reasons == ["temporal_jump"]
    assert events["jump_withheld"] == 33
    assert raw[25].visibility == 1
    m = measure_all(filtered, 1, 1000, 1000, cfg())
    assert not m["left_knee"].valid and "temporal_jump" in m["left_knee"].reasons
    recovered, _ = stabilizer.update(pose(0.11), 1, 0.08)
    assert recovered[25].visibility == 1 and recovered[25].x < 0.12


def test_sustained_location_can_reacquire():
    stabilizer = PoseStabilizer(1000, 1000, cfg())
    stabilizer.update(pose(0.1), 1, 0)
    stabilizer.update(pose(0.9), 1, 0.04)
    filtered, events = stabilizer.update(pose(0.91), 1, 0.08)
    assert events["reacquired"] == 33
    assert filtered[0].x == pytest.approx(0.91)


def test_confidence_and_missing_data_reset_without_filling():
    stabilizer = PoseStabilizer(1000, 1000, cfg())
    stabilizer.update(pose(0.1), 1, 0)
    low = pose(0.7)
    low[25].visibility = 0.1
    filtered, _ = stabilizer.update(low, 1, 0.04)
    assert filtered[25].x == 0.7 and filtered[25].tracking_reasons == ["low_visibility"]
    recovered, _ = stabilizer.update(pose(0.7), 1, 0.08)
    assert recovered[25].x == pytest.approx(0.7)
    assert stabilizer.update([], 0, 0.12)[0] == []
    assert stabilizer.update(pose(0.9), 1, 0.16)[0][0].x == pytest.approx(0.9)


def test_time_gap_and_timestamp_order():
    stabilizer = PoseStabilizer(1000, 500, cfg())
    stabilizer.update(pose(0.1), 1, 0)
    points, events = stabilizer.update(pose(0.9), 1, 0.5)
    assert events["gap_reset"] == 33 and points[0].x == pytest.approx(0.9)
    with pytest.raises(AnalysisError):
        stabilizer.update(pose(), 1, 0.5)


def test_variable_frame_intervals_change_filter_response():
    short = PoseStabilizer(1000, 500, cfg(smoothing_beta=0))
    long = PoseStabilizer(1000, 500, cfg(smoothing_beta=0))
    short.update(pose(0.5), 1, 0)
    long.update(pose(0.5), 1, 0)
    assert short.update(pose(0.51), 1, 0.02)[0][0].x < long.update(pose(0.51), 1, 0.1)[0][0].x
