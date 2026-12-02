# Quant-X

Quant-X compares three ways to build a portfolio from daily prices for 10 NSE stocks. It uses the included price snapshot from January 2021 through September 2026, so running the analysis requires no data download.

## See the results

Open [results/index.html](results/index.html) in a browser for the backtest growth chart, stock allocations, risk and stress tables, and the sensitivity comparison. The report works offline. Running `run.py` refreshes the report and its three PNG charts.

## Copy the project

Copy the entire `Quant-X-Standalone` folder that contains this README and `run.py`. Open this README at the destination and follow **Run it**, then **How it works**. The lowercase `quantx/` folder holds the Python modules.

```text
Quant-X-Standalone/
├── README.md
├── requirements.txt
├── run.py
├── data/
│   └── prices.csv
├── quantx/
│   ├── __init__.py
│   ├── data.py
│   ├── portfolio.py
│   ├── risk.py
│   ├── backtest.py
│   └── report.py
├── results/
│   ├── index.html
│   ├── growth.png
│   ├── allocations.png
│   └── robustness.png
└── tests/
    └── test_quantx.py
```

Create a fresh virtual environment at the destination. The bundled CSV supplies all market data for the analysis, and the project uses no files from the parent folder.

## Run it

Use Python 3.12. From the project folder, run these PowerShell commands.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
.\.venv\Scripts\python.exe -m pytest
```

On macOS or Linux, run these commands from the project folder.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py
.venv/bin/python -m pytest
```

The analysis prints portfolio weights, risk and stress results, and a backtest comparison. The test suite has nine tests.

## How it works

### 1. Turn prices into returns

`data/prices.csv` has one row per trading date and one column per stock. If a stock closes at ₹100 and then ₹102, its daily return is 2%. The code uses daily returns to calculate average return and volatility, which is the standard deviation of returns. Covariance measures how two stocks' returns move together and accounts for their individual volatility. Correlation scales that relationship to a range from −1 to 1. The report annualizes mean return and covariance using 252 trading days and volatility using the square root of 252.

### 2. Choose portfolio weights

| Strategy | How it chooses weights |
|---|---|
| Equal Weight | Gives each of the ten stocks 10%. This is the baseline for judging what optimization added. |
| Global Minimum Variance (GMV) | Uses the covariance matrix to find the allocation with the lowest estimated portfolio variance. Two volatile stocks can help diversify a portfolio if their returns tend to move differently. |
| Maximum Sharpe | Uses average returns and covariance to maximize estimated return above an assumed 6% annual risk-free rate per unit of portfolio volatility. |

SciPy's SLSQP solver starts from equal weights for both optimized portfolios. Each allocation is long-only and fully invested, so weights are between 0% and 100% and add up to 100%. A weight of zero leaves that stock out of the allocation.

### 3. Walk forward through the data

1. Estimate the weights from daily returns 1–252.
2. Use those weights to calculate daily portfolio returns on days 253–273.
3. Move forward 21 days. Estimate fresh weights from days 22–273 and evaluate them on days 274–294. Repeat through the last trading day.

The training window ends before each evaluation block begins. This prevents **look-ahead bias**, which would occur if future returns influenced the weights being tested. For example, a two-stock portfolio weighted 60% and 40% returns 0.8% on a day when the stocks return +2% and −1%. The calculation is `0.60 × 2% + 0.40 × (−1%)`. Reusing those weights on every day in the block models daily rebalancing back to the target. The target changes every 21 trading days, and the simulation excludes trading costs.

The backtest compounds daily returns to calculate growth. A gain of 10% followed by a loss of 10% gives a cumulative return of −1% because `1.10 × 0.90 = 0.99`. The results also report annualized volatility and realized Sharpe ratio, using the same 6% annual risk-free assumption.

### 4. Measure downside risk

- **Historical Value at Risk (VaR).** Apply the latest portfolio weights to past daily stock returns and find the 5th percentile. If that cutoff is −1.25%, the reported one-day 95% historical VaR is a 1.25% loss. Roughly 5% of the historical observations were at or below the cutoff.
- **Hypothetical stress tests.** Apply broad market declines of 15% and 30%, plus a banking shock where HDFC Bank and ICICI Bank fall 40% and the remaining stocks fall 5%. The banking shock shows how different allocations change the impact.
- **Historical stress tests.** Replay selected periods with today's portfolio weights as a hypothetical exercise. The walk-forward table separately shows how the strategies performed during eligible stress periods with the weights they would have had at the time.

### 5. Check how sensitive the results are

Rerun the backtest with a 126-day training window and, in a separate run, a 42-day target update schedule. Compare each variant with the baseline over the same evaluation dates so all three runs see the same market period.

## Backtest results

The evaluation ran from January 10, 2022 to September 8, 2026. The first year of prices supplies the initial training window.

| Strategy | Cumulative return before trading costs | Annualized volatility | Sharpe ratio |
|---|---:|---:|---:|
| Equal Weight | 43.60% | 12.81% | 0.211 |
| GMV | 49.30% | 12.42% | 0.282 |
| Maximum Sharpe | 129.32% | 16.20% | 0.828 |

Maximum Sharpe had the highest return and volatility in this run. Its cumulative return fell to 63.13% when the training window was shortened to 126 trading days over the same evaluation dates.

## Explain it in an interview

> I built Quant-X to compare how three ways of allocating money across the same ten NSE stocks affected risk and return. I used more than five years of daily prices to calculate returns and estimate how the stocks moved together. Equal Weight gave me a baseline, Minimum Variance looked for the lowest estimated portfolio variance, and Maximum Sharpe looked for the best estimated excess return per unit of volatility. To test the strategies, I calculated weights from the previous 252 trading days and evaluated them over the next 21, then repeated the process without mixing future data into the training window. I also used historical VaR and stress scenarios to see how each allocation responded to losses. Maximum Sharpe returned 129.32% before trading costs, but it also had the highest volatility and its return fell to 63.13% when I shortened the training window. That showed me how sensitive the result was to the data used to estimate the weights.

## Where to start reading

- `run.py` runs the steps above and prints the tables.
- `quantx/data.py` loads prices and calculates basic statistics.
- `quantx/portfolio.py` computes the three sets of weights.
- `quantx/backtest.py` runs the walk-forward loop and measures performance.
- `quantx/risk.py` calculates VaR and applies stress scenarios.
- `quantx/report.py` writes the results page and charts.
- `tests/test_quantx.py` checks the data, allocations, walk-forward timing, and risk calculations.
