"""Market data access: live prices from Yahoo Finance with a local CSV fallback.

If Yahoo Finance cannot be reached (no internet, rate limit), the service falls
back to data/dataset.csv so the app keeps working, and says so in the response
through the "source" field.
"""
import logging
import os
import time
from datetime import datetime

import pandas as pd

log = logging.getLogger("market_data")

BENCHMARK = "^NSEI"  # NIFTY 50
CSV_FALLBACK = os.environ.get(
    "DATASET_CSV", os.path.join(os.path.dirname(__file__), "..", "data", "dataset.csv"))
PERIOD_DAYS = {"1mo": 30, "3mo": 90, "6mo": 182, "1y": 365, "2y": 730, "5y": 1825}
HISTORY_TTL = 3600   # seconds to keep downloaded history in memory
QUOTE_TTL = 30       # seconds to keep a live quote in memory

_history_cache = {}
_quote_cache = {}


class NoDataError(Exception):
    """Raised when neither Yahoo Finance nor the CSV has data for a symbol."""


def _from_csv(symbol: str, period: str) -> pd.DataFrame:
    if not os.path.exists(CSV_FALLBACK):
        raise NoDataError(f"No live data and no fallback file for {symbol}")
    df = pd.read_csv(CSV_FALLBACK, parse_dates=["Date"])
    df = df[df["Symbol"] == symbol].set_index("Date").sort_index()
    if df.empty:
        raise NoDataError(f"No data for symbol {symbol}")
    cutoff = df.index.max() - pd.Timedelta(days=PERIOD_DAYS.get(period, 365))
    return df.loc[df.index >= cutoff, ["Open", "High", "Low", "Close", "Volume"]]


def get_history(symbol: str, period: str = "1y"):
    """Return (DataFrame of OHLCV indexed by date, source) where source is 'live' or 'cached'."""
    if period not in PERIOD_DAYS:
        raise ValueError(f"period must be one of {list(PERIOD_DAYS)}")
    key = (symbol, period)
    hit = _history_cache.get(key)
    if hit and time.time() - hit[0] < HISTORY_TTL:
        return hit[1], hit[2]
    try:
        import yfinance as yf
        df = yf.Ticker(symbol).history(period=period, auto_adjust=True)
        if df.empty:
            raise NoDataError("empty response")
        df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
        df = df[["Open", "High", "Low", "Close", "Volume"]]
        source = "live"
    except Exception as exc:  # network error, rate limit, unknown ticker ...
        log.warning("Live download failed for %s (%s); using CSV fallback", symbol, exc)
        df, source = _from_csv(symbol, period), "cached"
    _history_cache[key] = (time.time(), df, source)
    return df, source


def get_quote(symbol: str) -> dict:
    """Latest price for a symbol, with day change and where the number came from."""
    hit = _quote_cache.get(symbol)
    if hit and time.time() - hit[0] < QUOTE_TTL:
        return hit[1]
    try:
        import yfinance as yf
        info = yf.Ticker(symbol).fast_info
        price, prev = float(info["last_price"]), float(info["previous_close"])
        source = "live"
    except Exception as exc:
        log.warning("Live quote failed for %s (%s); using last close", symbol, exc)
        df, _ = get_history(symbol, "1mo")
        closes = df["Close"]
        price = float(closes.iloc[-1])
        prev = float(closes.iloc[-2]) if len(closes) > 1 else price
        source = "cached"
    quote = {
        "symbol": symbol,
        "price": round(price, 2),
        "previous_close": round(prev, 2),
        "change_pct": round((price / prev - 1) * 100, 2) if prev else 0.0,
        "source": source,
        "as_of": datetime.now().isoformat(timespec="seconds"),
    }
    _quote_cache[symbol] = (time.time(), quote)
    return quote
