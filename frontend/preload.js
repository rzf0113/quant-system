const { contextBridge } = require('electron');

const API_BASE = 'http://127.0.0.1:8765/api';

async function api(path, options = {}) {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!res.ok) throw new Error(`API ${res.status}: ${res.statusText}`);
  return res.json();
}

contextBridge.exposeInMainWorld('quant', {
  // Health
  health: () => api('/health'),

  // Stocks
  getStocks: (keyword) => api(`/stocks?keyword=${encodeURIComponent(keyword || '')}`),
  fetchStocks: () => api('/stocks/fetch', { method: 'POST' }),

  // Price Data
  getBars: (code, start, end, adjust) =>
    api(`/bars/${code}?start=${start}&end=${end || ''}&adjust=${adjust || ''}`),
  fetchBars: (codes, startDate, endDate, adjust) =>
    api('/bars/fetch', {
      method: 'POST',
      body: JSON.stringify({ codes, start_date: startDate, end_date: endDate, adjust }),
    }),
  seedDemo: (num) => api(`/bars/seed?num_stocks=${num}`, { method: 'POST' }),

  // Sources
  getSources: () => api('/sources'),
  switchSource: (source, token) =>
    api('/sources/switch', {
      method: 'POST',
      body: JSON.stringify({ source, tushare_token: token || '' }),
    }),

  // Indicators
  getIndicators: () => api('/indicators'),
  calcIndicator: (name, code, params) =>
    api(`/indicators/calculate?name=${name}&code=${encodeURIComponent(code)}&params=${encodeURIComponent(JSON.stringify(params || {}))}`,
        { method: 'POST' }),

  // Strategies
  getStrategies: () => api('/strategies'),

  // Backtest
  runBacktest: (data) => api('/backtest/run', {
    method: 'POST',
    body: JSON.stringify(data),
  }),
  optimize: (data) => api('/backtest/optimize', {
    method: 'POST',
    body: JSON.stringify(data),
  }),
  getRuns: () => api('/backtest/runs'),
  getTrades: (runId) => api(`/backtest/runs/${runId}/trades`),
  deleteRun: (runId) => api(`/backtest/runs/${runId}`, { method: 'DELETE' }),
  batchDeleteRuns: (ids) => api('/backtest/runs/batch-delete', { method: 'POST', body: JSON.stringify({ ids }) }),

  // Generic API
  request: (path, options) => api(path, options),
});
