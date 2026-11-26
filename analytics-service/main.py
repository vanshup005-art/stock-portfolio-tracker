"""Analytics service - REST API used by the Spring Boot backend.

Run:  uvicorn main:app --reload --port 8000
Docs: http://localhost:8000/docs
"""
from datetime import date
from typing import List, Literal

from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import market_data
import metrics
import ml_models
import portfolio

app = FastAPI(title="Portfolio Analytics Service", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:8080"],
                   allow_methods=["*"], allow_headers=["*"])

SYMBOL = Path(..., pattern=r"^[A-Za-z0-9.^&-]{1,20}$", description="Ticker, e.g. TCS.NS")


class TradeIn(BaseModel):
    symbol: str = Field(pattern=r"^[A-Za-z0-9.^&-]{1,20}$")
    trade_type: Literal["BUY", "SELL"]
    quantity: int = Field(gt=0)
    price: float = Field(gt=0)
    fees: float = Field(default=0, ge=0)
    trade_date: date


class AnalyzeRequest(BaseModel):
    trades: List[TradeIn] = Field(min_length=1)
    period: str = "1y"
    risk_free_rate: float = Field(default=metrics.DEFAULT_RISK_FREE, ge=0, le=0.5)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/quote/{symbol}")
def quote(symbol: str = SYMBOL):
    try:
        return market_data.get_quote(symbol)
    except market_data.NoDataError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get("/history/{symbol}")
def history(symbol: str = SYMBOL, period: str = Query("1y")):
    try:
        df, source = market_data.get_history(symbol, period)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except market_data.NoDataError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {
        "symbol": symbol,
        "source": source,
        "dates": [d.strftime("%Y-%m-%d") for d in df.index],
        "close": [round(float(v), 2) for v in df["Close"]],
        "volume": [int(v) for v in df["Volume"]],
    }


@app.get("/risk/{symbol}")
def risk(symbol: str = SYMBOL, period: str = Query("1y"),
         risk_free_rate: float = Query(metrics.DEFAULT_RISK_FREE, ge=0, le=0.5)):
    try:
        df, source = market_data.get_history(symbol, period)
        bench, _ = market_data.get_history(market_data.BENCHMARK, period)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except market_data.NoDataError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    result = metrics.risk_summary(df["Close"], bench["Close"], risk_free_rate)
    result.update({"symbol": symbol, "period": period, "source": source})
    return result


@app.post("/portfolio/analyze")
def analyze(req: AnalyzeRequest):
    try:
        return portfolio.analyze([t.model_dump() for t in req.trades], req.period, req.risk_free_rate)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except market_data.NoDataError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get("/signals/{symbol}")
def trading_signals(symbol: str = SYMBOL,
                    strategy: Literal["MA_CROSSOVER", "RANDOM_FOREST", "LSTM"] = Query("MA_CROSSOVER"),
                    period: str = Query("5y")):
    """Latest signal and a historical back-test for one stock (simulation only)."""
    try:
        df, source = market_data.get_history(symbol, period)
        result = ml_models.run_strategy(strategy, df)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except market_data.NoDataError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except RuntimeError as exc:          # e.g. TensorFlow not installed
        raise HTTPException(status_code=501, detail=str(exc))
    result.update({"symbol": symbol, "period": period, "source": source})
    return result
