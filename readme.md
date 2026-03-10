# TimeCopilot Stock Forecaster — Complete Beginner's Guide
## From Zero to Running in 30 Minutes

---

## TABLE OF CONTENTS
1. What is This Project?
2. How the Architecture Works (Frontend ↔ Backend)
3. Folder Structure Explained
4. Step 1 — Install Everything (from scratch)
5. Step 2 — Clone from GitHub
6. Step 3 — Set Up the Backend
7. Step 4 — Set Up the Frontend
8. Step 5 — Run Everything
9. How Each File Works
10. How Frontend Talks to Backend (the magic)
11. How TimeCopilot Works Internally
12. 100 Companies List
13. Troubleshooting
14. Next Steps

---

## 1. WHAT IS THIS PROJECT?

This is a STOCK MARKET FORECASTING DASHBOARD built on top of the
TimeCopilot open-source framework (from the research paper arXiv:2509.00616).

What it does:
- Shows OHLCV data (Open, High, Low, Close, Volume) for 100 companies
- Covers 60 Indian stocks (NSE/BSE) + 40 US stocks (NYSE/NASDAQ)
- Runs AI forecasting models to predict future prices
- Uses TimeCopilot: an LLM (GPT-4o or Claude) as a "brain" that
  automatically selects the best forecasting model for each stock
- Allows natural language queries: "Will Reliance rise above ₹3000?"

---

## 2. HOW THE ARCHITECTURE WORKS

```
USER (Browser)
     ↓  opens
FRONTEND (HTML + CSS + JavaScript)
  - index.html  → the webpage structure (what you see)
  - style.css   → how it looks (colors, fonts, layout)
  - app.js      → makes it interactive, talks to backend

     ↓  HTTP requests (fetch API)
     ↑  JSON responses

BACKEND (Python FastAPI server)
  - main.py           → defines all API endpoints (/forecast, /ohlcv, etc.)
  - forecast_engine.py → runs TimeCopilot models

     ↓  downloads data
     ↑  OHLCV DataFrame

YAHOO FINANCE (free data source)
  - yfinance library fetches stock data
  - No API key needed!

     ↓  model selection + forecasting

TIMECOPILOT FRAMEWORK
  - LLM (GPT-4o) acts as the "agent brain"
  - Selects from 10+ forecasting models
  - Returns point forecast + probability intervals
```

SIMPLE ANALOGY:
- Frontend = the restaurant menu (what users see and interact with)
- Backend = the kitchen (where the actual work happens)
- API = the waiter (carries requests from menu to kitchen, brings food back)
- TimeCopilot = the chef (uses multiple tools to cook the best forecast)

---

## 3. FOLDER STRUCTURE EXPLAINED

```
timecopilot_project/
│
├── backend/                    ← Python server (the "kitchen")
│   ├── main.py                 ← FastAPI app, all API routes defined here
│   ├── forecast_engine.py      ← TimeCopilot integration functions
│   ├── requirements.txt        ← All Python packages to install
│   ├── .env.example            ← Template for API keys (copy to .env)
│   └── .env                    ← YOUR actual API keys (NEVER commit this!)
│
├── frontend/                   ← Browser files (the "menu")
│   ├── index.html              ← Page structure and layout
│   ├── style.css               ← All visual styling
│   └── app.js                  ← All JavaScript logic and API calls
│
└── README.md                   ← This guide!
```

WHY TWO SEPARATE FOLDERS?
- Backend and frontend are completely separate programs
- They communicate only via HTTP (the internet protocol)
- This means you can host them on different servers
- You can also replace the frontend with a mobile app or anything else

---

## 4. STEP 1 — INSTALL EVERYTHING

### A. Install Python (if not already installed)

Windows:
  1. Go to python.org/downloads
  2. Download Python 3.11 or newer
  3. CHECK "Add Python to PATH" during installation
  4. Verify: open Command Prompt, type: python --version

Mac:
  brew install python@3.11
  OR download from python.org

Ubuntu/Linux:
  sudo apt update
  sudo apt install python3 python3-pip python3-venv

### B. Install uv (fast Python package manager — recommended by TimeCopilot)

