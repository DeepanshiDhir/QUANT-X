import numpy as np
import pandas as pd

from quantx.data import TRADING_DAYS
from quantx.portfolio import portfolio_weights


def walk_forward(returns, lookback_days, rebalance_days, risk_free_rate):
    """Fit on past returns and apply the weights to the following days."""
    if lookback_days < 2 or rebalance_days < 1:
        raise ValueError("Use a lookback of at least two days and a positive step.")
    if len(returns) <= lookback_days:
        raise ValueError("The backtest needs trading days beyond the training window.")

    blocks = []
    for start in range(lookback_days, len(returns), rebalance_days):
        training = returns.iloc[start - lookback_days:start]
        upcoming = returns.iloc[start:start + rebalance_days]
        weights = portfolio_weights(training, risk_free_rate)
        # Constant weights model daily rebalancing to the same target.
        blocks.append(upcoming @ weights)
    return pd.concat(blocks)


def cumulative_return(returns):
    return (1 + returns).prod() - 1


def performance(returns, risk_free_rate):
    annual_volatility = returns.std() * np.sqrt(TRADING_DAYS)
    annual_excess_return = returns.mean() * TRADING_DAYS - risk_free_rate
    return pd.DataFrame({
        "Cumulative return": cumulative_return(returns),
        "Annualized volatility": annual_volatility,
        "Sharpe ratio": annual_excess_return / annual_volatility,
    })
