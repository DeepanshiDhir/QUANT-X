import numpy as np
import pandas as pd
import pytest

from quantx.backtest import cumulative_return, walk_forward
from quantx.data import daily_returns, load_prices, return_statistics
from quantx.portfolio import portfolio_weights
from quantx.risk import risk_summary
from run import PRICE_FILE


def test_price_snapshot():
    prices = load_prices(PRICE_FILE)
    assert prices.shape[1] == 10
    assert prices.index[-1] > prices.index[0] + pd.DateOffset(years=5)


def test_invalid_price_is_rejected(tmp_path):
    path = tmp_path / "prices.csv"
    path.write_text("Date,Stock\n2022-01-03,0\n")
    with pytest.raises(ValueError, match="positive"):
        load_prices(path)


def test_daily_returns_and_statistics():
    prices = pd.DataFrame({"A": [100, 110, 99], "B": [200, 220, 198]})
    returns = daily_returns(prices)
    np.testing.assert_allclose(returns["A"], [0.1, -0.1])
    summary, covariance, correlation = return_statistics(returns)
    assert summary.loc["A", "Annualized volatility"] ** 2 == pytest.approx(covariance.loc["A", "A"])
    assert correlation.loc["A", "B"] == pytest.approx(1)


@pytest.fixture
def stock_returns():
    return daily_returns(load_prices(PRICE_FILE))


def test_allocations_are_long_only_and_fully_invested(stock_returns):
    weights = portfolio_weights(stock_returns.iloc[:252], 0.06)
    assert (weights >= 0).all().all()
    np.testing.assert_allclose(weights.sum(), 1)
    np.testing.assert_allclose(weights["Equal Weight"], 0.1)


def test_optimizer_objectives(stock_returns):
    training = stock_returns.iloc[:252]
    weights = portfolio_weights(training, 0.06)
    fitted_returns = training @ weights
    assert fitted_returns["GMV"].std() <= fitted_returns["Equal Weight"].std()
    sharpe = (fitted_returns.mean() * 252 - 0.06) / (fitted_returns.std() * np.sqrt(252))
    assert sharpe["Max Sharpe"] >= sharpe[["GMV", "Equal Weight"]].max()


def test_walk_forward_uses_past_data_and_keeps_partial_final_block(stock_returns):
    returns = stock_returns.iloc[:276]
    result = walk_forward(returns, 252, 21, 0.06)
    pd.testing.assert_index_equal(result.index, returns.index[252:])
    weights = portfolio_weights(returns.iloc[:252], 0.06)
    pd.testing.assert_frame_equal(result.iloc[:21], returns.iloc[252:273] @ weights)
    changed = returns.copy()
    changed.iloc[255:] *= 2
    pd.testing.assert_frame_equal(
        result.iloc[:3], walk_forward(changed, 252, 21, 0.06).iloc[:3]
    )


def test_walk_forward_requires_evaluation_data(stock_returns):
    with pytest.raises(ValueError, match="beyond"):
        walk_forward(stock_returns.iloc[:252], 252, 21, 0.06)


def test_compounding():
    assert cumulative_return(pd.Series([0.1, -0.1])) == pytest.approx(-0.01)


def test_var_and_stress_scenarios():
    returns = pd.DataFrame(
        {"HDFCBANK.NS": [-0.10, 0.02], "OTHER": [0.0, 0.02]},
        index=pd.to_datetime(["2022-01-03", "2022-01-04"]),
    )
    weights = pd.DataFrame({"Equal Weight": [0.5, 0.5]}, index=returns.columns)
    risk = risk_summary(returns, weights)["Equal Weight"]
    assert risk["95% one-day historical VaR (loss)"] == pytest.approx(0.0465)
    assert risk["15% market drop"] == pytest.approx(-0.15)
    assert risk["Banking shock"] == pytest.approx(-0.225)
    assert risk["Early 2022 correction"] == pytest.approx(-0.031)
