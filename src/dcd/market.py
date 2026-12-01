"""Market data for EUR-USD (EUR is the foreign/base currency, USD the domestic one).

The default values are the case-study inputs used throughout this repository.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Market:
    spot: float = 1.1500  # USD per EUR
    r_eur: float = -0.001970  # 6-month EUR rate, continuously compounded
    r_usd: float = 0.005000  # 6-month USD rate, continuously compounded
    atm_vol: float = 0.110750  # 6-month at-the-money volatility
    rr25: float = -0.022000  # 25-delta risk reversal: vol(25D call) - vol(25D put)
    bf25: float = 0.003500  # 25-delta butterfly
    maturity: float = 0.5  # years

    @property
    def forward(self) -> float:
        """Outright forward from covered interest parity."""
        return self.spot * math.exp((self.r_usd - self.r_eur) * self.maturity)

    def with_(self, **changes) -> "Market":
        return replace(self, **changes)


CASE = Market()