Windows (PowerShell):
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

Mac/Linux:
  curl -LsSf https://astral.sh/uv/install.sh | sh

Verify:
  uv --version

### C. Install Git

Windows: Download from git-scm.com
Mac:     brew install git  OR  xcode-select --install
Linux:   sudo apt install git

Verify:
  git --version

### D. Install a Code Editor

Download VS Code from code.visualstudio.com (free, recommended)

---

## 5. STEP 2 — CLONE FROM GITHUB

### Clone the TimeCopilot repository:

```bash
# Open terminal/command prompt
# Navigate to where you want the project
cd Desktop  # or wherever you want it

# Clone the repo
git clone https://github.com/TimeCopilot/timecopilot.git

# This creates a folder called "timecopilot"
cd timecopilot

# See what's inside
ls  # Mac/Linux
dir # Windows
```

WHAT "GIT CLONE" DOES:
- Downloads the entire project from GitHub to your computer
- Creates a hidden .git folder that tracks all changes
- You now have a local copy of the code

### Create YOUR project folder alongside it:

```bash
# Go back up one level
cd ..

# Create our stock forecaster project
mkdir timecopilot_stock_project
cd timecopilot_stock_project
mkdir backend frontend
```

---

## 6. STEP 3 — SET UP THE BACKEND

### A. Navigate to backend folder

```bash
cd backend
```

### B. Create a virtual environment

A virtual environment keeps project packages separate from your system Python.
Think of it as a "sandbox" for this project.

```bash
# Create virtual environment named "venv"
python -m venv venv

# ACTIVATE IT:
# Windows (Command Prompt):
venv\Scripts\activate.bat

# Windows (PowerShell):
venv\Scripts\Activate.ps1

# Mac/Linux:
source venv/bin/activate

# You should see (venv) at the start of your terminal prompt
# This means the virtual environment is active!
```

### C. Install required packages

```bash
# Install TimeCopilot (this is the main framework)
uv add timecopilot

# Install the web framework (FastAPI + Uvicorn)
pip install fastapi uvicorn python-dotenv

# Install data fetching (Yahoo Finance)
pip install yfinance pandas numpy

# Install from our requirements file:
pip install -r requirements.txt
```

WHY SO MANY PACKAGES?
- fastapi: Creates the web API server
- uvicorn: Runs the FastAPI server
- yfinance: Downloads stock data from Yahoo Finance (free!)
- pandas: Handles tabular data (DataFrames)
- numpy: Math operations
- python-dotenv: Loads API keys from .env file
- timecopilot: The AI forecasting framework

### D. Set up your API key

```bash
# Copy the example file
cp .env.example .env  # Mac/Linux
copy .env.example .env  # Windows

# Open .env in VS Code
code .env

# Add your OpenAI API key:
OPENAI_API_KEY=sk-YOUR-ACTUAL-KEY-HERE
```

HOW TO GET AN OPENAI API KEY:
1. Go to platform.openai.com
2. Sign up / Log in
3. Click API → API Keys → Create new secret key
4. Copy the key (starts with sk-)
5. Paste it in your .env file

NOTE: You can also use Claude (Anthropic) as the LLM:
  ANTHROPIC_API_KEY=sk-ant-YOUR-KEY

### E. Copy our backend files

Copy main.py, forecast_engine.py, requirements.txt, .env.example
into your backend/ folder (or the ones already created for you)

---

## 7. STEP 4 — SET UP THE FRONTEND

No installation needed for the frontend! It's just HTML, CSS, and JavaScript.
Modern browsers understand these natively.

### A. Copy frontend files

Copy index.html, style.css, app.js into your frontend/ folder.

### B. Check the API_BASE setting

Open frontend/app.js and find this line near the top:

```javascript
const API_BASE = "http://localhost:8000";
```

This is the address of your backend server.
- localhost = your own computer
- 8000 = the port number (like a "door" number)
- Keep this as-is for local development

---

## 8. STEP 5 — RUN EVERYTHING

### A. Start the backend server

