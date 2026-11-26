"""EDA script: same analysis as eda_analysis.ipynb, runnable from the terminal.

    python notebooks/eda_analysis.py

Prints the tables and saves every figure to docs/figures/.
"""

# %% [markdown]
# # Exploratory Data Analysis: NSE stock prices
#
# **Project:** Stock portfolio tracker with risk metrics and trading-signal simulation (HCLTech industry project)
# **Data:** `data/dataset.csv` (daily prices from Yahoo Finance, created by `data/download_data.py`). Column meanings are in `data/data_dictionary.csv`.
#
# Questions this notebook answers:
# 1. Is the data clean enough to trust?
# 2. How did each stock perform, and how risky was it?
# 3. Do the stocks move together? (This decides how much diversification the portfolio really has.)
# 4. How do the risk metrics compare? They are calculated with the same `metrics.py` functions the web app uses.
#
# Run the cells from top to bottom. Every figure is also saved as a PNG in `docs/figures/` for the project report.

# %%
import os, sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
if "ipykernel" not in sys.modules:
    matplotlib.use("Agg")                      # no pop-up windows when run as a script
import matplotlib.pyplot as plt

try:
    display
except NameError:                              # running as a plain script
    display = print

HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
ROOT = HERE.parent if HERE.name == "notebooks" else HERE
DATA = Path(os.environ.get("DATASET_CSV", ROOT / "data" / "dataset.csv"))
FIG = Path(os.environ.get("FIG_DIR", ROOT / "docs" / "figures"))
FIG.mkdir(parents=True, exist_ok=True)
if not DATA.exists():
    raise FileNotFoundError(f"{DATA} not found. Run:  python data/download_data.py")

sys.path.insert(0, str(ROOT / "analytics-service"))
import metrics                                  # the same formulas the web app uses

PALETTE = ["#1e4a8c", "#0f9d8a", "#e0a100", "#c2410c", "#7c3aed", "#0e7490", "#be185d", "#4d7c0f"]
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
                     "axes.prop_cycle": matplotlib.cycler(color=PALETTE), "font.size": 10})
IN_NOTEBOOK = "ipykernel" in sys.modules

def finish(fig, name):
    """Save the figure for the report, then show it (notebook) or close it (script)."""
    fig.tight_layout()
    fig.savefig(FIG / f"{name}.png", dpi=130, bbox_inches="tight")
    plt.show() if IN_NOTEBOOK else plt.close(fig)

# %% [markdown]
# ## 1. Load the data and take a first look

# %%
df = pd.read_csv(DATA, parse_dates=["Date"])
print(f"Rows: {len(df):,}    Columns: {df.shape[1]}")
print("Date range:", df["Date"].min().date(), "to", df["Date"].max().date())
display(df.head())
display(df.dtypes.to_frame("dtype"))
display(df.groupby("Symbol")["Date"].agg(rows="count", first="min", last="max"))

# %% [markdown]
# ## 2. Data quality
#
# Before analysing anything, check for the usual problems: missing values, duplicates, impossible prices (for example a High below the Low) and extreme moves. The first `Daily_Return` of each stock is empty by design, so it is excluded from the missing-value count.

# %%
price_cols = ["Open", "High", "Low", "Close"]
checks = pd.Series({
    "Missing values (excluding first-day Daily_Return)": int(df.drop(columns="Daily_Return").isna().sum().sum()),
    "Duplicate Date + Symbol rows": int(df.duplicated(["Date", "Symbol"]).sum()),
    "High below Low": int((df["High"] < df["Low"]).sum()),
    "Close outside the High-Low range": int(((df["Close"] > df["High"] + 1e-9) | (df["Close"] < df["Low"] - 1e-9)).sum()),
    "Non-positive prices": int((df[price_cols] <= 0).any(axis=1).sum()),
    "Zero-volume days (an index has no traded volume)": int((df["Volume"] == 0).sum()),
    "Extreme daily moves (|return| > 20%)": int((df["Daily_Return"].abs() > 0.20).sum()),
}, name="rows affected")
display(checks.to_frame())

# %%
before = len(df)
df = (df.dropna(subset=["Close"]).drop_duplicates(["Date", "Symbol"])
        .sort_values(["Symbol", "Date"]).reset_index(drop=True))
df["Daily_Return"] = df.groupby("Symbol")["Close"].pct_change()      # recompute after cleaning
print(f"Cleaning removed {before - len(df)} rows; {len(df):,} rows remain.")

