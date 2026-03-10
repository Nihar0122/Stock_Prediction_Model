import sys
from forecast_engine import run_statistical_forecaster, prepare_timecopilot_df
import yfinance as yf

raw_df = yf.download("TCS.NS", start="2022-01-01", progress=False)
tc_df = prepare_timecopilot_df(raw_df, "TCS.NS")
res = run_statistical_forecaster(tc_df, 30)
print(res)
