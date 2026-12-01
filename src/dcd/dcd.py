"""Dual Currency Deposit (DCD): a EUR deposit that may be repaid in USD.

The client deposits N EUR for time T. At maturity the bank repays the redemption
amount A = N (1 + y T) in EUR, or, if EUR-USD has risen above the strike K, A * K in
USD (the bank chooses the cheaper currency). The client has therefore sold the bank a
EUR call / USD put on A EUR, and the premium is what lifts y above the deposit rate.

Value to the client at the start (in EUR):

    A * exp(-r_EUR T) - A * C(K) / S

Setting this equal to N gives the gross enhanced rate; the sales margin (per year) is
subtracted from it to get the rate quoted to the client.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

from . import pricing
from .market import Market


def _vol(m: Market, strike: float, use_smile: bool) -> float:
    return pricing.smile_vol(m, strike) if use_smile else m.atm_vol


def call_premium_eur(m: Market, strike: float, use_smile: bool = True) -> float:
    """EUR call value per EUR of notional, expressed in EUR."""
    return pricing.price(m, strike, _vol(m, strike, use_smile), +1) / m.spot


def gross_rate(m: Market, strike: float, use_smile: bool = True) -> float:
    """Enhanced rate (simple, per year) before the sales margin."""
    discount = math.exp(-m.r_eur * m.maturity)
    return (1 / (discount - call_premium_eur(m, strike, use_smile)) - 1) / m.maturity


def deposit_rate(m: Market) -> float:
    """Plain EUR deposit rate (simple, per year) for the same maturity."""
    return (math.exp(m.r_eur * m.maturity) - 1) / m.maturity


def enhanced_rate(m: Market, strike: float, margin: float, use_smile: bool = True) -> float:
    return gross_rate(m, strike, use_smile) - margin


def solve_strike(m: Market, target_rate: float, margin: float, use_smile: bool = True) -> float:
    """Strike that delivers a target enhanced rate (higher strike -> lower rate)."""
    return brentq(lambda k: enhanced_rate(m, k, margin, use_smile) - target_rate, m.forward * 0.95, m.forward * 1.5)


def solve_margin(m: Market, strike: float, target_rate: float, use_smile: bool = True) -> float:
    """Sales margin (per year) left for the bank when the client is quoted target_rate."""
    return gross_rate(m, strike, use_smile) - target_rate


def conversion_probability(m: Market, strike: float, use_smile: bool = True) -> float:
    """Risk-neutral probability that the deposit is repaid in USD."""
    vol = _vol(m, strike, use_smile)
    d1 = math.log(m.forward / strike) / (vol * math.sqrt(m.maturity)) + 0.5 * vol * math.sqrt(m.maturity)
    return float(norm.cdf(d1 - vol * math.sqrt(m.maturity)))


def bank_hedge_eur(m: Market, strike: float, notional: float, rate: float, use_smile: bool = True) -> float:
    """EUR the bank sells in the spot market to delta-hedge the EUR call it bought."""
    redemption = notional * (1 + rate * m.maturity)
    return redemption * pricing.spot_delta(m, strike, _vol(m, strike, use_smile), +1)


def payoff_eur(spot_at_maturity: np.ndarray, strike: float, notional: float, rate: float, maturity: float) -> np.ndarray:
    """Client's redemption, valued in EUR at the maturity spot."""
    redemption = notional * (1 + rate * maturity)
    s = np.asarray(spot_at_maturity, dtype=float)
    return np.where(s > strike, redemption * strike / s, redemption)


def unwind_value(m: Market, strike: float, notional: float, rate: float, elapsed: float, new_spot: float, use_smile: bool = True) -> float:
    """EUR value of the client's position if the DCD is broken after `elapsed` years.

    The remaining deposit is discounted at the EUR rate and the client buys back the
    short EUR call at the new spot with the remaining time to maturity.
    """
    redemption = notional * (1 + rate * m.maturity)
    rest = m.with_(spot=new_spot, maturity=m.maturity - elapsed)
    call = pricing.price(rest, strike, _vol(rest, strike, use_smile), +1) / new_spot
    return redemption * (math.exp(-rest.r_eur * rest.maturity) - call)


def strike_table(m: Market, strikes: np.ndarray, margin: float, notional: float) -> pd.DataFrame:
    """Premium, enhanced rate, conversion probability and hedge for a range of strikes."""
    rows = []
    for k in strikes:
        rate = enhanced_rate(m, k, margin)
        rows.append(
            {
                "strike": k,
                "vol_atm_pct": m.atm_vol * 100,
                "vol_smile_pct": pricing.smile_vol(m, k) * 100,
                "premium_atm_vol_pct": call_premium_eur(m, k, use_smile=False) * 100,
                "premium_smile_pct": call_premium_eur(m, k) * 100,
                "rate_atm_vol_pct": enhanced_rate(m, k, margin, use_smile=False) * 100,
                "rate_smile_pct": rate * 100,
                "conversion_probability_pct": conversion_probability(m, k) * 100,
                "bank_hedge_sell_eur": bank_hedge_eur(m, k, notional, rate),
            }
        )
    return pd.DataFrame(rows)
