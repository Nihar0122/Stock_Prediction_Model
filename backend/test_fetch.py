import traceback
from dotenv import load_dotenv
load_dotenv()

from main import get_forecast

print("Testing get_forecast...")
try:
    res = get_forecast("TCS.NS", 2)
    print("Success: best_model is", res.get("best_model"))
except Exception as e:
    traceback.print_exc()
