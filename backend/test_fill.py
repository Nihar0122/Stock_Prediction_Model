import sys
import pandas as pd
from forecast_engine import run_statistical_forecaster, prepare_timecopilot_df
import yfinance as yf

raw_df = yf.download("TCS.NS", start="2022-01-01", progress=False)
tc_df = prepare_timecopilot_df(raw_df, "TCS.NS")

# fill gaps to make it strictly calendar daily
tc_df.set_index('ds', inplace=True)
# grouped by unique_id
tc_df = tc_df.groupby('unique_id').resample('B').ffill().drop('unique_id', axis=1).reset_index()

res = run_statistical_forecaster(tc_df, 30)
print(res)
