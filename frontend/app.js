/**
 * TimeCopilot Stock Forecaster — Frontend Application
 * ====================================================
 * This file is the BRAIN of the frontend.
 *
 * HOW FRONTEND TALKS TO BACKEND:
 * - We use the Fetch API to make HTTP requests to FastAPI (port 8000)
 * - Backend returns JSON → we parse it and update the HTML table
 * - This is called a "REST API" architecture
 *
 * FLOW:
 *   User opens page
 *     → JS calls GET /stocks     (get list of 100 companies)
 *     → JS renders table with mock data
 *     → User clicks "Forecast"
 *     → JS calls GET /forecast/TICKER (get real forecast)
 *     → JS updates the row with forecast data
 */

// ── CONFIG ──────────────────────────────────────────────────
const API_BASE = "http://localhost:8000";  // ← Change this if your backend runs elsewhere

// ── 100 COMPANIES MASTER DATA ───────────────────────────────
// Format: [ticker, company, sector, exchange, mockClose, mockChg]
const STOCKS = [
  // ─── INDIA NSE (60 stocks) ──────────────────────────────
  ["RELIANCE.NS", "Reliance Industries", "Energy", "NSE", 2867, +0.47],
  ["TCS.NS", "Tata Consultancy Services", "IT", "NSE", 3798, +0.45],
  ["HDFCBANK.NS", "HDFC Bank", "Banking", "NSE", 1549, -0.12],
  ["INFY.NS", "Infosys", "IT", "NSE", 1485, +0.62],
  ["ICICIBANK.NS", "ICICI Bank", "Banking", "NSE", 1098, +0.18],
  ["HINDUNILVR.NS", "Hindustan Unilever", "FMCG", "NSE", 2204, -0.28],
  ["ITC.NS", "ITC Limited", "FMCG", "NSE", 464, +0.34],
  ["SBIN.NS", "State Bank of India", "Banking", "NSE", 752, +0.58],
  ["BHARTIARTL.NS", "Bharti Airtel", "Telecom", "NSE", 1401, +0.71],
  ["KOTAKBANK.NS", "Kotak Mahindra Bank", "Banking", "NSE", 1763, -0.19],
  ["LT.NS", "Larsen & Toubro", "Infra", "NSE", 3445, +0.82],
  ["WIPRO.NS", "Wipro", "IT", "NSE", 481, +0.50],
]
// ── STATE ────────────────────────────────────────────────────
let tableData = [];       // Holds all row data (with forecasts when loaded)
let sortCol = 'rank';
let sortAsc = true;
let activeCharts = {};    // Track Chart.js instances
let currentTicker = null; // Currently viewed ticker in modal
let horizon = 30;

// ── UTILITY FUNCTIONS ────────────────────────────────────────

/**
 * Show a toast notification at bottom-right
 * @param {string} msg
 * @param {'success'|'error'|''} type
 */
function showToast(msg, type = '') {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.className = `toast ${type} show`;
  setTimeout(() => t.className = 'toast', 3000);
}