# %% [markdown]
# ## 3. Prepare the data for analysis
#
# One column per stock, one row per day. Only days on which *every* series has a price are kept, so that comparisons are fair.

# %%
LABEL = lambda s: "NIFTY50" if s == "^NSEI" else s.replace(".NS", "")
close = df.pivot(index="Date", columns="Symbol", values="Close").rename(columns=LABEL).dropna()
assert "NIFTY50" in close.columns, "The NIFTY 50 index is missing: re-run data/download_data.py"
returns = close.pct_change().dropna()
STOCKS = [c for c in close.columns if c != "NIFTY50"]
print(f"{close.shape[0]} common trading days, {len(STOCKS)} stocks plus the NIFTY 50 benchmark")

# %% [markdown]
# ## 4. Summary statistics of daily returns

# %%
summary = pd.DataFrame({
    "mean daily return %": returns.mean() * 100,
    "std dev %": returns.std() * 100,
    "min %": returns.min() * 100,
    "max %": returns.max() * 100,
    "skewness": returns.skew(),
    "excess kurtosis": returns.kurt(),
}).round(3)
display(summary)

# %% [markdown]
# ## 5. Visualisations
#
# ### Figure 1: price performance
# All series are rebased to 100 at the start so stocks with different share prices can be compared.

# %%
rebased = close / close.iloc[0] * 100
fig, ax = plt.subplots(figsize=(11, 5.5))
for col in rebased.columns:
    bench = col == "NIFTY50"
    ax.plot(rebased.index, rebased[col], lw=2.4 if bench else 1.4, ls="--" if bench else "-",
            color="black" if bench else None, label=col)
ax.axhline(100, color="grey", lw=0.8)
ax.set(title="Price performance, rebased to 100 at the start", ylabel="Index level (start = 100)")
ax.legend(ncol=4, frameon=False)
finish(fig, "01_normalised_prices")

# %% [markdown]
# ### Figure 2: distribution of daily returns
# A narrow histogram means a calm stock; long tails mean occasional large moves.

# %%
cols = list(returns.columns)
ncols = 4
nrows = int(np.ceil(len(cols) / ncols))
fig, axes = plt.subplots(nrows, ncols, figsize=(13, 3.1 * nrows), sharex=True)
for i, (ax, col) in enumerate(zip(axes.ravel(), cols)):
    ax.hist(returns[col] * 100, bins=50, color=PALETTE[i % len(PALETTE)], alpha=0.85)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_title(f"{col}  (std {returns[col].std() * 100:.2f}%)", fontsize=10)
for ax in axes.ravel()[len(cols):]:
    ax.axis("off")
fig.suptitle("Distribution of daily returns (%)", y=1.0)
finish(fig, "02_return_distributions")

# %% [markdown]
# ### Figure 3: correlation of daily returns
# Values near 1 mean two stocks move together, so holding both adds little diversification.

