
"""
forecast_engine.py — TimeCopilot Core Forecasting Engine
=========================================================
This file wraps TimeCopilot's models into easy-to-call functions.
Think of this as the "engine room" of the application.

KEY CONCEPTS:
- TimeCopilotForecaster: Direct model control (you choose which models)
- TimeCopilot Agent: LLM chooses models automatically
- MedianEnsemble: Combine multiple models for better accuracy
"""

import pandas as pd
import numpy as np
from typing import List, Optional, Dict


# ── REAL TIMECOPILOT ENGINE ──────────────────────────────────
def run_timecopilot_agent(
    df: pd.DataFrame,
    ticker: str,
    horizon: int = 30,
    query: Optional[str] = None,
    llm: str = "google:gemini-2.0-flash"
) -> Dict:
    """
    Full TimeCopilot AGENT pipeline.
    The LLM automatically:
    1. Analyzes time series features
    2. Selects the best model
    3. Cross-validates
    4. Generates forecast with NL explanation

    ARGS:
        df:      DataFrame with columns [ds, y, unique_id]
        ticker:  Stock ticker symbol
        horizon: Days to forecast
        query:   Natural language question about the future
        llm:     Which LLM to use as the orchestrator

    RETURNS: dict with forecast values, explanation, best_model
    """
    from timecopilot import TimeCopilot

    tc = TimeCopilot(llm=llm)
    result = tc.forecast(df=df, h=horizon, query=query)

    out = result.output
    return {
        "forecast_values": out.forecast_df['TimeGPT'].tolist(),
        "forecast_dates":  out.forecast_df['ds'].astype(str).tolist(),
        "forecast_lower":  out.forecast_df.get('TimeGPT-lo-90', pd.Series()).tolist(),
        "forecast_upper":  out.forecast_df.get('TimeGPT-hi-90', pd.Series()).tolist(),
        "best_model":      str(out.best_model),
        "cv_metrics":      str(getattr(out, 'cv_metrics', '')),
        "explanation":     getattr(out, 'user_query_response', None),
    }


def run_ensemble_forecaster(
    panel_df: pd.DataFrame,
    horizon: int = 30
) -> pd.DataFrame:
    """
    GIFT-Eval #1 Ranked Ensemble (Chronos-2 + TimesFM + TiRex).
    Best for batch-forecasting many stocks at once.

    This is the same ensemble that ranked #1 on the GIFT-Eval benchmark
    across 24 datasets, 144k+ time series, at only ~$24 cost.

    ARGS:
        panel_df: DataFrame with [unique_id, ds, y] for ALL stocks
                  (long format — all stocks stacked vertically)
        horizon:  Days to forecast

    RETURNS: DataFrame with forecast for every stock
    """
    from timecopilot import TimeCopilotForecaster
    from timecopilot.models.foundation.chronos import ChronosX
    from timecopilot.models.foundation.timesfm import TimesFM
    from timecopilot.models.foundation.tirex import TiRex
    from timecopilot.models.ensembles import MedianEnsemble

    tcf = TimeCopilotForecaster(
        models=[
            MedianEnsemble(models=[
                ChronosX(model_size="large"),   # Amazon Chronos-2
                TimesFM(),                        # Google TimesFM 2.5
                TiRex(),                          # NXAI TiRex
            ])
        ]
    )

    forecast_df = tcf.forecast(df=panel_df, h=horizon)
    cv_df = tcf.cross_validation(df=panel_df, h=horizon, n_windows=3)
    return forecast_df, cv_df


def run_statistical_forecaster(
    df: pd.DataFrame,
    horizon: int = 30
) -> Dict:
    """
    Lightweight statistical models — fast, no GPU needed.
    Good fallback when foundation models are too slow/expensive.

    Models used:
    - AutoARIMA: Auto-selects ARIMA parameters
    - AutoETS:   Exponential smoothing
    - SeasonalNaive: Seasonal baseline (always run this!)

    WHY START WITH THESE?
    TimeCopilot's design principle: start simple, escalate to complex.
    A well-tuned ARIMA often beats a heavy foundation model on stocks.
    """
    from timecopilot import TimeCopilotForecaster
    from timecopilot.models.stats import AutoARIMA, AutoETS, SeasonalNaive
    from timecopilot.models.ml import AutoLGBM

    tcf = TimeCopilotForecaster(
        models=[
            SeasonalNaive(season_length=5),  # Weekly seasonality (trading days)
            AutoARIMA(),
            AutoETS(),
            AutoLGBM(),
        ]
    )

    forecast_df = tcf.forecast(df=df, h=horizon)
    cv_df = tcf.cross_validation(df=df, h=horizon, n_windows=3)

    return {
        "forecast_df": forecast_df,
        "cv_df": cv_df,
    }


# ── DATA PREPARATION HELPERS ─────────────────────────────────

def prepare_timecopilot_df(ohlcv_df: pd.DataFrame, ticker: str, target: str = "Close") -> pd.DataFrame:
    """
    Convert yfinance OHLCV DataFrame into TimeCopilot format.

    TimeCopilot REQUIRES exactly 3 columns:
    - unique_id: identifier for the time series (ticker symbol)
    - ds:        date column (datetime)
    - y:         target value to forecast (Close price)

    WHY THIS FORMAT?
    TimeCopilot uses "panel data" format that supports multiple
    time series at once (all 100 stocks in one DataFrame).

    EXAMPLE INPUT (yfinance format):
        Date        Open    High    Low     Close   Volume
        2024-01-02  2800    2850    2780    2840    15M

    EXAMPLE OUTPUT (TimeCopilot format):
        unique_id   ds          y
        RELIANCE.NS 2024-01-02  2840
    """
    df = ohlcv_df[[target]].copy().reset_index()
    df.columns = ['ds', 'y']
    df['unique_id'] = ticker
    df['ds'] = pd.to_datetime(df['ds'])
    df = df[['unique_id', 'ds', 'y']]  # Required column order
    df = df.dropna()
    return df


def prepare_batch_df(stock_data_dict: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Combine multiple stocks into one panel DataFrame for batch forecasting.

    INPUT:  {ticker: ohlcv_df, ...}  — one df per stock
    OUTPUT: Single long-format DataFrame with all stocks stacked

    EXAMPLE:
        unique_id   ds          y
        RELIANCE.NS 2024-01-02  2840
        RELIANCE.NS 2024-01-03  2862
        ...
        TCS.NS      2024-01-02  3780
        TCS.NS      2024-01-03  3798
    """
    all_dfs = []
    for ticker, df in stock_data_dict.items():
        tc_df = prepare_timecopilot_df(df, ticker)
        all_dfs.append(tc_df)

    if not all_dfs:
        raise ValueError("No valid stock data provided")

    panel_df = pd.concat(all_dfs, ignore_index=True)
    panel_df = panel_df.sort_values(['unique_id', 'ds'])
    return panel_df


# ── QUICK TEST ───────────────────────────────────────────────
if __name__ == "__main__":
    import yfinance as yf

    print("Testing forecast engine with TCS.NS...")
    raw_df = yf.download("TCS.NS", start="2022-01-01", progress=False)
    tc_df = prepare_timecopilot_df(raw_df, "TCS.NS")

    print(f"Data shape: {tc_df.shape}")
    print(tc_df.tail())
    print("Data prepared successfully! Now run the full pipeline.")