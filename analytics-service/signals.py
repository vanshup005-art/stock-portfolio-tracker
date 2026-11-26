"""Trading-signal simulation: features, rule-based strategy and the back-tester.

Everything here is a SIMULATION on historical prices. A signal made at the close
of day t is only acted on at the close of day t+1, so the back-test never uses
future information.
"""
import numpy as np
import pandas as pd

import metrics

COST = 0.001  # 0.1% cost (brokerage + taxes + slippage) charged on every buy or sell


# ---------------------------------------------------------------- indicators
def rsi(close: pd.Series, window: int = 14) -> pd.Series:
    """Relative Strength Index (Wilder smoothing), 0-100."""
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / window, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / window, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    out = 100 - 100 / (1 + rs)
    return out.fillna(100.0).where(loss != 0, 100.0)


def make_features(df: pd.DataFrame) -> pd.DataFrame:
    """Model inputs. Every value at day t uses data up to day t only."""
    close = df["Close"]
    volume = df["Volume"].replace(0, np.nan)
    f = pd.DataFrame(index=df.index)
    f["ret_1"] = close.pct_change()
    f["ret_5"] = close.pct_change(5)
    f["ret_10"] = close.pct_change(10)
    f["sma_ratio"] = close.rolling(10).mean() / close.rolling(30).mean() - 1
    f["price_vs_sma20"] = close / close.rolling(20).mean() - 1
    f["volatility_10"] = f["ret_1"].rolling(10).std()
    f["rsi_14"] = rsi(close, 14)
    f["volume_ratio"] = volume / volume.rolling(20).mean() - 1
    return f.replace([np.inf, -np.inf], np.nan)


def next_day_up(close: pd.Series) -> pd.Series:
    """Target: 1 if tomorrow's close is higher than today's, else 0 (last day has none)."""
    return (close.shift(-1) > close).astype(int).where(close.shift(-1).notna())


# ------------------------------------------------------------ rule-based
def ma_crossover_signals(close: pd.Series, fast: int = 20, slow: int = 50) -> pd.Series:
    """BUY when the fast average crosses above the slow one, SELL when it crosses below."""
    if fast >= slow:
        raise ValueError("fast window must be smaller than slow window")
    above = (close.rolling(fast).mean() > close.rolling(slow).mean())
    valid = close.rolling(slow).mean().notna()
    prev = above.shift(1, fill_value=False)
    signals = pd.Series("HOLD", index=close.index)
    signals[valid & above & ~prev] = "BUY"
    signals[valid & ~above & prev] = "SELL"
    return signals[valid]


# ------------------------------------------------------------ back-test
def signals_to_position(signals: pd.Series) -> pd.Series:
    """BUY -> invested (1), SELL -> in cash (0), HOLD -> keep the previous state."""
    state, out = 0, []
    for s in signals:
        if s == "BUY":
            state = 1
        elif s == "SELL":
            state = 0
        out.append(state)
    return pd.Series(out, index=signals.index)


def backtest(close: pd.Series, signals: pd.Series, cost: float = COST) -> dict:
    """Simulate trading the signals. Returns summary numbers and equity curves."""
    ret = close.pct_change().reindex(signals.index).fillna(0.0)
    position = signals_to_position(signals)
    held = position.shift(1).fillna(0)                      # act on the NEXT day
    trades = held.diff().abs().fillna(held.abs())
    strat = held * ret - trades * cost
    ret, strat, trades = ret.iloc[1:], strat.iloc[1:], trades.iloc[1:]
    equity, buy_hold = (1 + strat).cumprod(), (1 + ret).cumprod()
    return {
        "summary": {
            "start_date": ret.index[0].strftime("%Y-%m-%d"),
            "end_date": ret.index[-1].strftime("%Y-%m-%d"),
            "strategy_return": metrics.clean(equity.iloc[-1] - 1, 4),
            "benchmark_return": metrics.clean(buy_hold.iloc[-1] - 1, 4),
            "sharpe_ratio": metrics.clean(metrics.sharpe_ratio(strat), 4),
            "max_drawdown": metrics.clean(metrics.max_drawdown(equity), 4),
            "num_trades": int(trades.sum()),
        },
        "curve": {
            "dates": [d.strftime("%Y-%m-%d") for d in equity.index],
            "strategy": [round(float(v), 4) for v in equity],
            "buy_hold": [round(float(v), 4) for v in buy_hold],
        },
    }


def latest_and_recent(signals: pd.Series, confidence: pd.Series = None) -> dict:
    """Most recent signal plus the last few BUY/SELL events, for the dashboard."""
    last_date = signals.index[-1]
    events = signals[signals != "HOLD"].tail(8)
    conf = None if confidence is None else metrics.clean(confidence.iloc[-1], 4)
    return {
        "latest_signal": {"date": last_date.strftime("%Y-%m-%d"), "signal": signals.iloc[-1], "confidence": conf},
        "recent_signals": [{"date": d.strftime("%Y-%m-%d"), "signal": s} for d, s in events.items()],
    }


def run_ma_crossover(df: pd.DataFrame, fast: int = 20, slow: int = 50) -> dict:
    if len(df) < slow + 30:
        raise ValueError(f"Need at least {slow + 30} days of prices; got {len(df)}")
    signals = ma_crossover_signals(df["Close"], fast, slow)
    bt = backtest(df["Close"], signals)
    out = {"strategy": "MA_CROSSOVER", "parameters": {"fast": fast, "slow": slow, "cost": COST},
           "model": None, **latest_and_recent(signals), "backtest": bt["summary"], "curve": bt["curve"]}
    return out
