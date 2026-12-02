import numpy as np
import pandas as pd
from scipy.optimize import minimize

from quantx.data import TRADING_DAYS


def portfolio_weights(returns, risk_free_rate):
    """Return a table of long-only allocations, one column per strategy."""
    mean = returns.mean().to_numpy() * TRADING_DAYS
    covariance = returns.cov().to_numpy() * TRADING_DAYS
    equal = np.full(len(mean), 1 / len(mean))

    def variance(weights):
        return weights @ covariance @ weights

    def negative_sharpe(weights):
        return -(weights @ mean - risk_free_rate) / np.sqrt(variance(weights))

    # Start at equal weights. Each weight is between zero and one and
    # the equality constraint keeps the whole portfolio invested.
    weights = {"Equal Weight": equal}
    for name, objective in [
        ("GMV", variance),
        ("Max Sharpe", negative_sharpe),
    ]:
        result = minimize(
            objective,
            equal,
            method="SLSQP",
            bounds=[(0, 1)] * len(equal),
            constraints={"type": "eq", "fun": lambda w: w.sum() - 1},
        )
        if not result.success:
            raise RuntimeError(f"{name} optimization failed: {result.message}")
        weights[name] = result.x

    return pd.DataFrame(weights, index=returns.columns)
