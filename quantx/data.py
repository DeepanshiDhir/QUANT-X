import numpy as np
import pandas as pd

TRADING_DAYS = 252


def load_prices(path):
    """Read daily prices with one column per stock and one row per date."""
    prices = pd.read_csv(path, index_col="Date", parse_dates=["Date"])
    if prices.empty or not isinstance(prices.index, pd.DatetimeIndex):
        raise ValueError("Provide a price CSV with valid trading dates.")
    if prices.index.hasnans or not prices.index.is_unique:
        raise ValueError("Each price row must have a unique trading date.")
    values = prices.to_numpy(dtype=float)
    if not np.isfinite(values).all() or (values <= 0).any():
        raise ValueError("All prices must be finite and positive.")
    return prices.sort_index()


def daily_returns(prices):
    return prices.pct_change(fill_method=None).iloc[1:]


def return_statistics(returns):
    """Return annualized mean returns, volatility, covariance, and correlation."""
    summary = pd.DataFrame({
        "Annualized mean return": returns.mean() * TRADING_DAYS,
        "Annualized volatility": returns.std() * np.sqrt(TRADING_DAYS),
    })
    return summary, returns.cov() * TRADING_DAYS, returns.corr()
