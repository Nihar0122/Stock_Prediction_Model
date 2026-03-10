import sys
import traceback
from dotenv import load_dotenv

load_dotenv()

try:
    from timecopilot import TimeCopilot
    import os
    print("TimeCopilot imported successfully")
    tc_llm = os.getenv("TIMECOPILOT_LLM", "google:gemini-2.0-flash")
    tc = TimeCopilot(llm=tc_llm)
    print("TimeCopilot initialized")
except Exception as e:
    print("Error:", e)
    traceback.print_exc()
