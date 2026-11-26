"""Tests for the signal simulation. Run with:  pytest -v   (no internet needed)"""
import numpy as np
import pandas as pd
import pytest

import metrics
import ml_models
import signals as sig


def fake_prices(n=700, drift=0.0005, vol=0.012, seed=5):
    idx = pd.bdate_range("2021-01-01", periods=n)
    rng = np.random.default_rng(seed)
    close = 100 * np.cumprod(1 + rng.normal(drift, vol, n))
    return pd.DataFrame({"Open": close, "High": close * 1.01, "Low": close * 0.99, "Close": close,
                         "Volume": rng.integers(1_000, 5_000, n)}, index=idx)


def test_rsi_stays_between_0_and_100():
    r = sig.rsi(fake_prices()["Close"]).dropna()
    assert r.min() >= 0 and r.max() <= 100


def test_features_use_only_past_data():
    df = fake_prices()
    full = sig.make_features(df)
    cut = sig.make_features(df.iloc[:400])
    pd.testing.assert_frame_equal(full.iloc[:400].dropna(), cut.dropna())   # adding future rows changes nothing


def test_signals_to_position_keeps_state_on_hold():
    s = pd.Series(["HOLD", "BUY", "HOLD", "SELL", "HOLD"], index=pd.bdate_range("2025-01-01", periods=5))
    assert list(sig.signals_to_position(s)) == [0, 1, 1, 0, 0]


def test_always_invested_matches_buy_and_hold():
    df = fake_prices()
    s = pd.Series("HOLD", index=df.index)
    s.iloc[0] = "BUY"
    bt = sig.backtest(df["Close"], s)["summary"]
    assert bt["num_trades"] == 1
    assert bt["strategy_return"] == pytest.approx(bt["benchmark_return"], abs=0.01)


def test_never_trading_gives_zero_return():
    df = fake_prices()
    bt = sig.backtest(df["Close"], pd.Series("HOLD", index=df.index))["summary"]
    assert bt["strategy_return"] == 0 and bt["num_trades"] == 0


def test_signal_acts_next_day_not_same_day():
    # price jumps +10% on day 3. A BUY signalled ON day 3 must NOT capture that jump.
    idx = pd.bdate_range("2025-01-01", periods=6)
    close = pd.Series([100, 100, 100, 110, 110, 110], index=idx, dtype=float)
    s = pd.Series("HOLD", index=idx)
    s.iloc[3] = "BUY"
    bt = sig.backtest(close, s, cost=0)["summary"]
    assert bt["strategy_return"] == 0


def test_ma_crossover_runs_and_reports():
    out = ml_models.run_strategy("MA_CROSSOVER", fake_prices())
    assert out["latest_signal"]["signal"] in {"BUY", "SELL", "HOLD"}
    assert len(out["curve"]["dates"]) == len(out["curve"]["strategy"])
    assert set(out["backtest"]) >= {"strategy_return", "benchmark_return", "sharpe_ratio", "max_drawdown", "num_trades"}


def test_random_forest_tests_on_later_dates_only():
    df = fake_prices()
    out = ml_models.run_strategy("RANDOM_FOREST", df)
    _, labelled, split = ml_models._prepare(df)
    assert out["backtest"]["start_date"] >= labelled.index[split].strftime("%Y-%m-%d")
    assert 0 <= out["model"]["test_accuracy"] <= 1
    assert out["model"]["train_rows"] == split


def test_short_history_is_rejected():
    with pytest.raises(ValueError):
        ml_models.run_strategy("RANDOM_FOREST", fake_prices(n=120))


def test_unknown_strategy_is_rejected():
    with pytest.raises(ValueError):
        ml_models.run_strategy("MAGIC", fake_prices())
