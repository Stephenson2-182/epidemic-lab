import numpy as np
import pytest

from model import sir_model, controlled_sir_model


def test_sir_derivatives_sum_to_zero():
    y = [9900.0, 100.0, 0.0]
    d = sir_model(y, 0, 0.3, 0.1)
    assert abs(sum(d)) < 1e-12


def test_sir_sign_structure():
    y = [9900.0, 100.0, 0.0]
    dS, dI, dR = sir_model(y, 0, 0.00004, 0.2)
    assert dS < 0
    assert dI > 0
    assert dR > 0


def test_controlled_reduces_transmission():
    y = [9990.0, 10.0, 0.0]
    base = controlled_sir_model(y, 0, 0.00004, 0.2, 0.0)
    ctrl = controlled_sir_model(y, 0, 0.00004, 0.2, 0.5)
    # dI is strictly smaller under intervention (when dI base > 0)
    assert ctrl[1] < base[1]
    # dS magnitude smaller under intervention
    assert abs(ctrl[0]) < abs(base[0])


def test_controlled_accepts_callable():
    y = [9990.0, 10.0, 0.0]
    d_static = controlled_sir_model(y, 5, 0.00004, 0.2, 0.5)
    d_callable = controlled_sir_model(y, 5, 0.00004, 0.2, lambda t: 0.5)
    for a, b in zip(d_static, d_callable):
        assert a == pytest.approx(b)


def test_full_intervention_stops_transmission():
    y = [9990.0, 10.0, 0.0]
    dS, dI, dR = controlled_sir_model(y, 0, 0.00004, 0.2, 1.0)
    assert dS == 0.0
    assert dI == pytest.approx(-0.2 * 10.0)
    assert dR == pytest.approx(0.2 * 10.0)
