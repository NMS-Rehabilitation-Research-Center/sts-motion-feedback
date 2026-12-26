import math

from stsapp.core.geometry import MovingAverageFilter, derivatives, trunk_angle


def test_upright_trunk_angle_is_zero():
    assert math.isclose(trunk_angle(0.5, 0.2, 0.5, 0.8), 0.0, abs_tol=1e-9)


def test_forward_flexion_is_positive():
    angle = trunk_angle(0.7, 0.3, 0.5, 0.8)
    assert angle > 0


def test_moving_average_reduces_noise():
    filter = MovingAverageFilter(window=3)
    assert filter.update(10.0) == 10.0
    assert filter.update(20.0) == 15.0
    assert filter.update(30.0) == 20.0


def test_derivatives_use_real_timestamp_deltas():
    velocities, accelerations = derivatives([0.0, 10.0, 20.0], [0.0, 100.0, 200.0])
    assert math.isclose(velocities[1], 100.0)
    assert math.isclose(accelerations[2], 0.0)
