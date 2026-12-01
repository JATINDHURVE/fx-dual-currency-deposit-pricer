import math

import numpy as np
import pytest

from dcd import dcd, pricing
from dcd.market import CASE


def test_forward_from_interest_parity():
    assert CASE.forward == pytest.approx(1.15 * math.exp((0.005 + 0.00197) * 0.5))


def test_put_call_parity():
    k, vol = 1.17, 0.11
    c, p = pricing.price(CASE, k, vol, +1), pricing.price(CASE, k, vol, -1)
    assert c - p == pytest.approx(math.exp(-CASE.r_usd * CASE.maturity) * (CASE.forward - k))


def test_spot_delta_matches_finite_difference():
    k, vol, h = 1.16, 0.11, 1e-5
    up, down = CASE.with_(spot=CASE.spot + h), CASE.with_(spot=CASE.spot - h)
    fd = (pricing.price(up, k, vol, +1) - pricing.price(down, k, vol, +1)) / (2 * h)
    assert pricing.spot_delta(CASE, k, vol, +1) == pytest.approx(fd, rel=1e-6)


def test_smile_matches_quotes_at_25_delta_and_atm():
    m = CASE
    call25 = pricing.smile_vol_from_delta(m, 0.25)
    put25 = pricing.smile_vol_from_delta(m, 0.75)  # 25-delta put = 75-delta call
    assert call25 - put25 == pytest.approx(m.rr25)
    assert (call25 + put25) / 2 - m.atm_vol == pytest.approx(m.bf25)
    assert pricing.smile_vol_from_delta(m, 0.5) == pytest.approx(m.atm_vol)


def test_smile_vol_is_consistent_with_its_own_delta():
    k = 1.20
    vol = pricing.smile_vol(CASE, k)
    assert vol == pytest.approx(pricing.smile_vol_from_delta(CASE, pricing.forward_delta(CASE, k, vol, +1)))


def test_zero_premium_gives_the_plain_deposit_rate():
    far = CASE.forward * 3  # call worth nothing
    assert dcd.gross_rate(CASE, far, use_smile=False) == pytest.approx(dcd.deposit_rate(CASE), abs=1e-9)


def test_dcd_is_fairly_priced_at_inception():
    k = 1.17
    rate = dcd.gross_rate(CASE, k)
    assert dcd.unwind_value(CASE, k, 1.0, rate, elapsed=0.0, new_spot=CASE.spot) == pytest.approx(1.0)


def test_solvers_round_trip():
    margin, target = 0.001, 0.03
    k = dcd.solve_strike(CASE, target, margin)
    assert dcd.enhanced_rate(CASE, k, margin) == pytest.approx(target)
    assert dcd.solve_margin(CASE, k, target) == pytest.approx(margin)


def test_payoff_converts_above_strike_only():
    out = dcd.payoff_eur(np.array([1.10, 1.20, 1.30]), strike=1.20, notional=100.0, rate=0.04, maturity=0.5)
    assert out[0] == pytest.approx(102.0) and out[1] == pytest.approx(102.0)
    assert out[2] == pytest.approx(102.0 * 1.20 / 1.30)