# %%
corr = returns.corr()
fig, ax = plt.subplots(figsize=(7.5, 6.5))
im = ax.imshow(corr, cmap="RdYlBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(corr)), corr.columns, rotation=45, ha="right")
ax.set_yticks(range(len(corr)), corr.columns)
ax.grid(False)
for i in range(len(corr)):
    for j in range(len(corr)):
        ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center", fontsize=9)
fig.colorbar(im, ax=ax, shrink=0.8, label="correlation")
ax.set_title("Correlation of daily returns")
finish(fig, "03_correlation_heatmap")

# %% [markdown]
# ### Figure 4: rolling 30-day volatility
# Volatility is not constant: it rises in turbulent periods and falls in calm ones.

# %%
rolling_vol = returns.rolling(30).std() * np.sqrt(252) * 100
fig, ax = plt.subplots(figsize=(11, 5))
for col in rolling_vol.columns:
    bench = col == "NIFTY50"
    ax.plot(rolling_vol.index, rolling_vol[col], lw=2.2 if bench else 1.2, ls="--" if bench else "-",
            color="black" if bench else None, label=col)
ax.set(title="Rolling 30-day volatility (annualised, %)", ylabel="Volatility %")
ax.legend(ncol=4, frameon=False)
finish(fig, "04_rolling_volatility")

# %% [markdown]
# ## 6. Risk metrics
#
# Calculated with `analytics-service/metrics.py`, so the numbers match what the web app shows. Sharpe uses a 7% annual risk-free rate; beta is measured against the NIFTY 50.

# %%
rows = {}
for c in returns.columns:
    rows[c] = {
        "Annual return %": metrics.annualised_return(returns[c]) * 100,
        "Volatility %": metrics.annualised_volatility(returns[c]) * 100,
        "Sharpe ratio": metrics.sharpe_ratio(returns[c]),
        "Beta vs NIFTY50": metrics.beta(returns[c], returns["NIFTY50"]),
        "Max drawdown %": metrics.max_drawdown(close[c]) * 100,
        "1-day VaR 95%": metrics.value_at_risk(returns[c]) * 100,
    }
risk = pd.DataFrame(rows).T.astype(float).round(2)
display(risk)
risk.to_csv(FIG / "risk_metrics.csv")

# %% [markdown]
# ### Figure 5: risk versus return
# Stocks towards the top-left earned more for less risk. The dotted line is the 7% risk-free rate.

# %%
fig, ax = plt.subplots(figsize=(8, 5.5))
for i, c in enumerate(risk.index):
    ax.scatter(risk.loc[c, "Volatility %"], risk.loc[c, "Annual return %"], s=90,
               color="black" if c == "NIFTY50" else PALETTE[i % len(PALETTE)], zorder=3)
    ax.annotate(c, (risk.loc[c, "Volatility %"], risk.loc[c, "Annual return %"]), xytext=(6, 5), textcoords="offset points")
ax.axhline(7, color="grey", ls=":", label="risk-free rate 7%")
ax.set(title="Risk versus return", xlabel="Volatility % (annualised)", ylabel="Annual return %")
ax.legend(frameon=False)
finish(fig, "05_risk_return")

# %% [markdown]
# ### Figure 6: drawdowns
# How far each stock was below its previous peak at any time. Deep, long dips show where an investor would have suffered.

# %%
drawdown = (close / close.cummax() - 1) * 100
fig, ax = plt.subplots(figsize=(11, 5))
for col in drawdown.columns:
    bench = col == "NIFTY50"
    ax.plot(drawdown.index, drawdown[col], lw=2.2 if bench else 1.1, ls="--" if bench else "-",
            color="black" if bench else None, label=col)
ax.set(title="Drawdown from previous peak (%)", ylabel="Drawdown %")
ax.legend(ncol=4, frameon=False, loc="lower left")
finish(fig, "06_drawdowns")

# %% [markdown]
# ## 7. Key findings (calculated from the data above)

# %%
s = risk.loc[STOCKS]
pairs = corr.loc[STOCKS, STOCKS].where(np.triu(np.ones((len(STOCKS), len(STOCKS)), dtype=bool), k=1)).stack()
print(f"Highest annual return : {s['Annual return %'].idxmax()} ({s['Annual return %'].max():.1f}%)")
print(f"Most volatile         : {s['Volatility %'].idxmax()} ({s['Volatility %'].max():.1f}%)")
print(f"Best Sharpe ratio     : {s['Sharpe ratio'].idxmax()} ({s['Sharpe ratio'].max():.2f})")
print(f"Highest beta          : {s['Beta vs NIFTY50'].idxmax()} ({s['Beta vs NIFTY50'].max():.2f})   lowest: {s['Beta vs NIFTY50'].idxmin()} ({s['Beta vs NIFTY50'].min():.2f})")
print(f"Largest drawdown      : {s['Max drawdown %'].idxmin()} ({s['Max drawdown %'].min():.1f}%)")
print(f"Most correlated pair  : {' & '.join(pairs.idxmax())} ({pairs.max():.2f})")
print(f"Least correlated pair : {' & '.join(pairs.idxmin())} ({pairs.min():.2f})")
print(f"Average correlation among the stocks: {pairs.mean():.2f}  (lower means better diversification)")
print("\nPast performance does not predict future returns.")

# %% [markdown]
# ## 8. Your interpretation
#
# Write 4 to 6 sentences in your own words, based on the output above. Suggestions:
# - Which stock gave the best return for its risk, and does the Sharpe ratio agree with the raw return?
# - Which stocks are close to the market (beta near 1) and which are calmer or wilder?
# - How well diversified is the portfolio, given the correlation heatmap and the sector mix?
# - Did data cleaning change anything important? Any limits of this data (Yahoo's adjusted prices, a single time period)?
#
# *(Write here.)*