```bash
# Make sure you're in the backend/ folder
cd backend

# Make sure virtual environment is active (you see "(venv)" in prompt)
source venv/bin/activate  # Mac/Linux
venv\Scripts\activate.bat  # Windows

# Start the server
uvicorn main:app --reload --port 8000

# You should see:
# INFO:     Started server process [12345]
# INFO:     Uvicorn running on http://0.0.0.0:8000
# INFO:     Application startup complete.
```

WHAT IS UVICORN?
- Uvicorn is the "waiter" that runs your FastAPI app
- It listens on port 8000 for requests from the frontend
- --reload means it restarts automatically when you change code

### B. Test the backend

Open your browser and go to:
  http://localhost:8000           ← should show {"status": "running"}
  http://localhost:8000/docs      ← interactive API explorer (VERY USEFUL!)
  http://localhost:8000/stocks    ← returns list of 100 stocks as JSON
  http://localhost:8000/forecast/RELIANCE.NS ← forecast for Reliance

### C. Open the frontend

OPTION 1 (simplest — just double-click):
- Find frontend/index.html
- Double-click it → opens in browser
- The dashboard loads with mock data
- When you click "Forecast", it tries to connect to backend on port 8000

OPTION 2 (recommended — use VS Code Live Server):
1. Open VS Code
2. Install "Live Server" extension
3. Right-click index.html → "Open with Live Server"
4. Opens at http://localhost:5500

OPTION 3 (Python simple server):
```bash
cd frontend
python -m http.server 5500
# Open http://localhost:5500
```

### D. See it working!

1. Backend running on port 8000 ✓
2. Frontend open in browser ✓
3. The dashboard should show "✓ LIVE" in top-right (green)
4. Click any company row → opens detail modal
5. Click "Forecast All" → sends real request to TimeCopilot
6. Ask a question in the "Ask AI" tab of any stock

---

## 9. HOW EACH FILE WORKS

### backend/main.py — The API Server

This file defines "routes" — URLs that the frontend can call.

```python
@app.get("/forecast/{ticker}")  # ← This is a ROUTE
def get_forecast(ticker: str):  # ← This FUNCTION runs when route is called
    # 1. Fetch data from Yahoo Finance
    # 2. Run TimeCopilot
    # 3. Return JSON
    return { "forecast_price": 3000, "signal": "BUY" }
```

EVERY ROUTE IS:
- A URL pattern (e.g., /forecast/RELIANCE.NS)
- A Python function that handles that URL
- Returns JSON data

### frontend/app.js — The JavaScript Brain

The key function is how frontend calls backend:

```javascript
// This is HOW frontend talks to backend (Fetch API)
async function getForeCast(ticker) {
    // 1. Make HTTP GET request to backend
    const response = await fetch(`http://localhost:8000/forecast/${ticker}`);

    // 2. Convert response to JSON object
    const data = await response.json();

    // 3. Use the data to update the HTML page
    document.getElementById('price').textContent = data.forecast_price;
}
```

The FETCH API is built into every browser. No installation needed!

### frontend/index.html — The Structure

HTML defines what's ON the page:
- <header> = top navigation bar
- <table> = the stock data grid
- <div id="modal"> = the popup detail view
- <canvas> = where charts are drawn

### frontend/style.css — The Appearance

CSS controls how things LOOK:
- Colors, fonts, sizes
- Layout (flexbox, grid)
- Animations (the blinking dot, hover effects)

---

## 10. HOW FRONTEND TALKS TO BACKEND (THE MAGIC)

This is the most important concept to understand.

### The Request-Response Cycle:

```
Step 1: User clicks "Get Forecast" button in browser

Step 2: JavaScript runs this code:
    const response = await fetch("http://localhost:8000/forecast/RELIANCE.NS")

Step 3: This HTTP GET request travels to the backend server

Step 4: Python (FastAPI) receives the request, runs this function:
    @app.get("/forecast/{ticker}")
    def get_forecast(ticker):
        df = yf.download(ticker)     ← gets data from Yahoo Finance
        result = tc.forecast(df)     ← runs TimeCopilot models
        return {"forecast_price": result.price, "signal": "BUY"}

