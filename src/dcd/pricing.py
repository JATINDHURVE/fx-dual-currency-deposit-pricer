"""Garman-Kohlhagen vanilla FX options and the volatility smile.

Prices are in USD per 1 EUR of notional. Deltas are premium-unadjusted.
"""

from __future__ import annotations

import math

from scipy.optimize import brentq
from scipy.stats import norm

from .market import Market


def _d1(forward: float, strike: float, vol: float, t: float) -> float:
    return (math.log(forward / strike) + 0.5 * vol**2 * t) / (vol * math.sqrt(t))


def price(m: Market, strike: float, vol: float, phi: int) -> float:
    """Garman-Kohlhagen value of a call (phi = +1) or put (phi = -1), USD per EUR."""
    t, f = m.maturity, m.forward
    d1 = _d1(f, strike, vol, t)
    d2 = d1 - vol * math.sqrt(t)
    return phi * math.exp(-m.r_usd * t) * (f * norm.cdf(phi * d1) - strike * norm.cdf(phi * d2))


def forward_delta(m: Market, strike: float, vol: float, phi: int) -> float:
    return phi * norm.cdf(phi * _d1(m.forward, strike, vol, m.maturity))


def spot_delta(m: Market, strike: float, vol: float, phi: int) -> float:
    """EUR amount to hold per EUR of notional to hedge the option."""
    return math.exp(-m.r_eur * m.maturity) * forward_delta(m, strike, vol, phi)


def smile_vol_from_delta(m: Market, call_delta: float) -> float:
    """Quadratic smile in call delta (Malz): matches ATM, RR and BF at 25 delta.

    vol(D) = ATM - 2 RR (D - 0.5) + 16 BF (D - 0.5)^2 with D the call forward delta.
    """
    x = call_delta - 0.5
    return m.atm_vol - 2 * m.rr25 * x + 16 * m.bf25 * x**2


def smile_vol(m: Market, strike: float) -> float:
    """Volatility for a strike: solve vol = smile(call delta at that vol)."""

    def gap(vol: float) -> float:
        return vol - smile_vol_from_delta(m, forward_delta(m, strike, vol, +1))

    return brentq(gap, 0.01, 1.0)
