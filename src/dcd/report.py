"""Write every table and figure for the case-study market.

    PYTHONPATH=src python -m dcd.report
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import dcd  # noqa: E402
from .market import CASE  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT, FIG = ROOT / "outputs", ROOT / "reports" / "figures"

NOTIONAL = 10_000_000  # EUR
MARGIN = 0.0010  # 0.10% a year sales margin
EXAMPLE_STRIKE = 1.17
ELAPSED = 0.25  # unwind after 3 months


def main() -> None:
    OUT.mkdir(exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    m = CASE

    strikes = np.round(np.linspace(m.forward, m.forward * 1.06, 13), 4)
    table = dcd.strike_table(m, strikes, MARGIN, NOTIONAL)
    table.to_csv(OUT / "strike_table.csv", index=False, float_format="%.6f")

    rate = dcd.enhanced_rate(m, EXAMPLE_STRIKE, MARGIN)
    spots = np.round(np.arange(1.08, 1.2401, 0.02), 2)
    unwind = pd.DataFrame(
        {
            "spot_after_3m": spots,
            "unwind_value_eur": [dcd.unwind_value(m, EXAMPLE_STRIKE, NOTIONAL, rate, ELAPSED, s) for s in spots],
        }
    )
    unwind["vs_plain_deposit_eur"] = unwind["unwind_value_eur"] - NOTIONAL * (1 + dcd.deposit_rate(m) * ELAPSED)
    unwind.to_csv(OUT / "unwind_after_3_months.csv", index=False, float_format="%.2f")

    summary = {
        "forward": m.forward,
        "plain_deposit_rate_pct": dcd.deposit_rate(m) * 100,
        "example_strike": EXAMPLE_STRIKE,
        "example_rate_smile_pct": rate * 100,
        "example_rate_atm_vol_pct": dcd.enhanced_rate(m, EXAMPLE_STRIKE, MARGIN, use_smile=False) * 100,
        "example_conversion_probability_pct": dcd.conversion_probability(m, EXAMPLE_STRIKE) * 100,
        "example_bank_hedge_sell_eur": dcd.bank_hedge_eur(m, EXAMPLE_STRIKE, NOTIONAL, rate),
        "strike_for_3pct_rate": dcd.solve_strike(m, 0.03, MARGIN),
        "margin_if_quoted_2pct_at_example_strike_pct": dcd.solve_margin(m, EXAMPLE_STRIKE, 0.02) * 100,
    }
    pd.Series(summary).to_csv(OUT / "summary.csv", header=["value"], float_format="%.6f")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(table["strike"], table["rate_atm_vol_pct"], label="ATM volatility for every strike")
    ax.plot(table["strike"], table["rate_smile_pct"], label="Smile volatility per strike")
    ax.axhline(dcd.deposit_rate(m) * 100, color="grey", linestyle="--", label="Plain EUR deposit")
    ax.set_xlabel("Strike (EUR-USD)")
    ax.set_ylabel("Enhanced rate, % a year (after 0.10% margin)")
    ax.set_title("6-month EUR DCD: enhanced rate by strike")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "rate_by_strike.png", dpi=150)
    plt.close(fig)

    s = np.linspace(1.05, 1.30, 300)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(s, dcd.payoff_eur(s, EXAMPLE_STRIKE, NOTIONAL, rate, m.maturity) / 1e6, label=f"DCD, strike {EXAMPLE_STRIKE}")
    ax.plot(s, np.full_like(s, NOTIONAL * (1 + dcd.deposit_rate(m) * m.maturity) / 1e6), "--", label="Plain EUR deposit")
    ax.axvline(EXAMPLE_STRIKE, color="grey", linewidth=0.8)
    ax.set_xlabel("EUR-USD at maturity")
    ax.set_ylabel("Redemption value (EUR million)")
    ax.set_title("What the client gets back on 10M EUR")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "payoff.png", dpi=150)
    plt.close(fig)
    print(f"Wrote tables to {OUT} and figures to {FIG}")


if __name__ == "__main__":
    main()
