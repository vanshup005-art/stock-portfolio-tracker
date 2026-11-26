#!/usr/bin/env python3
"""Download daily prices from Yahoo Finance and save them as data/dataset.csv.

Usage (from the project folder, with the conda environment active):
    python data/download_data.py                 # 5 years of history
    python data/download_data.py --period 2y     # shorter history

The CSV has the columns described in data/data_dictionary.csv:
    Date, Symbol, Open, High, Low, Close, Volume, Daily_Return
"""
import argparse
import sys
import time
from pathlib import Path

import pandas as pd

SYMBOLS = ["RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS", "ITC.NS", "^NSEI"]
COLUMNS = ["Date", "Symbol", "Open", "High", "Low", "Close", "Volume", "Daily_Return"]
DEFAULT_OUT = Path(__file__).resolve().parent / "dataset.csv"


def download(symbol: str, period: str) -> pd.DataFrame:
    """One Yahoo Finance request. Prices are adjusted for splits and dividends."""
    import yfinance as yf
    raw = yf.Ticker(symbol).history(period=period, auto_adjust=True)
    if raw.empty:
        raise ValueError("Yahoo Finance returned no rows")
    return raw


def tidy(symbol: str, raw: pd.DataFrame) -> pd.DataFrame:
    """Turn Yahoo's table into the project's column layout."""
    df = raw[["Open", "High", "Low", "Close", "Volume"]].copy()
    df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
    df.index.name = "Date"
    df = df[~df.index.duplicated(keep="last")].dropna(subset=["Close"]).sort_index()
    df["Symbol"] = symbol
    df["Daily_Return"] = df["Close"].pct_change()          # computed before rounding prices
    df = df.reset_index()
    for col in ["Open", "High", "Low", "Close"]:
        df[col] = df[col].round(2)
    df["Volume"] = df["Volume"].fillna(0).astype("int64")
    df["Daily_Return"] = df["Daily_Return"].round(6)
    df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")
    return df[COLUMNS]


def problems(df: pd.DataFrame) -> dict:
    """Quick sanity checks; returns the number of rows that break each rule."""
    return {
        "duplicate Date+Symbol rows": int(df.duplicated(["Date", "Symbol"]).sum()),
        "High below Low": int((df["High"] < df["Low"]).sum()),
        "non-positive Close": int((df["Close"] <= 0).sum()),
        "missing Close": int(df["Close"].isna().sum()),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", default="5y", choices=["1y", "2y", "5y", "10y"], help="how much history to download")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="output CSV path")
    args = ap.parse_args(argv)

    frames, failed = [], []
    for symbol in SYMBOLS:
        for attempt in range(1, 4):
            try:
                frames.append(tidy(symbol, download(symbol, args.period)))
                print(f"  ok      {symbol:<14} {len(frames[-1]):>5} rows")
                break
            except Exception as exc:
                if attempt == 3:
                    failed.append(symbol)
                    print(f"  FAILED  {symbol:<14} {exc}")
                else:
                    time.sleep(2 * attempt)

    if not frames:
        print("\nNo data downloaded. Check your internet connection and try again.")
        return 1

    data = pd.concat(frames, ignore_index=True).sort_values(["Symbol", "Date"]).reset_index(drop=True)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(out, index=False)

    print(f"\nSaved {out}")
    print(f"  Rows: {len(data):,}   Columns: {data.shape[1]}   Symbols: {data['Symbol'].nunique()}")
    print(f"  Date range: {data['Date'].min()} to {data['Date'].max()}")
    issues = {k: v for k, v in problems(data).items() if v}
    print("  Data checks:", issues if issues else "all passed")
    print("\nCopy the row and column counts into section 5 of your synopsis.")
    if "^NSEI" in failed:
        print("WARNING: the NIFTY 50 index failed to download, so beta cannot be calculated.")
    return 0 if not failed else 2


if __name__ == "__main__":
    sys.exit(main())