Step 5: FastAPI converts the Python dict to JSON and sends it back

Step 6: JavaScript receives the JSON:
    data = { "forecast_price": 3041, "signal": "BUY", "confidence": 88 }

Step 7: JavaScript updates the HTML:
    document.getElementById('forecast-cell').textContent = "₹3,041"
    document.getElementById('signal-pill').textContent = "BUY"
```

### Why does CORS exist?

By default, browsers BLOCK JavaScript from calling a different server.
(Security feature called "Same-Origin Policy")

Our frontend is on port 5500, backend is on port 8000 — different "origins"!

We fix this by telling the backend to allow the frontend:
```python
app.add_middleware(CORSMiddleware, allow_origins=["*"])
```
This is already done in main.py.

---

## 11. HOW TIMECOPILOT WORKS INTERNALLY

When you call tc.forecast(), here's what happens:

```
Step 1: Feature Analysis
    - Detects trend (is price going up or down over time?)
    - Detects seasonality (weekly patterns? monthly?)
    - Tests stationarity (does the mean change over time?)
    - Passes findings to LLM

Step 2: LLM Model Selection (the "Agent" part)
    - GPT-4o reads the feature analysis
    - Decides: "This stock has strong weekly seasonality,
      use AutoARIMA first, then try Chronos-2"
    - Like a smart human forecaster making decisions

Step 3: Cross-Validation
    - Tests each model on historical data
    - Simulates making forecasts in the past, checks accuracy
    - Scores each model with MASE (point accuracy) and CRPS (probabilistic)

Step 4: Ensemble
    - Combines top models using MedianEnsemble
    - Applies isotonic regression to make confidence intervals realistic
    - Returns: point forecast + lower bound + upper bound

Step 5: LLM Explanation
    - GPT-4o reads the forecast results
    - Generates a natural language explanation
    - If you asked a question: answers it
