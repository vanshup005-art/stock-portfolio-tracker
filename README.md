# Stock Portfolio Tracker

A web application that tracks a stock portfolio with near-real-time prices, shows profit and loss, calculates risk metrics (Sharpe ratio, beta, volatility, drawdown, VaR) and simulates algorithmic trading signals on historical data.

Built for the **HCLTech Career Shaper Programme, Industry Project (Digital-Data-AI/ML)**.

- **Author:** *(your name)*, Roll No. *(your roll number)*, *(your college)*
- **Mentor:** *(mentor name)*

> Educational project. Signals are simulations on historical prices and are not investment advice.

## Screenshots

| Dashboard | Trades | Signal simulation |
|---|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Trades](docs/screenshots/trades.png) | ![Signals](docs/screenshots/signals.png) |

## Features

- **Portfolio tracking:** add and delete buy/sell trades, with a rule that blocks selling shares you do not hold.
- **Live prices:** quotes from Yahoo Finance, refreshed automatically every 30 or 60 seconds, with an NSE market open/closed indicator. If Yahoo is unreachable the app falls back to `data/dataset.csv` and labels the prices "cached".
- **P&L dashboard:** market value, today's P&L, realised and unrealised P&L, allocation by stock and by sector.
- **Risk metrics:** Sharpe ratio, beta against NIFTY 50, annual return, volatility, maximum drawdown and 95% one-day Value at Risk, for the whole portfolio and for each stock.
- **Signal simulation:** three strategies back-tested with a 0.1% trading cost and no look-ahead: moving-average crossover (rule), Random Forest (scikit-learn) and LSTM (TensorFlow). ML models are judged on unseen test data and compared with a simple baseline.
- **EDA:** notebook with data-quality checks and six visualisations.

## Architecture

```
 Browser (HTML / CSS / JavaScript, SVG charts)
        |  http://localhost:8080
        v
 Spring Boot backend (Java 17, REST API, JPA)  --->  SQL database (H2 for development, MySQL ready)
        |  http://localhost:8000
        v
 Python analytics service (FastAPI, pandas, scikit-learn, TensorFlow)
        |
        v
 Yahoo Finance (yfinance)   +   data/dataset.csv (offline fallback)
```

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, vanilla JavaScript, hand-written SVG charts |
| Backend | Java 17, Spring Boot 3.3, Spring Data JPA, Bean Validation |
| Database | SQL: H2 (development) or MySQL, schema in `database/schema.sql` |
| Analytics / ML | Python 3.11, FastAPI, pandas, NumPy, scikit-learn, TensorFlow/Keras |
| Data | Yahoo Finance through `yfinance` |

## Project structure

```
stock-portfolio-tracker/
├── analytics-service/     Python service: metrics, P&L, signals, ML models, unit tests
├── backend/               Spring Boot app, REST API and the web dashboard (src/main/resources/static)
├── database/              schema.sql and seed.sql
├── data/                  data_dictionary.csv, download_data.py, dataset.csv (after download)
├── notebooks/             EDA notebook and script
└── docs/                  Synopsis, SRS, report, declaration, figures, screenshots
```

## Getting started

### Prerequisites
- Python 3.11 (3.12 also works; TensorFlow may not support 3.13)
- Java 17 or newer, and Maven 3.9+
- Internet access for live prices and the first download of libraries

The simplest setup on macOS or Linux is conda:

```bash
conda create -n stocktracker python=3.11 -y
conda activate stocktracker
conda install -c conda-forge openjdk=21 maven -y
conda deactivate && conda activate stocktracker
```

### 1. Install the Python packages
```bash
pip install -r analytics-service/requirements-ml.txt
pip install -r notebooks/requirements-eda.txt        # only needed for the EDA notebook
```

### 2. Download the dataset (optional but recommended)
```bash
python data/download_data.py
```
This creates `data/dataset.csv`, which the app uses as an offline backup and the EDA notebook uses as its input.

