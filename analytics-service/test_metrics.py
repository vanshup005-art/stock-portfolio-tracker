"""Unit tests for metrics and portfolio maths. Run with:  pytest -v
They use made-up prices, so no internet is needed."""
from datetime import date

import numpy as np
import pandas as pd
import pytest

import metrics
import portfolio


def series(values):
    idx = pd.bdate_range("2025-01-01", periods=len(values))
    return pd.Series(values, index=idx, dtype=float)


def test_max_drawdown_known_value():
    assert metrics.max_drawdown(series([100, 120, 60, 90])) == pytest.approx(-0.5)


def test_beta_of_market_with_itself_is_one():
    m = series(np.linspace(100, 130, 60) + np.sin(np.arange(60)) * 3)
    r = metrics.daily_returns(m)
    assert metrics.beta(r, r) == pytest.approx(1.0)


def test_beta_of_double_leverage_is_two():
    m = metrics.daily_returns(series(np.linspace(100, 130, 60) + np.sin(np.arange(60)) * 3))
    assert metrics.beta(2 * m, m) == pytest.approx(2.0)


def test_sharpe_is_zero_when_no_variation():
    assert metrics.sharpe_ratio(pd.Series([0.001] * 30)) == 0.0


def test_sharpe_positive_for_steady_gains():
    rets = pd.Series([0.002, 0.003, 0.001, 0.004, 0.002] * 10)
    assert metrics.sharpe_ratio(rets, risk_free=0.0) > 5


def test_volatility_matches_numpy():
    rets = pd.Series(np.random.default_rng(1).normal(0.0005, 0.01, 200))
    assert metrics.annualised_volatility(rets) == pytest.approx(rets.std(ddof=1) * np.sqrt(252))


def test_var_95_is_positive_loss():
    rets = pd.Series(np.random.default_rng(2).normal(0, 0.01, 1000))
    assert 0.01 < metrics.value_at_risk(rets) < 0.025


def test_clean_handles_nan():
    assert metrics.clean(float("nan")) is None


def trade(sym, kind, qty, price, fees, d):
    return {"symbol": sym, "trade_type": kind, "quantity": qty, "price": price, "fees": fees, "trade_date": d}


def test_average_cost_and_realised_pnl():
    pos = portfolio.build_positions([
        trade("AAA", "BUY", 10, 100, 10, date(2025, 1, 1)),
        trade("AAA", "SELL", 4, 120, 0, date(2025, 2, 1)),
    ])["AAA"]
    assert pos["qty"] == 6
    assert pos["cost"] == pytest.approx(606)       # 1010 - 4 * 101
    assert pos["realised"] == pytest.approx(76)    # (120 - 101) * 4


def test_unrealised_pnl():
    pos = portfolio.build_positions([
        trade("AAA", "BUY", 10, 100, 10, date(2025, 1, 1)),
        trade("AAA", "SELL", 4, 120, 0, date(2025, 2, 1)),
    ])
    row = portfolio.value_positions(pos, {"AAA": 110})[0]
    assert row["market_value"] == 660
    assert row["unrealised_pnl"] == pytest.approx(54)


def test_cannot_sell_more_than_held():
    with pytest.raises(ValueError):
        portfolio.build_positions([
            trade("AAA", "BUY", 5, 100, 0, date(2025, 1, 1)),
            trade("AAA", "SELL", 6, 100, 0, date(2025, 1, 2)),
        ])


def test_full_analysis_with_fake_data():
    rng = np.random.default_rng(7)
    idx = pd.bdate_range("2025-01-01", periods=250)

    def fake_history(symbol, period):
        base = {"AAA": 100, "BBB": 200, "^NSEI": 1000}[symbol]
        close = base * np.cumprod(1 + rng.normal(0.0004, 0.01, len(idx)))
        return pd.DataFrame({"Close": close}, index=idx), "cached"

    def fake_quote(symbol):
        return {"symbol": symbol, "price": 110.0 if symbol == "AAA" else 190.0, "source": "cached"}

    out = portfolio.analyze([
        trade("AAA", "BUY", 10, 100, 0, date(2025, 1, 1)),
        trade("BBB", "BUY", 5, 200, 0, date(2025, 1, 1)),
    ], history_loader=fake_history, quote_loader=fake_quote)

    assert out["summary"]["market_value"] == 10 * 110 + 5 * 190
    assert sum(h["weight_pct"] for h in out["holdings"]) == pytest.approx(100, abs=0.1)
    assert set(out["risk"]["per_stock"]) == {"AAA", "BBB"}
    assert out["risk"]["beta"] is not None