```

### THE BEST ENSEMBLE (GIFT-Eval #1):
```python
MedianEnsemble(models=[
    ChronosX(model_size="large"),  # Amazon — trained on 100M+ time series
    TimesFM(),                      # Google — decoder-only transformer
    TiRex(),                        # NXAI — strong on short series
])
```

This exact ensemble ranked #1 on the GIFT-Eval benchmark (24 datasets,
144k+ time series), at a cost of only ~$24 for the full benchmark run.

---

## 12. 100 COMPANIES LIST

INDIA (60 companies):
NSE Blue-chips: RELIANCE, TCS, HDFCBANK, INFY, ICICIBANK, HINDUNILVR,
ITC, SBIN, BHARTIARTL, KOTAKBANK, LT, WIPRO, HCLTECH, ASIANPAINT,
MARUTI, BAJFINANCE, TITAN, SUNPHARMA, ULTRACEMCO, ONGC, NTPC,
POWERGRID, NESTLEIND, TATAMOTORS, ADANIPORTS, DRREDDY, CIPLA,
EICHERMOT, HINDALCO, COALINDIA, APOLLOHOSP, JSWSTEEL, TATASTEEL,
TECHM, BPCL, GRASIM, DIVISLAB, HEROMOTOCO, BAJAJFINSV, HDFCLIFE,
SBILIFE, INDUSINDBK, BRITANNIA, TATACONSUM, VEDL, LTIM, SIEMENS,
ABB, HAVELLS, PIDILITIND (50 Nifty-50 blue chips)

Mid-cap India: ZOMATO, IRCTC, DMART, BAJAJ-AUTO, TATAPOWER,
PNB, BANDHANBNK, MOTHERSON, NYKAA, PAYTM (10 growth stocks)

US (40 companies):
Mega-cap: AAPL, MSFT, NVDA, GOOGL, AMZN, META, TSLA, JPM, V, JNJ
Large-cap: WMT, BAC, MA, NFLX, AMD, DIS, PYPL, CRM, INTC, ORCL
Tech/SaaS: ADBE, QCOM, GS, MS, COST, PFE, KO, PEP, NVO, ASML
Global ADRs: TSM, BABA, INFY, WIT, SAP, UNH, LLY, ABBV, TMO, BRK.B

YAHOO FINANCE TICKER FORMATS:
- NSE India:  RELIANCE.NS  (append .NS)
- BSE India:  RELIANCE.BO  (append .BO)
- US Stocks:  AAPL         (no suffix)
- Indices:    ^NSEI (Nifty 50), ^BSESN (Sensex), ^GSPC (S&P 500)

---

## 13. TROUBLESHOOTING

PROBLEM: "ModuleNotFoundError: No module named 'timecopilot'"
SOLUTION: Activate virtual environment first
  source venv/bin/activate  (Mac/Linux)
  venv\Scripts\activate.bat (Windows)
  Then: uv add timecopilot

PROBLEM: "No data found for ticker"
SOLUTION: Check ticker format
  NSE: RELIANCE.NS  NOT  RELIANCE  NOT  NSE:RELIANCE
  US:  AAPL         NOT  NASDAQ:AAPL

PROBLEM: "Connection refused" (frontend can't reach backend)
SOLUTION: Make sure backend is running
  cd backend
  uvicorn main:app --reload --port 8000
  Check http://localhost:8000 in browser

PROBLEM: "CORS error" in browser console
SOLUTION: Already handled in main.py with CORSMiddleware
  If still happening, check API_BASE in app.js matches your server address

PROBLEM: TimeCopilot agent not working (no LLM explanation)
SOLUTION: Check API key in .env file
  OPENAI_API_KEY=sk-your-actual-key
  Restart the server after changing .env

PROBLEM: Foundation models (Chronos, TimesFM) very slow
SOLUTION: These are large models, they need GPU for fast inference
  For CPU-only, use statistical models only:
  from timecopilot.models.stats import AutoARIMA, SeasonalNaive

PROBLEM: Backend starts but crashes when forecasting
SOLUTION: Check logs in terminal. Common causes:
  - API key invalid or expired
  - Ticker not found on Yahoo Finance
  - Not enough historical data (need 252+ trading days)

---

## 14. NEXT STEPS

1. ADD REAL-TIME DATA:
   - Use WebSockets for live price updates (every 5 seconds)
   - yfinance has a real-time mode for some tickers

2. ADD AUTHENTICATION:
   - Add login/signup to protect your forecasts
   - Use FastAPI's OAuth2 or simple JWT tokens

3. DEPLOY TO CLOUD:
   Backend: Railway.app, Render.com, or AWS EC2 (free tiers available)
   Frontend: Vercel, Netlify, or GitHub Pages (completely free)

4. ADD MORE MODELS:
   - Connect to TimeGPT API (Nixtla) for fast cloud inference
   - Add LSTM or Transformer models for deep learning

5. ADD FUNDAMENTAL DATA:
   - TimeCopilot forecasts price patterns, not fundamentals
   - Use yfinance .info to get P/E ratio, earnings, etc.
   - Combine with price forecasts for stronger signals

6. ADD ALERTS:
   - Email/SMS when a stock hits a forecast target
   - Use SendGrid (email) or Twilio (SMS) APIs

---

## QUICK REFERENCE — KEY COMMANDS

```bash
# Clone TimeCopilot
git clone https://github.com/TimeCopilot/timecopilot.git

# Install TimeCopilot
uv add timecopilot

# Install backend deps
pip install -r requirements.txt

# Start backend
uvicorn main:app --reload --port 8000

# Test backend
curl http://localhost:8000/stocks
curl http://localhost:8000/forecast/TCS.NS

# Simple Python forecast test
python -c "
import yfinance as yf
df = yf.download('TCS.NS', period='2y', progress=False)
print(df.tail())
print('Data OK! Shape:', df.shape)
"
```

---

⚠️  DISCLAIMER: This project is for educational and research purposes only.
TimeCopilot forecasts statistical patterns in price data. This is NOT
financial advice. Stock markets are non-stationary and unpredictable.
Always consult a SEBI-registered financial advisor before investing.

Built from: arXiv:2509.00616v3 (TimeCopilot, NeurIPS 2025)
GitHub: https://github.com/TimeCopilot/timecopilot
Docs:   https://timecopilot.dev