### 3. Start the two servers (two terminal tabs)
Tab 1, Python analytics service:
```bash
conda activate stocktracker
cd analytics-service
python -m uvicorn main:app --port 8000
```
Tab 2, Spring Boot backend and dashboard:
```bash
conda activate stocktracker
cd backend
mvn spring-boot:run
```

### 4. Open the app
Go to **http://localhost:8080**. The first load takes 10 to 20 seconds while prices download.
Check that both services are connected at http://localhost:8080/api/status, which should show `{"backend":"ok","analytics":"ok"}`.

A demo portfolio with six sample trades is created automatically on first start. The H2 database file lives in `backend/h2-data/`; delete that folder to reset everything.

## Running the tests
```bash
cd analytics-service && python -m pytest -v      # 22 tests: metrics, portfolio maths, signals, back-test
cd backend && mvn test                           # 6 tests: schema, entities, demo data, holdings rule
```

## REST API (Spring Boot, port 8080)

| Method and path | Purpose |
|---|---|
| `GET /api/status` | Backend and analytics-service health |
| `GET /api/stocks`, `POST /api/stocks` | List stocks, add a stock |
| `GET /api/portfolios`, `POST /api/portfolios` | List and create portfolios |
| `GET /api/portfolios/{id}/trades` | Trades of a portfolio |
| `POST /api/portfolios/{id}/trades` | Add a trade |
| `DELETE /api/portfolios/{id}/trades/{tradeId}` | Delete a trade |
| `GET /api/portfolios/{id}/dashboard?period=1y` | P&L, holdings, allocation and risk metrics |
| `GET /api/market/quote/{symbol}` | Latest price |
| `GET /api/market/history/{symbol}?period=1y` | Price history |
| `GET /api/market/risk/{symbol}?period=1y` | Risk metrics of one stock |
| `POST /api/market/prices/{symbol}/refresh` | Store price history in the `price_history` table |
| `GET /api/signals/{symbol}?strategy=MA_CROSSOVER` | Run a strategy (`MA_CROSSOVER`, `RANDOM_FOREST`, `LSTM`) |
| `GET /api/signals/{symbol}/log` | Recent signals |
| `GET /api/backtests/{symbol}` | Recent back-test results |
| `GET /api/backtests/leaderboard` | Average Sharpe ratio and return per strategy (SQL `GROUP BY`) |

The Python service has its own interactive documentation at http://localhost:8000/docs.

## How the numbers are calculated

| Metric | Definition |
|---|---|
| Daily return | `Close(t) / Close(t-1) - 1` |
| Sharpe ratio | `mean(r - rf) / std(r - rf) * sqrt(252)`, with a 7% annual risk-free rate |
| Beta | `Cov(stock, NIFTY 50) / Var(NIFTY 50)` on shared trading days |
| Volatility | `std(daily returns) * sqrt(252)` |
| Maximum drawdown | Largest fall from a previous peak |
| VaR (95%, 1 day) | 5th percentile of daily returns, shown as a positive loss |
| Cost basis | Weighted-average cost; buy fees are added to cost, sell fees reduce profit |
| Portfolio risk | Today's weights applied to each stock's historical daily returns |

## Limitations

- Prices come from Yahoo Finance's free feed, which can be delayed. "Live" here means automatic refresh every 30 to 60 seconds, not tick-by-tick streaming.
- Risk metrics use daily history and update on **Refresh**, not on every price tick.
- Market open/closed status uses NSE trading hours and ignores exchange holidays.
- The ML models predict next-day direction, which is very hard. Expect results close to the baseline; the app shows this openly.
- There is no user login. The database holds no personal data.

## Data

`data/data_dictionary.csv` describes every column of `dataset.csv` and of the six database tables.

## AI assistance disclosure

An AI assistant (Claude, by Anthropic) was used to help write and review parts of the code and documentation of this project. The author reviewed, ran and tested the work. Details are in the Appendix of the project report and in the signed Ethical Compliance Declaration.
