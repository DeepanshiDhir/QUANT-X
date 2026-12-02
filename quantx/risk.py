import pandas as pd

from quantx.backtest import cumulative_return

HISTORICAL_PERIODS = {
    "Apr-Jun 2021 volatility": ("2021-04-01", "2021-06-30"),
    "Early 2022 correction": ("2022-01-01", "2022-05-31"),
    "March 2023 banking stress": ("2023-03-01", "2023-03-31"),
}


def risk_summary(returns, weights):
    """Apply a fixed allocation to past returns and hypothetical shocks."""
    portfolio_returns = returns @ weights
    results = {
        "95% one-day historical VaR (loss)": -portfolio_returns.quantile(0.05),
        "15% market drop": -0.15 * weights.sum(),
        "30% market drop": -0.30 * weights.sum(),
    }
    bank_shock = returns.columns.to_series().map({
        "HDFCBANK.NS": -0.40,
        "ICICIBANK.NS": -0.40,
    }).fillna(-0.05)
    results["Banking shock"] = bank_shock @ weights

    for name, (start, end) in HISTORICAL_PERIODS.items():
        period = portfolio_returns.loc[start:end]
        if not period.empty:
            results[name] = cumulative_return(period)

    return pd.DataFrame(results).T
