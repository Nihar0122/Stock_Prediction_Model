import sys
import os
sys.path.append(os.getcwd())
from main import get_forecast

print("Testing get_forecast...")
res = get_forecast("TCS.NS", 10)
print(res)
