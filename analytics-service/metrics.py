"""Risk and return metrics used by the portfolio tracker.

All functions work on pandas Series of daily prices or daily returns.
Annualisation uses 252 trading days, the usual convention for equities.
"""
import numpy as np
import pandas as pd

TRADING_DAYS = 252
DEFAULT_RISK_FREE = 0.07  # annual risk-free rate (approx. Indian 10-year G-Sec yield)


def clean(x, digits=6):
    """Convert numpy numbers to plain floats; NaN / inf become None so JSON stays valid."""
    if x is None:
        return None
    x = float(x)
    if np.isnan(x) or np.isinf(x):
        return None
    return round(x, digits)


def daily_returns(prices: pd.Series) -> pd.Series:
    return prices.pct_change().dropna()


def annualised_return(returns: pd.Series) -> float:
    if len(returns) == 0:
        return 0.0
    growth = (1 + returns).prod()
    return float(growth ** (TRADING_DAYS / len(returns)) - 1)


def annualised_volatility(returns: pd.Series) -> float:
    if len(returns) < 2:
        return 0.0
    return float(returns.std(ddof=1) * np.sqrt(TRADING_DAYS))


def sharpe_ratio(returns: pd.Series, risk_free: float = DEFAULT_RISK_FREE) -> float:
    """Annualised Sharpe ratio = mean(excess return) / std(excess return) * sqrt(252)."""
    if len(returns) < 2:
        return 0.0
    daily_rf = (1 + risk_free) ** (1 / TRADING_DAYS) - 1
    excess = returns - daily_rf
    sd = excess.std(ddof=1)
    if np.isnan(sd) or sd < 1e-12:  # no real variation, ratio is meaningless
        return 0.0
    return float(excess.mean() / sd * np.sqrt(TRADING_DAYS))


def beta(asset_returns: pd.Series, market_returns: pd.Series):
    """Beta = Cov(asset, market) / Var(market), using the dates both series share."""
    both = pd.concat([asset_returns, market_returns], axis=1, join="inner").dropna()
    if len(both) < 2:
        return None
    cov = np.cov(both.iloc[:, 0], both.iloc[:, 1], ddof=1)
    if cov[1, 1] < 1e-14:  # market did not move
        return None
    return float(cov[0, 1] / cov[1, 1])


def max_drawdown(prices: pd.Series) -> float:
    """Largest fall from a previous peak, as a negative fraction (-0.25 = -25%)."""
    if len(prices) == 0:
        return 0.0
    drawdown = prices / prices.cummax() - 1
    return float(drawdown.min())


def value_at_risk(returns: pd.Series, level: float = 0.95) -> float:
    """One-day historical VaR as a positive fraction of value (0.02 = 2% loss)."""
    if len(returns) == 0:
        return 0.0
    return float(-np.percentile(returns, (1 - level) * 100))


def risk_summary(prices: pd.Series, market_prices: pd.Series = None,
                 risk_free: float = DEFAULT_RISK_FREE) -> dict:
    """All headline metrics for one price series, optionally against a market index."""
    rets = daily_returns(prices)
    out = {
        "observations": int(len(rets)),
        "annual_return": clean(annualised_return(rets)),
        "volatility": clean(annualised_volatility(rets)),
        "sharpe_ratio": clean(sharpe_ratio(rets, risk_free)),
        "max_drawdown": clean(max_drawdown(prices)),
        "var_95": clean(value_at_risk(rets, 0.95)),
        "beta": None,
    }
    if market_prices is not None:
        out["beta"] = clean(beta(rets, daily_returns(market_prices)))
    return out
