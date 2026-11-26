"""Portfolio maths: positions, P&L, allocation and portfolio-level risk.

Cost basis uses the weighted-average-cost method. Buy fees are added to the
cost basis; sell fees are deducted from realised profit.
"""
from datetime import date

import pandas as pd

import market_data
import metrics


def build_positions(trades: list) -> dict:
    """Replay trades in date order and return {symbol: {qty, cost, realised}}."""
    ordered = sorted(trades, key=lambda t: (t["trade_date"], 0 if t["trade_type"] == "BUY" else 1))
    positions = {}
    for t in ordered:
        p = positions.setdefault(t["symbol"], {"qty": 0, "cost": 0.0, "realised": 0.0})
        if t["trade_type"] == "BUY":
            p["cost"] += t["quantity"] * t["price"] + t["fees"]
            p["qty"] += t["quantity"]
        else:
            if t["quantity"] > p["qty"]:
                raise ValueError(f"Cannot sell {t['quantity']} {t['symbol']}: only {p['qty']} held on {t['trade_date']}")
            avg = p["cost"] / p["qty"]
            p["realised"] += (t["price"] - avg) * t["quantity"] - t["fees"]
            p["cost"] -= avg * t["quantity"]
            p["qty"] -= t["quantity"]
    return positions


def value_positions(positions: dict, prices: dict) -> list:
    """Attach market value and unrealised P&L to every open position."""
    rows = []
    for symbol, p in positions.items():
        if p["qty"] == 0:
            continue
        last = prices[symbol]
        mv = p["qty"] * last
        rows.append({
            "symbol": symbol,
            "quantity": p["qty"],
            "avg_cost": round(p["cost"] / p["qty"], 2),
            "last_price": round(last, 2),
            "invested": round(p["cost"], 2),
            "market_value": round(mv, 2),
            "unrealised_pnl": round(mv - p["cost"], 2),
            "unrealised_pnl_pct": round((mv / p["cost"] - 1) * 100, 2),
        })
    total = sum(r["market_value"] for r in rows)
    for r in rows:
        r["weight_pct"] = round(r["market_value"] / total * 100, 2) if total else 0.0
    return rows


def analyze(trades: list, period: str = "1y", risk_free: float = metrics.DEFAULT_RISK_FREE,
            history_loader=market_data.get_history, quote_loader=market_data.get_quote) -> dict:
    """Full dashboard payload for one portfolio."""
    positions = build_positions(trades)
    open_symbols = [s for s, p in positions.items() if p["qty"] > 0]
    realised = sum(p["realised"] for p in positions.values())

    prices, histories, sources = {}, {}, set()
    for s in open_symbols:
        q = quote_loader(s)
        prices[s] = q["price"]
        sources.add(q["source"])
        histories[s], _ = history_loader(s, period)

    rows = value_positions(positions, prices)
    invested = sum(r["invested"] for r in rows)
    value = sum(r["market_value"] for r in rows)
    unrealised = value - invested

    result = {
        "summary": {
            "invested": round(invested, 2),
            "market_value": round(value, 2),
            "unrealised_pnl": round(unrealised, 2),
            "realised_pnl": round(realised, 2),
            "total_pnl": round(unrealised + realised, 2),
            "return_pct": round(unrealised / invested * 100, 2) if invested else 0.0,
            "price_source": "live" if sources == {"live"} else ("cached" if sources else "none"),
        },
        "holdings": rows,
        "risk": None,
    }
    if not rows:
        return result

    # Portfolio returns: today's weights applied to each stock's daily returns.
    closes = pd.DataFrame({s: histories[s]["Close"] for s in open_symbols}).dropna()
    rets = closes.pct_change().dropna()
    weights = pd.Series({r["symbol"]: r["market_value"] / value for r in rows})
    port_rets = (rets * weights[rets.columns]).sum(axis=1)
    port_curve = (1 + port_rets).cumprod()

    market, _ = history_loader(market_data.BENCHMARK, period)
    market_rets = metrics.daily_returns(market["Close"])

    risk = {
        "observations": int(len(port_rets)),
        "annual_return": metrics.clean(metrics.annualised_return(port_rets)),
        "volatility": metrics.clean(metrics.annualised_volatility(port_rets)),
        "sharpe_ratio": metrics.clean(metrics.sharpe_ratio(port_rets, risk_free)),
        "beta": metrics.clean(metrics.beta(port_rets, market_rets)),
        "max_drawdown": metrics.clean(metrics.max_drawdown(port_curve)),
        "var_95": metrics.clean(metrics.value_at_risk(port_rets, 0.95)),
        "risk_free_rate": risk_free,
        "period": period,
    }
    risk["per_stock"] = {s: metrics.risk_summary(histories[s]["Close"], market["Close"], risk_free)
                         for s in open_symbols}
    result["risk"] = risk
    return result
