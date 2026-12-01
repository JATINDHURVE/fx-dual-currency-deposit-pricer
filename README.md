<div align="center">

# FX Dual Currency Deposit Pricer

**Pricing a EUR-USD dual currency deposit: enhanced rate, strike and sales margin solvers, volatility smile, delta hedge and early unwind.**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![NumPy](https://img.shields.io/badge/NumPy-1.26-013243?logo=numpy&logoColor=white)](https://numpy.org/)
[![SciPy](https://img.shields.io/badge/SciPy-1.15-8CAAE6?logo=scipy&logoColor=white)](https://scipy.org/)
[![tests](https://img.shields.io/badge/tests-9%20passing-2EA44F?logo=pytest&logoColor=white)](tests/)
[![model](https://img.shields.io/badge/model-Garman--Kohlhagen%20%2B%20smile-B8860B)]()
[![status](https://img.shields.io/badge/status-complete-147D64)]()
[![license](https://img.shields.io/badge/license-MIT-64748B)](LICENSE)

</div>

A **dual currency deposit (DCD)** pays more than a normal deposit because the client
gives the bank the right to repay in another currency. Here a client deposits
10 million EUR for 6 months. If EUR-USD ends above the strike, the bank repays in USD at
the strike rate; otherwise in EUR. The client has sold the bank a EUR call / USD put,
and the option premium is what lifts the deposit rate.

Group project, *FX Options and Structured Products*, Frankfurt School of Finance &
Management, 2025, rebuilt and extended as a tested Python package.

![Enhanced rate by strike](reports/figures/rate_by_strike.png)

## Results (case market: spot 1.1500, 6-month EUR −0.197%, USD 0.50%, ATM 11.075%, RR −2.20%, BF 0.35%)

| | value |
|---|---:|
| 6-month forward | 1.1540 |
| Plain EUR deposit rate | −0.20% a year |
| **Enhanced rate at strike 1.17** (after a 0.10% a year sales margin) | **4.69% a year** |
| Same strike priced with flat ATM volatility | 4.83% a year |
| Risk-neutral probability of repayment in USD | 41% |
| Bank's delta hedge at inception | sell 4.55 million EUR |
| Strike for a 3% enhanced rate | 1.1930 |
| Sales margin left if the client is quoted 2% at strike 1.17 | 2.79% a year |

Full strike ladder: [`outputs/strike_table.csv`](outputs/strike_table.csv).

**What the case questions come down to**

1. **Strike vs rate.** A higher strike lowers both the chance of conversion and the
   rate: from 6.2% a year at the forward (1.154) to 1.5% at 1.223 (see chart).
2. **Smile impact.** The risk reversal is negative, so out-of-the-money EUR calls trade
   below ATM volatility. Pricing every strike at ATM volatility overstates the client
   rate by up to 0.35 percentage points on the strikes clients usually choose.
3. **Delta hedge.** The bank owns the EUR call, so it sells EUR spot: about 4.55 million
   EUR at strike 1.17, adjusted as spot moves.
4. **Unwind after 3 months.** The client's position is worth the discounted deposit
   minus the option it sold, revalued with three months left. If EUR-USD has fallen to
   1.12 the client gets about 182,000 EUR more than a plain deposit would have paid; if
   it has risen to 1.20 they get about 159,000 EUR less
   ([table](outputs/unwind_after_3_months.csv)).

![Payoff](reports/figures/payoff.png)

## Corrections to the original notebooks

| # | original | fix |
|---|---|---|
| 1 | Enhanced yield added the EUR rate as a decimal (−0.00197) to a premium in percent | All quantities in the same units; exact deposit-plus-option pricing |
| 2 | A second calculation divided the per-EUR option price by the 10M notional, giving yields near zero | Premium per EUR of notional throughout |
| 3 | The smile was built but never used for pricing | Each strike is priced at its own smile volatility (solved consistently with its delta) |
| 4 | The pricing function read the forward from a global variable instead of its inputs | Pure functions of a `Market` object |

At the original notebook's strike (1.1514) and ATM volatility, the corrected pricer
gives 6.38% a year against the notebook's 6.36%, so the headline was close; the larger
differences are at higher strikes and from the smile.

## Method

- **Garman-Kohlhagen** prices in USD per EUR, forward from interest parity, continuous
  rates.
- **Smile.** Volatility as a quadratic in call delta that reproduces the ATM, 25-delta
  risk reversal and butterfly quotes: σ(Δ) = ATM − 2·RR·(Δ − ½) + 16·BF·(Δ − ½)². The
  volatility for a strike solves σ = σ(Δ(K, σ)). Forward deltas, premium not included.
- **DCD value.** The client receives A = N(1 + yT) in EUR or A·K in USD. At inception
  A·e^(−r_EUR·T) − A·C(K)/S = N gives the gross rate; the sales margin is subtracted
  from it.
- **Solvers.** Strike for a target rate, and the margin left for a quoted rate, by
  root finding.

## Limitations

- One flat set of rates; no term structure and no credit risk of the bank.
- The smile is a simple quadratic in delta and is held fixed during the unwind.
- Premium-included deltas, the market convention for EUR-USD, are not used.
- The other case questions (RKO replication, gamma-maximising strike) are not included.

## Reproducing

Python 3.12.

```bash
pip install -r requirements.txt
python -m pytest -q                      # 9 tests
PYTHONPATH=src python -m dcd.report      # tables in outputs/, figures in reports/figures/
```

No market data is needed; the case inputs are in `src/dcd/market.py`.

## Repository structure

```
fx-dual-currency-deposit-pricer/
├── src/dcd/
│   ├── market.py    case market data, forward
│   ├── pricing.py   Garman-Kohlhagen prices and deltas, smile
│   ├── dcd.py       enhanced rate, solvers, hedge, payoff, unwind
│   └── report.py    tables and figures
├── tests/           9 tests (parity, deltas, smile quotes, fair value, solvers)
├── outputs/
└── reports/figures/
```

## License and credits

MIT. See [LICENSE](LICENSE). Group project, *FX Options and Structured Products*,
Frankfurt School of Finance & Management, 2025. This version by **Jatin Dhurve**.
