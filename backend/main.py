"""
TimeCopilot Stock Forecaster — FastAPI Backend
==============================================
This is the BRAIN of the application. It:
1. Fetches OHLCV stock data from Yahoo Finance
2. Runs TimeCopilot forecasting pipeline
3. Returns JSON results to the frontend

HOW TO RUN:
    uvicorn main:app --reload --port 8000
    Then open: http://localhost:8000/docs  (auto-generated API docs)
"""

import os
import json
from datetime import datetime, timedelta
from typing import List, Optional

import pandas as pd
import numpy as np
import yfinance as yf
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# ── Load environment variables (.env file) ───────────────────
load_dotenv()
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")

# ── Create FastAPI application ───────────────────────────────
app = FastAPI(
    title="TimeCopilot Stock Forecaster",
    description="Agentic AI forecasting for Indian and global stocks",
    version="1.0.0"
)

# ── CORS: Allow frontend to talk to backend ──────────────────
# This is CRITICAL — without this, your browser will block requests
# from frontend (port 5500) to backend (port 8000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # In production, restrict to your domain
    allow_credentials=True,
    allow_methods=["*"],        # GET, POST, PUT, DELETE, etc.
    allow_headers=["*"],
)

# ================================================================
# PYDANTIC MODELS (Data shapes for request/response)
# These define the JSON structure the API accepts and returns
# ================================================================

class ForecastRequest(BaseModel):
    """What the frontend sends to us"""
    ticker: str                         # e.g. "RELIANCE.NS"
    horizon: int = 30                   # How many days to forecast
    query: Optional[str] = None        # Natural language question

class StockData(BaseModel):
    """OHLCV data for one trading day"""
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int

class ForecastResult(BaseModel):
    """What we send back to the frontend"""
    ticker: str
    company_name: str
    current_price: float
    forecast_price: float
    price_change_pct: float
    signal: str                         # BUY / SELL / HOLD
    confidence: int                     # 0-100
    ohlcv: List[StockData]             # Historical data
    forecast_dates: List[str]
    forecast_values: List[float]
    forecast_lower: List[float]        # Lower confidence interval
    forecast_upper: List[float]        # Upper confidence interval
    best_model: str
    llm_explanation: Optional[str]

# ================================================================
# THE 100 COMPANIES — NSE/BSE INDIA + US MARKET
# Format: [ticker, company_name, sector, exchange]
# ================================================================

INDIA_STOCKS = [
    # --- NIFTY  INDIA ---
    ["RELIANCE.NS",    "Reliance Industries",      "Energy",        "NSE"],
    ["TCS.NS",         "Tata Consultancy Services", "IT",           "NSE"],
    ["HDFCBANK.NS",    "HDFC Bank",                "Banking",       "NSE"],
    ["INFY.NS",        "Infosys",                  "IT",            "NSE"],
    ["ICICIBANK.NS",   "ICICI Bank",               "Banking",       "NSE"],
    ["HINDUNILVR.NS",  "Hindustan Unilever",        "FMCG",         "NSE"],
    ["ITC.NS",         "ITC Limited",              "FMCG",          "NSE"],
    ["SBIN.NS",        "State Bank of India",       "Banking",      "NSE"],
    ["BHARTIARTL.NS",  "Bharti Airtel",             "Telecom",      "NSE"],
    ["KOTAKBANK.NS",   "Kotak Mahindra Bank",       "Banking",      "NSE"],
    ["LT.NS",          "Larsen & Toubro",           "Infra",        "NSE"],
    ["WIPRO.NS",       "Wipro",                     "IT",           "NSE"],
   
]




ALL_STOCKS = INDIA_STOCKS  # Total stocks

# ================================================================
# HELPER FUNCTIONS
# ================================================================

