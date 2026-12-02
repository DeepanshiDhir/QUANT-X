from pathlib import Path

import pandas as pd

from quantx.backtest import cumulative_return, performance, walk_forward
from quantx.data import daily_returns, load_prices, return_statistics
from quantx.portfolio import portfolio_weights
from quantx.report import write_report
from quantx.risk import HISTORICAL_PERIODS, risk_summary

PRICE_FILE = Path(__file__).with_name("data") / "prices.csv"
RESULTS_FOLDER = Path(__file__).with_name("results")
LOOKBACK_DAYS = 252
REBALANCE_DAYS = 21
RISK_FREE_RATE = 0.06


def main():
    prices = load_prices(PRICE_FILE)
    returns = daily_returns(prices)
    backtest = walk_forward(returns, LOOKBACK_DAYS, REBALANCE_DAYS, RISK_FREE_RATE)
    statistics, covariance, correlation = return_statistics(returns)
    weights = portfolio_weights(returns.tail(LOOKBACK_DAYS), RISK_FREE_RATE)

    print(f"Prices for {len(prices.columns)} NSE stocks from "
          f"{prices.index[0]:%Y-%m-%d} to {prices.index[-1]:%Y-%m-%d}")
    print("\nAsset statistics (%)\n", statistics.mul(100).round(2))
    print("\nAnnualized covariance\n", covariance.round(4).to_string())
    print("\nCorrelation\n", correlation.round(2).to_string())
    print("\nLatest allocations (%)\n", weights.mul(100).round(2))
    risk = risk_summary(returns, weights)
    print("\nRisk and stress tests for the latest allocations (%)\n", risk.mul(100).round(2))

    summary = performance(backtest, RISK_FREE_RATE)
    print(f"\nWalk-forward performance before trading costs "
          f"({backtest.index[0]:%Y-%m-%d} to {backtest.index[-1]:%Y-%m-%d})\n",
          summary.to_string(formatters={
              "Cumulative return": "{:.2%}".format,
              "Annualized volatility": "{:.2%}".format,
              "Sharpe ratio": "{:.3f}".format,
          }))

    # Use the same evaluation dates so every setting sees the same market.
    short_run = walk_forward(returns, 126, REBALANCE_DAYS, RISK_FREE_RATE)
    slow_run = walk_forward(returns, LOOKBACK_DAYS, 42, RISK_FREE_RATE)
    sensitivity = pd.DataFrame({
        "252-day lookback / 21-day update": cumulative_return(backtest),
        "126-day lookback / 21-day update": cumulative_return(short_run.loc[backtest.index]),
        "252-day lookback / 42-day update": cumulative_return(slow_run),
    }).T
    print("\nRobustness across settings (cumulative return %)\n",
          sensitivity.mul(100).round(2).to_string())

    periods = {}
    for name, (start, end) in HISTORICAL_PERIODS.items():
        period = backtest.loc[start:end]
        if not period.empty:
            periods[name] = cumulative_return(period)
    historical = pd.DataFrame(periods).T
    print("\nWalk-forward returns during historical stress periods (%)\n",
          historical.mul(100).round(2).to_string())
    write_report(RESULTS_FOLDER, backtest, summary, weights, risk, sensitivity, historical)
    print("\nVisual report saved to results/index.html")


if __name__ == "__main__":
    main()