/** Format numbers with commas: 12345.67 → "12,345.67" */
function fmt(n, decimals = 2) {
  if (n == null || isNaN(n)) return '—';
  return Number(n).toLocaleString('en-IN', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

/** Format volume: 18200000 → "18.2M" */
function fmtVol(n) {
  if (n >= 1e9) return (n / 1e9).toFixed(1) + 'B';
  if (n >= 1e6) return (n / 1e6).toFixed(1) + 'M';
  if (n >= 1e3) return (n / 1e3).toFixed(1) + 'K';
  return n.toString();
}

/** Check if backend API is running */
async function checkBackend() {
  try {
    const r = await fetch(`${API_BASE}/`, { signal: AbortSignal.timeout(2000) });
    if (r.ok) {
      document.getElementById('stat-backend').textContent = '✓ LIVE';
      document.getElementById('stat-backend').style.color = 'var(--green)';
      showToast('Backend API connected!', 'success');
    }
  } catch {
    document.getElementById('stat-backend').textContent = '✗ MOCK';
    document.getElementById('stat-backend').style.color = 'var(--gold)';
    showToast('Backend not running — using mock data. Start: uvicorn main:app', '');
  }
}

// ── GENERATE MOCK FORECAST ───────────────────────────────────
/**
 * Generate a simple mock forecast when backend is not available.
 * Uses linear trend + noise — same algorithm as backend mock.
 */
function generateMockForecast(close, chgPct) {
  const trend = close * (chgPct / 100) * 0.5;
  const fcastPrice = close + trend * horizon + (Math.random() - 0.4) * close * 0.02;
  const fcastChg = ((fcastPrice - close) / close * 100).toFixed(2);
  const conf = Math.min(92, Math.max(45, 72 + Math.abs(parseFloat(fcastChg)) * 2));
  const signal = parseFloat(fcastChg) > 3 && conf > 70 ? 'BUY'
    : parseFloat(fcastChg) < -3 && conf > 65 ? 'SELL'
      : 'HOLD';

  // Generate sparkline data (last 20 days)
  const spark = [close];
  for (let i = 1; i < 20; i++) {
    const prev = spark[spark.length - 1];
    spark.push(prev * (1 + (Math.random() - 0.45) * 0.015));
  }

  return { fcastPrice: +fcastPrice.toFixed(2), fcastChg: +fcastChg, conf, signal, spark };
}

// ── DRAW SPARKLINE ───────────────────────────────────────────
function drawSparkline(canvasId, data, isUp) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const w = canvas.width, h = canvas.height;
  const min = Math.min(...data), max = Math.max(...data);
  const range = max - min || 1;

  ctx.clearRect(0, 0, w, h);
  ctx.beginPath();
  ctx.strokeStyle = isUp ? '#00ff6a' : '#ff3b3b';
  ctx.lineWidth = 1.5;
  ctx.lineJoin = 'round';

  data.forEach((val, i) => {
    const x = (i / (data.length - 1)) * w;
    const y = h - ((val - min) / range) * (h - 4) - 2;
    i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
  });
  ctx.stroke();

  // Fill under the line
  ctx.lineTo(w, h); ctx.lineTo(0, h); ctx.closePath();
  ctx.fillStyle = isUp ? 'rgba(0,255,106,0.08)' : 'rgba(255,59,59,0.08)';
  ctx.fill();
}

// ── BUILD TABLE ──────────────────────────────────────────────
/**
 * This is the MAIN render function.
 * It generates all 100 rows from STOCKS array.
 */
function buildTable() {
  const tbody = document.getElementById('stock-tbody');
  tableData = [];

  STOCKS.forEach((s, i) => {
    const [ticker, company, sector, exch, close, chgPct] = s;

    // Generate mock OHLCV from close price
    const open = +(close * (1 + (Math.random() - 0.5) * 0.008)).toFixed(2);
    const high = +(Math.max(open, close) * (1 + Math.random() * 0.012)).toFixed(2);
    const low = +(Math.min(open, close) * (1 - Math.random() * 0.010)).toFixed(2);
    const vol = Math.floor(Math.random() * 50000000 + 1000000);

    // Generate forecast
    const { fcastPrice, fcastChg, conf, signal, spark } = generateMockForecast(close, chgPct);

    const row = { ticker, company, sector, exch, open, high, low, close, chgPct, vol, fcastPrice, fcastChg, conf, signal, spark, rank: i + 1 };
    tableData.push(row);
  });

  renderRows(tableData);
  updateStats();
}

/** Render rows into the table */
function renderRows(rows) {
  const tbody = document.getElementById('stock-tbody');
  tbody.innerHTML = '';

  rows.forEach((r, idx) => {
    const isUp = r.chgPct >= 0;
    const isFUp = r.fcastChg >= 0;
    const confClass = r.conf >= 75 ? 'high' : r.conf >= 60 ? 'med' : 'low';
    const pillClass = r.signal === 'BUY' ? 'pill-buy' : r.signal === 'SELL' ? 'pill-sell' : 'pill-hold';
    const cid = `spark-${idx}`;

    const market = (r.exch === 'NSE' || r.exch === 'BSE') ? 'india' : 'us';

    const row = document.createElement('tr');
    row.dataset.market = market;
    row.dataset.sector = r.sector;
    row.dataset.signal = r.signal;
    row.dataset.ticker = r.ticker.toLowerCase();
    row.dataset.company = r.company.toLowerCase();
    row.onclick = () => openModal(r.ticker);

    row.innerHTML = `
      <td class="td-rank">${r.rank}</td>
      <td class="td-ticker">${r.ticker}</td>
      <td class="td-company">${r.company}</td>
      <td><span class="td-sector">${r.sector}</span></td>
      <td class="td-exch">${r.exch}</td>
      <td class="td-num">${fmt(r.open)}</td>
      <td class="td-num up-cell">${fmt(r.high)}</td>
      <td class="td-num dn-cell">${fmt(r.low)}</td>
      <td class="td-num"><strong>${fmt(r.close)}</strong></td>
      <td class="${isUp ? 'up-cell' : 'dn-cell'}">${isUp ? '+' : ''}${r.chgPct.toFixed(2)}%</td>
      <td class="td-num" style="color:var(--muted)">${fmtVol(r.vol)}</td>
      <td class="td-num"><strong>${fmt(r.fcastPrice)}</strong></td>
      <td class="${isFUp ? 'up-cell' : 'dn-cell'}">${isFUp ? '+' : ''}${r.fcastChg}%</td>
      <td>
        <div class="conf-wrap">
          <div class="conf-bar"><div class="conf-fill ${confClass}" style="width:${r.conf}%"></div></div>
          <span class="conf-pct">${r.conf}%</span>
        </div>
      </td>
      <td><span class="signal-pill ${pillClass}">${r.signal}</span></td>
      <td><canvas id="${cid}" class="spark" width="80" height="28"></canvas></td>
      <td>
        <button class="btn-detail" onclick="openModal('${r.ticker}')">Detail →</button>
      </td>
    `;

    tbody.appendChild(row);

    // Draw sparkline after DOM insertion
    requestAnimationFrame(() => drawSparkline(cid, r.spark, isFUp));
  });
}

/** Update the stats bar numbers */
function updateStats() {
  const buys = tableData.filter(r => r.signal === 'BUY').length;
  const sells = tableData.filter(r => r.signal === 'SELL').length;
  const holds = tableData.filter(r => r.signal === 'HOLD').length;
  const avgConf = Math.round(tableData.reduce((s, r) => s + r.conf, 0) / tableData.length);

  document.getElementById('stat-total').textContent = tableData.length;
  document.getElementById('stat-buy').textContent = buys;
  document.getElementById('stat-sell').textContent = sells;
  document.getElementById('stat-hold').textContent = holds;
  document.getElementById('stat-avg-conf').textContent = avgConf + '%';
}

// ── FILTER + SEARCH ──────────────────────────────────────────
function filterTable() {
  const search = document.getElementById('search-input').value.toLowerCase();
  const market = document.getElementById('filter-market').value;
  const sector = document.getElementById('filter-sector').value;
  const signal = document.getElementById('filter-signal').value;

  document.querySelectorAll('#stock-tbody tr').forEach(row => {
    const mkt = row.dataset.market;
    const sec = row.dataset.sector;
    const sig = row.dataset.signal;
    const tkr = row.dataset.ticker;
    const cmp = row.dataset.company;

    const matchSearch = !search || tkr.includes(search) || cmp.includes(search) || sec.toLowerCase().includes(search);
    const matchMarket = market === 'all' || mkt === market;
    const matchSector = sector === 'all' || sec === sector;
    const matchSignal = signal === 'all' || sig === signal;

    row.classList.toggle('hidden', !(matchSearch && matchMarket && matchSector && matchSignal));
  });
}

// ── SORT ─────────────────────────────────────────────────────
function sortTable(col) {
  if (sortCol === col) sortAsc = !sortAsc;
  else { sortCol = col; sortAsc = true; }

  const colMap = { rank: 'rank', ticker: 'ticker', company: 'company', open: 'open', high: 'high', low: 'low', close: 'close', change: 'chgPct', forecast: 'fcastPrice', fchg: 'fcastChg', signal: 'signal' };
  const key = colMap[col] || col;

  tableData.sort((a, b) => {
    let av = a[key], bv = b[key];
    if (typeof av === 'string') return sortAsc ? av.localeCompare(bv) : bv.localeCompare(av);
    return sortAsc ? av - bv : bv - av;
  });

  renderRows(tableData);
}

// ── UPDATE HORIZON ───────────────────────────────────────────
function updateHorizon() {
  horizon = parseInt(document.getElementById('filter-horizon').value);
  buildTable(); // Rebuild with new horizon
}

// ── REFRESH ALL ──────────────────────────────────────────────
async function refreshAll() {
  showToast('Refreshing data...', '');
  buildTable();
  showToast('Data refreshed!', 'success');
}

// ── BATCH FORECAST (calls backend) ──────────────────────────
/**
 * This demonstrates how the frontend calls the backend.
 * It sends POST request with list of tickers,
 * backend runs TimeCopilot, returns forecasts as JSON.
 */
async function batchForecast() {
  const tickers = tableData.slice(0, 10).map(r => r.ticker);
  showToast('⚡ Sending to TimeCopilot agent...', '');

  try {
    const response = await fetch(`${API_BASE}/batch-forecast?horizon=${horizon}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(tickers)
    });

    if (!response.ok) throw new Error(`HTTP ${response.status}`);

    const data = await response.json();
    showToast(`✓ Got ${data.success} real forecasts from TimeCopilot!`, 'success');

    // Update table rows with real data
    data.results.forEach(result => {
      const row = tableData.find(r => r.ticker === result.ticker);
      if (row) {
        row.fcastPrice = result.forecast_price;
        row.fcastChg = result.price_change_pct;
        row.conf = result.confidence;
        row.signal = result.signal;
      }
    });

    renderRows(tableData);
    updateStats();

  } catch (err) {
    showToast('Backend not running — start with: uvicorn main:app', 'error');
    console.error('Batch forecast error:', err);
  }
}

// ── MODAL ────────────────────────────────────────────────────
/**
 * Opens the detail modal for a specific ticker.
 * If backend is running, fetches real OHLCV + forecast.
 * Otherwise shows mock data.
 */
async function openModal(ticker) {
  currentTicker = ticker;
  const row = tableData.find(r => r.ticker === ticker);
  if (!row) return;

  // Populate modal header
  document.getElementById('m-ticker').textContent = ticker;
  document.getElementById('m-company').textContent = row.company;
  document.getElementById('m-meta').textContent = `${row.sector} · ${row.exch} · Horizon: ${horizon} days`;
  document.getElementById('m-price').textContent = fmt(row.close);
  document.getElementById('m-signal-pill').textContent = row.signal;
  document.getElementById('m-signal-pill').className = `signal-pill ${row.signal === 'BUY' ? 'pill-buy' : row.signal === 'SELL' ? 'pill-sell' : 'pill-hold'}`;

  // OHLCV tab
  document.getElementById('m-open').textContent = fmt(row.open);
  document.getElementById('m-high').textContent = fmt(row.high);
  document.getElementById('m-low').textContent = fmt(row.low);
  document.getElementById('m-close').textContent = fmt(row.close);
  document.getElementById('m-vol').textContent = fmtVol(row.vol);

  // Forecast tab
  document.getElementById('m-fcast-price').textContent = fmt(row.fcastPrice);
  document.getElementById('m-fcast-chg').textContent = (row.fcastChg >= 0 ? '+' : '') + row.fcastChg + '%';
  document.getElementById('m-conf').textContent = row.conf + '%';
  document.getElementById('m-model').textContent = 'Mock (TimeCopilot not connected)';

  // Show modal
  document.getElementById('modal-overlay').classList.add('open');
  switchMTab('chart');

  // Try to fetch real data from backend
  try {
    const resp = await fetch(`${API_BASE}/forecast/${encodeURIComponent(ticker)}?horizon=${horizon}`,
      { signal: AbortSignal.timeout(8000) });

    if (resp.ok) {
      const data = await resp.json();
      // Update with real data
      document.getElementById('m-open').textContent = fmt(data.ohlcv?.slice(-1)[0]?.open);
      document.getElementById('m-high').textContent = fmt(data.ohlcv?.slice(-1)[0]?.high);
      document.getElementById('m-low').textContent = fmt(data.ohlcv?.slice(-1)[0]?.low);
      document.getElementById('m-close').textContent = fmt(data.current_price);
      document.getElementById('m-52h').textContent = fmt(Math.max(...(data.ohlcv?.map(d => d.high) || [])));
      document.getElementById('m-52l').textContent = fmt(Math.min(...(data.ohlcv?.map(d => d.low) || [])));
      document.getElementById('m-pts').textContent = data.ohlcv?.length || '—';
      document.getElementById('m-fcast-price').textContent = fmt(data.forecast_price);
      document.getElementById('m-fcast-chg').textContent = (data.price_change_pct >= 0 ? '+' : '') + data.price_change_pct + '%';
      document.getElementById('m-conf').textContent = data.confidence + '%';
      document.getElementById('m-model').textContent = data.best_model;

      drawModalChart(data.ohlcv, data.forecast_dates, data.forecast_values, data.forecast_lower, data.forecast_upper);
      showToast('Real data loaded from backend!', 'success');
    }
  } catch {
    // Draw chart with mock sparkline data
    drawMockModalChart(row.spark, row.close, row.fcastPrice);
  }
}

/** Draw the main price + forecast chart in modal */
function drawModalChart(ohlcv, fcastDates, fcastVals, lower, upper) {
  if (activeCharts['price-chart']) activeCharts['price-chart'].destroy();

  const ctx = document.getElementById('price-chart').getContext('2d');
  const histLabels = ohlcv.slice(-60).map(d => d.date);
  const histVals = ohlcv.slice(-60).map(d => d.close);

  activeCharts['price-chart'] = new Chart(ctx, {
    type: 'line',
    data: {
      labels: [...histLabels, ...fcastDates.slice(0, 30)],
      datasets: [
        {
          label: 'Historical Close',
          data: [...histVals, ...Array(fcastDates.length).fill(null)],
          borderColor: '#00ff6a', borderWidth: 1.5,
          pointRadius: 0, tension: 0.3
        },
        {
          label: 'Forecast',
          data: [...Array(histLabels.length - 1).fill(null), histVals[histVals.length - 1], ...fcastVals.slice(0, 30)],
          borderColor: '#00e5ff', borderWidth: 1.5, borderDash: [4, 4],
          pointRadius: 0, tension: 0.3
        }
      ]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { labels: { color: '#c8e8cd', font: { family: 'IBM Plex Mono', size: 10 } } } },
      scales: {
        x: { ticks: { color: '#3d6645', maxTicksLimit: 8, font: { size: 9 } }, grid: { color: '#1a3a20' } },
        y: { ticks: { color: '#3d6645', font: { size: 9 } }, grid: { color: '#1a3a20' } }
      }
    }
  });
}

/** Mock chart when backend not running */
function drawMockModalChart(sparkData, close, fcastPrice) {
  if (activeCharts['price-chart']) activeCharts['price-chart'].destroy();
  const ctx = document.getElementById('price-chart').getContext('2d');
  const labels = sparkData.map((_, i) => `Day ${i + 1}`);

  activeCharts['price-chart'] = new Chart(ctx, {
    type: 'line',
    data: {
      labels: [...labels, 'Forecast'],
      datasets: [
        { label: 'Close (mock)', data: [...sparkData, null], borderColor: '#00ff6a', borderWidth: 1.5, pointRadius: 0, tension: 0.3 },
        { label: 'Forecast', data: [...Array(sparkData.length).fill(null), fcastPrice], borderColor: '#00e5ff', pointRadius: 5, pointBackgroundColor: '#00e5ff' }
      ]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { labels: { color: '#c8e8cd', font: { family: 'IBM Plex Mono', size: 10 } } } },
      scales: {
        x: { ticks: { color: '#3d6645', font: { size: 9 } }, grid: { color: '#1a3a20' } },
        y: { ticks: { color: '#3d6645', font: { size: 9 } }, grid: { color: '#1a3a20' } }
      }
    }
  });
}

// ── MODAL TABS ───────────────────────────────────────────────
function switchMTab(name) {
  document.querySelectorAll('.m-tab').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.m-tab-content').forEach(c => c.classList.remove('active'));

  const tabMap = { chart: 'mtab-chart', ohlcv: 'mtab-ohlcv', forecast: 'mtab-forecast', query: 'mtab-query' };
  document.getElementById(tabMap[name]).classList.add('active');
  document.querySelectorAll('.m-tab')[['chart', 'ohlcv', 'forecast', 'query'].indexOf(name)].classList.add('active');

  if (name === 'chart') {
    const row = tableData.find(r => r.ticker === currentTicker);
    if (row) drawMockModalChart(row.spark, row.close, row.fcastPrice);
  }
}

/** Close the modal */
function closeModal() {
  document.getElementById('modal-overlay').classList.remove('open');
  Object.values(activeCharts).forEach(c => c.destroy());
  activeCharts = {};
  currentTicker = null;
}

// ── AI QUERY ─────────────────────────────────────────────────
/**
 * Sends a natural language question to the backend,
 * which forwards it to the TimeCopilot LLM agent.
 *
 * Example question: "Will TCS.NS beat its 52-week high in 30 days?"
 */
async function runQuery() {
  const query = document.getElementById('query-input').value.trim();
  if (!query) return;

  const resp = document.getElementById('query-response');
  resp.textContent = '⟳ Asking TimeCopilot agent...';

  try {
    const r = await fetch(
      `${API_BASE}/forecast/${encodeURIComponent(currentTicker)}?horizon=${horizon}&query=${encodeURIComponent(query)}`,
      { signal: AbortSignal.timeout(30000) }
    );
    const data = await r.json();
    resp.textContent = data.llm_explanation || 'No explanation returned. Is your OPENAI_API_KEY set?';
  } catch {
    resp.textContent = `[MOCK] Backend not connected. If running, this would send your question: "${query}" to the TimeCopilot agent, which uses GPT-4o or Claude to analyze ${currentTicker}'s time series and answer in natural language.`;
  }
}

// ── KEYBOARD SHORTCUTS ────────────────────────────────────────
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') closeModal();
  if (e.key === '/' && !document.querySelector('.modal-overlay.open')) {
    e.preventDefault();
    document.getElementById('search-input').focus();
  }
});

// ── INIT ─────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  buildTable();
  checkBackend();
  console.log('%cTimeCopilot Stock Forecaster loaded!', 'color:#00ff6a;font-weight:bold;font-size:14px');
  console.log('100 companies. Press "/" to search, click any row to open detail.');
});