def fetch_ohlcv(ticker: str, days: int = 365) -> pd.DataFrame:
    """
    Fetch OHLCV data from Yahoo Finance.

    HOW IT WORKS:
    - yfinance connects to Yahoo Finance (free, no API key)
    - Returns a DataFrame with columns: Open, High, Low, Close, Volume
    - Index is the date

    TICKER FORMATS:
    - NSE India:  RELIANCE.NS
    - BSE India:  RELIANCE.BO
    - US Stocks:  AAPL, MSFT (no suffix)
    - Indices:    ^NSEI (Nifty 50), ^BSESN (Sensex)
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    stock = yf.Ticker(ticker)
    df = stock.history(start=start_date.strftime("%Y-%m-%d"),
                       end=end_date.strftime("%Y-%m-%d"))

    if df.empty:
        raise HTTPException(status_code=404,
                            detail=f"No data found for ticker: {ticker}")

    df = df[['Open', 'High', 'Low', 'Close', 'Volume']].copy()
    df.index = df.index.tz_localize(None)  # Remove timezone info
    return df


def mock_forecast(df: pd.DataFrame, horizon: int = 30) -> dict:
    """
    SIMPLE MOCK FORECAST (when TimeCopilot is not installed).
    Uses a basic trend + noise model.

    In PRODUCTION, replace this with real TimeCopilot call:
        from timecopilot import TimeCopilot
       tc = TimeCopilot(llm="google:gemini-2.0-flash")
        result = tc.forecast(df=tc_df, h=horizon)

    WHY MOCK? So you can test the full frontend/backend pipeline
    without needing expensive API keys or GPU for foundation models.
    """
    close_prices = df['Close'].values
    last_price = float(close_prices[-1])

    # Simple linear trend from last 30 days
    recent = close_prices[-30:]
    trend = (recent[-1] - recent[0]) / len(recent)

    # Generate forecast with trend + random noise
    np.random.seed(42)  # Reproducible
    forecast_vals = []
    for i in range(horizon):
        noise = np.random.normal(0, last_price * 0.008)
        val = last_price + trend * (i + 1) + noise
        forecast_vals.append(round(float(val), 2))

    # Confidence intervals (±2% bands)
    lower = [v * 0.97 for v in forecast_vals]
    upper = [v * 1.03 for v in forecast_vals]

    # Generate forecast dates (skip weekends)
    dates = []
    current = datetime.now()
    count = 0
    while count < horizon:
        current += timedelta(days=1)
        if current.weekday() < 5:  # Mon-Fri only
            dates.append(current.strftime("%Y-%m-%d"))
            count += 1

    return {
        "forecast_values": forecast_vals,
        "forecast_lower": lower,
        "forecast_upper": upper,
        "forecast_dates": dates,
        "best_model": "Trend + Noise (Mock — install TimeCopilot for real forecasts)"
    }


def calculate_signal(current: float, forecast: float, confidence: int) -> str:
    """Determine BUY/SELL/HOLD based on price direction and confidence"""
    change_pct = (forecast - current) / current * 100
    if change_pct > 3 and confidence > 70:
        return "BUY"
    elif change_pct < -3 and confidence > 65:
        return "SELL"
    else:
        return "HOLD"


# ================================================================
# API ENDPOINTS
# ================================================================

@app.get("/")
def root():
    """Health check — open in browser to confirm server is running"""
    return {
        "status": "running",
        "message": "TimeCopilot Stock Forecaster API",
        "docs": "Visit /docs for interactive API documentation",
        "endpoints": ["/stocks", "/forecast/{ticker}", "/batch-forecast"]
    }


@app.get("/stocks")
def get_all_stocks(market: str = Query(default="all", description="Filter: 'india', 'us', or 'all'")):
    """
    Returns the full list of 100 stocks.
    The frontend calls this on page load to populate the table.
    """
    if market == "india":
        stocks = INDIA_STOCKS
    elif market == "us":
        stocks = US_STOCKS
    else:
        stocks = ALL_STOCKS

    return {
        "count": len(stocks),
        "stocks": [
            {"ticker": s[0], "company": s[1], "sector": s[2], "exchange": s[3]}
            for s in stocks
        ]
    }


@app.get("/ohlcv/{ticker}")
def get_ohlcv(ticker: str, days: int = Query(default=365, description="History in days")):
    """
    Fetch raw OHLCV data for a ticker.
    Frontend uses this to draw the price chart.

    Example: GET /ohlcv/RELIANCE.NS?days=365
    """
    df = fetch_ohlcv(ticker, days)

    # Convert to list of dicts for JSON response
    records = []
    for date, row in df.iterrows():
        records.append({
            "date": str(date.date()),
            "open": round(float(row['Open']), 2),
            "high": round(float(row['High']), 2),
            "low": round(float(row['Low']), 2),
            "close": round(float(row['Close']), 2),
            "volume": int(row['Volume'])
        })

    return {
        "ticker": ticker,
        "days": days,
        "count": len(records),
        "data": records
    }


@app.get("/forecast/{ticker}")
def get_forecast(
    ticker: str,
    horizon: int = Query(default=30, description="Forecast horizon in days"),
    query: str = Query(default=None, description="Natural language question")
):
    """
    THE MAIN ENDPOINT — Runs the full TimeCopilot forecasting pipeline.

    What happens here:
    1. Fetch OHLCV from Yahoo Finance
    2. Prepare data in TimeCopilot format (ds, y, unique_id columns)
    3. Run TimeCopilot agent (or mock if not installed)
    4. Return forecast + signal + explanation

    Example: GET /forecast/RELIANCE.NS?horizon=30
    """
    # Step 1: Get historical data
    df = fetch_ohlcv(ticker, days=500)  # Need enough history for CV

    # Step 2: Try real TimeCopilot, fallback to mock
    try:
        from forecast_engine import run_statistical_forecaster

        # Convert to TimeCopilot format
        tc_df = df[['Close']].reset_index()
        tc_df.columns = ['ds', 'y']
        tc_df['unique_id'] = ticker
        tc_df['ds'] = pd.to_datetime(tc_df['ds'])
        
        # FIX: Ensure strictly continuous business days for timecopilot (statsforecast)
        tc_df.set_index('ds', inplace=True)
        tc_df = tc_df.groupby('unique_id').resample('B').ffill().drop('unique_id', axis=1).reset_index()

        openai_key = os.getenv("GOOGLE_API_KEY", "")
        # Use Agent only if a valid API key exists
        if openai_key and "your-key-here" not in openai_key:
            from timecopilot import TimeCopilot
            tc_llm = os.getenv("TIMECOPILOT_LLM", "google:gemini-2.0-flash")
            tc = TimeCopilot(llm=tc_llm)
            result = tc.forecast(df=tc_df, h=horizon, query=query)

            forecast_data = {
                "forecast_values": result.output.forecast_df['TimeGPT'].tolist(),
                "forecast_lower": result.output.forecast_df.get('TimeGPT-lo-90', pd.Series()).tolist() if 'TimeGPT-lo-90' in result.output.forecast_df.columns else [],
                "forecast_upper": result.output.forecast_df.get('TimeGPT-hi-90', pd.Series()).tolist() if 'TimeGPT-hi-90' in result.output.forecast_df.columns else [],
                "forecast_dates": result.output.forecast_df['ds'].astype(str).tolist(),
                "best_model": str(result.output.best_model),
            }
            llm_explanation = getattr(result.output, 'user_query_response', None)
        else:
            # Fallback to local statistical models
            res = run_statistical_forecaster(tc_df, horizon=horizon)
            f_df = res["forecast_df"]
            best_col = "AutoARIMA" if "AutoARIMA" in f_df.columns else f_df.columns[-1]
            
            forecast_data = {
                "forecast_values": f_df[best_col].tolist(),
                "forecast_lower": [],
                "forecast_upper": [],
                "forecast_dates": f_df['ds'].astype(str).tolist(),
                "best_model": f"TimeCopilot ({best_col})"
            }
            llm_explanation = "Using local statistical model via TimeCopilot. Add OPENAI_API_KEY for Agent interpretation."

    except ImportError as e:
        import traceback
        traceback.print_exc()
        print(f"TimeCopilot/agent failed, falling back to mock: {e}")
        forecast_data = mock_forecast(df, horizon)
        llm_explanation = (
            f"[MOCK] Based on recent trend analysis of {ticker}, "
            f"the model projects a {'upward' if forecast_data['forecast_values'][-1] > df['Close'].iloc[-1] else 'downward'} "
            f"movement over the next {horizon} days. Install TimeCopilot + set OPENAI_API_KEY for real LLM explanations."
        ) if query else None
    except Exception as e:
        import traceback
        traceback.print_exc()
        try:
            from forecast_engine import run_statistical_forecaster
            res = run_statistical_forecaster(tc_df, horizon=horizon)
            f_df = res["forecast_df"]
            best_col = "AutoARIMA" if "AutoARIMA" in f_df.columns else (f_df.columns[-1] if len(f_df.columns) > 0 else "N/A")
            
            if best_col != "N/A" and best_col in f_df.columns:
                f_vals = f_df[best_col].tolist()
            else:
                f_vals = []

            forecast_data = {
                "forecast_values": f_vals,
                "forecast_lower": [],
                "forecast_upper": [],
                "forecast_dates": f_df['ds'].astype(str).tolist() if 'ds' in f_df.columns else [],
                "best_model": f"TimeCopilot ({best_col})"
            }
            llm_explanation = f"TimeCopilot Agent API failed ({type(e).__name__}). Used local statistical models ({best_col}) instead."
        except Exception as inner_e:
            import traceback
            traceback.print_exc()
            print(f"TimeCopilot Statistical Model also failed, falling back to mock: {inner_e}")
            forecast_data = mock_forecast(df, horizon)
            llm_explanation = (
                f"[MOCK] Based on recent trend analysis of {ticker}, "
                f"the model projects a {'upward' if forecast_data['forecast_values'][-1] > df['Close'].iloc[-1] else 'downward'} "
                f"movement over the next {horizon} days."
            ) if query else None

    # Step 3: Calculate metadata
    current_price = round(float(df['Close'].iloc[-1]), 2)
    forecast_price = round(forecast_data['forecast_values'][-1], 2)
    price_change_pct = round((forecast_price - current_price) / current_price * 100, 2)
    confidence = min(95, max(40, 75 + int(price_change_pct)))  # Simplified
    signal = calculate_signal(current_price, forecast_price, confidence)

    # Step 4: Prepare historical OHLCV (last 90 days for chart)
    recent_df = df.tail(90)
    ohlcv_list = [
        {
            "date": str(date.date()),
            "open": round(float(row['Open']), 2),
            "high": round(float(row['High']), 2),
            "low": round(float(row['Low']), 2),
            "close": round(float(row['Close']), 2),
            "volume": int(row['Volume'])
        }
        for date, row in recent_df.iterrows()
    ]

    return {
        "ticker": ticker,
        "current_price": current_price,
        "forecast_price": forecast_price,
        "price_change_pct": price_change_pct,
        "signal": signal,
        "confidence": confidence,
        "ohlcv": ohlcv_list,
        "forecast_dates": forecast_data["forecast_dates"],
        "forecast_values": forecast_data["forecast_values"],
        "forecast_lower": forecast_data.get("forecast_lower", []),
        "forecast_upper": forecast_data.get("forecast_upper", []),
        "best_model": forecast_data["best_model"],
        "llm_explanation": llm_explanation
    }


@app.post("/batch-forecast")
def batch_forecast(tickers: List[str], horizon: int = 30):
    """
    Forecast multiple stocks at once.
    Used by the '100 Companies' batch view.

    POST body: ["RELIANCE.NS", "TCS.NS", "AAPL", ...]
    """
    results = []
    errors = []

    for ticker in tickers[:20]:  # Limit to 20 at once to avoid timeouts
        try:
            result = get_forecast(ticker, horizon)
            results.append(result)
        except Exception as e:
            errors.append({"ticker": ticker, "error": str(e)})

    return {
        "success": len(results),
        "failed": len(errors),
        "results": results,
        "errors": errors
    }


# ================================================================
# MAIN: Run the server
# ================================================================
if __name__ == "__main__":
    import uvicorn
    print("Starting TimeCopilot Stock Forecaster API...")
    print("Open http://localhost:8000/docs for API explorer")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)