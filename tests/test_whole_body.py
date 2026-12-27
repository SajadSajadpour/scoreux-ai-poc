import pytest
from scoreux.measurement import measure_all
from scoreux.schema import Config, Landmark, Observation


def test_independent_joints_and_signed_axes():
    p = [Landmark(x=0.5, y=0.5, visibility=1, presence=1) for _ in range(33)]
    for i, xy in {
        11: (0.3, 0.2),
        12: (0.7, 0.2),
        13: (0.3, 0.4),
        15: (0.5, 0.4),
        23: (0.3, 0.5),
        24: (0.7, 0.5),
        25: (0.3, 0.7),
        27: (0.3, 0.9),
        26: (0.7, 0.7),
        28: (0.9, 0.7),
    }.items():
        p[i] = Landmark(x=xy[0], y=xy[1], visibility=1, presence=1)
    cfg = Config(start_s=0, end_s=1)
    values = measure_all(p, 1, 1000, 500, cfg)
    assert values["left_knee"].value_deg == pytest.approx(0)
    assert values["right_knee"].value_deg == pytest.approx(90)
    assert values["left_elbow"].value_deg == pytest.approx(90)
    assert values["trunk_lean"].value_deg == pytest.approx(0)
    assert values["shoulder_tilt"].value_deg == pytest.approx(0)
    p[27].visibility = 0.1
    values = measure_all(p, 1, 1000, 500, cfg)
    assert not values["left_knee"].valid
    assert values["right_knee"].valid and values["left_elbow"].valid
    p[12].y = 0.4
    assert measure_all(p, 1, 1000, 500, cfg)["shoulder_tilt"].value_deg == pytest.approx(
        14.0362434679
    )


def test_missing_and_playback_bounds():
    assert all(
        v.value_deg is None
        for v in measure_all([], 0, 100, 100, Config(start_s=0, end_s=1)).values()
    )
    with pytest.raises(ValueError):
        Config(start_s=1, end_s=3, playback_start_s=2, playback_end_s=4)


def test_legacy_observation_loads():
    obs = Observation(
        frame_index=0,
        source_pts=0,
        time_base="1/25",
        timestamp_s=0,
        inference_timestamp_ms=0,
        pose_count=0,
        landmarks=[],
        measurement={"valid": False, "reasons": ["no_pose"]},
    )
    assert obs.measurements == {}
