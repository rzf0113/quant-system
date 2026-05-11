/* ════════════════════════════════════════════════════════════════
   量化投资系统 - Frontend Application
   ════════════════════════════════════════════════════════════════ */

const $ = (s) => document.querySelector(s);
const $$ = (s) => document.querySelectorAll(s);

let api = window.quant;
let currentChart = null;
let selectedStock = null;
let allStrategies = [];

// ── Navigation ─────────────────────────────────────────────────
function navigate(page) {
  $$('.page').forEach(p => p.classList.remove('active'));
  $$('.nav-item').forEach(n => n.classList.remove('active'));
  $(`#page-${page}`).classList.add('active');
  $(`.nav-item[data-page="${page}"]`).classList.add('active');

  if (page === 'results') { _selectedRuns.clear(); loadRuns(); }
  if (page === 'dashboard') loadDashboard();
  if (page === 'data' && selectedStock) showChart(selectedStock);
}
document.querySelectorAll('.nav-item[data-page]').forEach(el => {
  el.addEventListener('click', () => navigate(el.dataset.page));
});

// ── API Status ─────────────────────────────────────────────────
async function checkStatus() {
  try {
    await api.health();
    $('#apiStatus').className = 'status-dot online';
    $('#statusText').textContent = '已连接';
  } catch {
    $('#apiStatus').className = 'status-dot offline';
    $('#statusText').textContent = '未连接';
  }
}
setInterval(checkStatus, 5000);
checkStatus();

// ── Source Switching ───────────────────────────────────────────
function switchSource() {
  const sel = $('#sourceSelect');
  $('#tokenRow').style.display = sel.value === 'tushare' ? 'flex' : 'none';
}

// ── Dashboard ──────────────────────────────────────────────────
async function loadDashboard() {
  try {
    const strategies = await api.getStrategies();
    const runs = await api.getRuns();
    const stocks = await api.getStocks('');
    $('#statStrategies').textContent = strategies.strategies.length;
    $('#statRuns').textContent = runs.runs.length;
    $('#statStocks').textContent = stocks.length;

    // Recent runs
    const container = $('#recentRuns');
    if (runs.runs.length === 0) {
      container.innerHTML = '<div class="empty">暂无回测记录</div>';
    } else {
      container.innerHTML = runs.runs.slice(0, 5).map(r => {
        const m = r.metrics || {};
        return `<div class="run-row" onclick="showResult(${r.id})">
          <div class="info">
            <div class="name">${r.strategy_name}</div>
            <div class="meta">${r.codes} · ${r.start_date} ~ ${r.end_date}</div>
          </div>
          <div class="stat">
            <div class="val ${(m.total_return_pct||0) >= 0 ? 'good' : 'bad'}">${(m.total_return_pct||0).toFixed(2)}%</div>
            <div class="lbl">夏普 ${(m.sharpe_ratio||0).toFixed(2)}</div>
          </div>
        </div>`;
      }).join('');
    }
  } catch {}
}

async function seedDemo() {
  try {
    const res = await api.seedDemo(5);
    addNotif(`已生成 ${res.generated} 条样例数据`, 'success');
    loadDashboard();
    showStockTip('样例数据已生成，在输入框中搜索股票');
  } catch (e) { showToast('✗ 生成失败: ' + e.message, 'error'); }
}

// ── Notification System ─────────────────────────────────────
const _notifs = [];
const MAX_NOTIFS = 50;

function addNotif(msg, type = 'info') {
  const n = { msg, type, time: new Date().toLocaleTimeString('zh-CN', {hour:'2-digit',minute:'2-digit',second:'2-digit'}), id: Date.now() };
  _notifs.unshift(n);
  if (_notifs.length > MAX_NOTIFS) _notifs.pop();
  renderNotifBadge();
  renderNotifList();

  // Toast popup
  const existing = document.querySelector('.toast');
  if (existing) existing.remove();
  const t = document.createElement('div');
  t.className = `toast toast-${type}`;
  t.textContent = msg;
  document.body.appendChild(t);
  requestAnimationFrame(() => t.classList.add('show'));
  setTimeout(() => { t.classList.remove('show'); setTimeout(() => t.remove(), 300); }, 3000);
}

const showToast = addNotif;

function renderNotifBadge() {
  const badge = $('#notifBadge');
  const unread = _notifs.length;
  if (unread > 0) { badge.textContent = unread > 99 ? '99+' : unread; badge.style.display = 'inline'; }
  else { badge.style.display = 'none'; }
}

function renderNotifList() {
  const list = $('#notifList');
  if (!_notifs.length) { list.innerHTML = '<div class="empty" style="padding:16px">暂无通知</div>'; return; }
  list.innerHTML = _notifs.map(n =>
    `<div class="notif-item n-${n.type}">
      <div class="n-time">${n.time}</div>
      <div class="n-msg">${n.msg}</div>
    </div>`
  ).join('');
}

function toggleNotifPanel() {
  $('#notifPanel').classList.toggle('open');
}

function clearNotifs() {
  _notifs.length = 0;
  renderNotifBadge();
  renderNotifList();
}

// Close notification panel on outside click
document.addEventListener('click', (e) => {
  if (!e.target.closest('#notifBell') && !e.target.closest('#notifPanel')) {
    $('#notifPanel').classList.remove('open');
  }
});

// ── Data Center ────────────────────────────────────────────────
async function fetchStocks() {
  try {
    addNotif('正在拉取股票列表(20-30秒)...', 'info');
    const res = await api.fetchStocks();
    addNotif(`成功拉取 ${res.fetched} 只股票`, 'success');
    showStockTip(`已拉取 ${res.fetched} 只股票，在上方输入搜索`);
  } catch (e) { addNotif('拉取失败: ' + e.message, 'error'); }
}

// ── Autocomplete ────────────────────────────────────────────
let searchTimer = null;
let _allStocksLoaded = false;

function showStockTip(msg) {
  const info = $('#selectedStockInfo');
  info.textContent = msg;
  info.style.display = 'block';
}

function setupAutocomplete() {
  const input = $('#stockSearch');
  const dropdown = $('#stockDropdown');

  input.addEventListener('input', () => {
    clearTimeout(searchTimer);
    const kw = input.value.trim();
    if (!kw) { dropdown.classList.remove('open'); return; }
    searchTimer = setTimeout(async () => {
      try {
        const stocks = await api.getStocks(kw);
        if (stocks.length === 0) {
          dropdown.innerHTML = '<div class="auto-empty">未找到匹配的股票</div>';
          dropdown.classList.add('open');
          return;
        }
        const display = stocks.slice(0, 80);
        dropdown.innerHTML = display.map(s =>
          `<div class="auto-item" data-code="${s.code}">
            <span class="acode">${s.code}</span>
            <span class="aname">${s.name}</span>
            <span class="amarket">${s.market}</span>
          </div>`
        ).join('');
        dropdown.classList.add('open');

        // Click handler
        dropdown.querySelectorAll('.auto-item').forEach(el => {
          el.addEventListener('click', () => {
            const code = el.dataset.code;
            const name = el.querySelector('.aname').textContent;
            input.value = `${code}  ${name}`;
            dropdown.classList.remove('open');
            selectedStock = code;
            showChart(code);
            showStockTip(`已选择: ${code} ${name}`);
          });
        });
      } catch { dropdown.classList.remove('open'); }
    }, 200);
  });

  // Close on outside click
  document.addEventListener('click', (e) => {
    if (!e.target.closest('#stockSearch') && !e.target.closest('#stockDropdown')) {
      dropdown.classList.remove('open');
    }
  });

  // Keyboard navigation
  input.addEventListener('keydown', (e) => {
    const items = dropdown.querySelectorAll('.auto-item');
    if (!items.length) return;
    const active = dropdown.querySelector('.auto-item.active');
    let idx = -1;
    if (active) { idx = Array.from(items).indexOf(active); }

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      const next = Math.min(idx + 1, items.length - 1);
      items.forEach(el => el.classList.remove('active'));
      items[next].classList.add('active');
      items[next].scrollIntoView({ block: 'nearest' });
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      const prev = Math.max(idx - 1, 0);
      items.forEach(el => el.classList.remove('active'));
      items[prev].classList.add('active');
      items[prev].scrollIntoView({ block: 'nearest' });
    } else if (e.key === 'Enter' && active) {
      e.preventDefault();
      active.click();
    }
  });
}

// ── Reusable Stock Tag Input (for Strategy & Optimize) ──────
function createStockTagInput(containerId, listId, inputId, dropdownId, maxStocks = 5) {
  const container = document.getElementById(containerId);
  const list = document.getElementById(listId);
  const input = document.getElementById(inputId);
  const dropdown = document.getElementById(dropdownId);
  const stocks = [];

  function renderTags() {
    list.innerHTML = stocks.map((s, i) =>
      `<span class="tag-item" data-idx="${i}">${s.code} ${s.name} <span class="tag-del">×</span></span>`
    ).join('');
    list.querySelectorAll('.tag-item').forEach(el => {
      el.addEventListener('click', () => {
        const idx = parseInt(el.dataset.idx);
        stocks.splice(idx, 1);
        renderTags();
        input.placeholder = stocks.length >= maxStocks ? '已达上限' : '输入搜索添加...';
      });
    });
    input.placeholder = stocks.length >= maxStocks ? '已达上限' : '输入搜索添加...';
  }

  function getCodes() { return stocks.map(s => s.code); }

  let timer = null;
  input.addEventListener('input', () => {
    clearTimeout(timer);
    const kw = input.value.trim();
    if (!kw || stocks.length >= maxStocks) { dropdown.classList.remove('open'); return; }
    timer = setTimeout(async () => {
      try {
        const data = await api.getStocks(kw);
        const items = (data || []).slice(0, 50);
        if (!items.length) { dropdown.innerHTML = '<div class="auto-empty">无匹配</div>'; dropdown.classList.add('open'); return; }
        dropdown.innerHTML = items.map(s =>
          `<div class="auto-item" data-code="${s.code}" data-name="${s.name}">
            <span class="acode">${s.code}</span><span class="aname">${s.name}</span><span class="amarket">${s.market}</span>
          </div>`
        ).join('');
        dropdown.classList.add('open');
        dropdown.querySelectorAll('.auto-item').forEach(el => {
          el.addEventListener('click', () => {
            const code = el.dataset.code;
            const name = el.dataset.name;
            if (!stocks.find(s => s.code === code)) {
              stocks.push({ code, name });
              renderTags();
            }
            input.value = '';
            dropdown.classList.remove('open');
            input.focus();
          });
        });
      } catch { dropdown.classList.remove('open'); }
    }, 200);
  });

  // Outside click close
  document.addEventListener('click', (e) => {
    if (!e.target.closest(`#${containerId}`)) dropdown.classList.remove('open');
  });

  // Keyboard
  input.addEventListener('keydown', (e) => {
    const items = dropdown.querySelectorAll('.auto-item');
    if (!items.length) return;
    const active = dropdown.querySelector('.auto-item.active');
    let idx = active ? Array.from(items).indexOf(active) : -1;
    if (e.key === 'ArrowDown') { e.preventDefault(); const n = Math.min(idx + 1, items.length - 1); items.forEach(el => el.classList.remove('active')); items[n].classList.add('active'); items[n].scrollIntoView({ block: 'nearest' }); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); const p = Math.max(idx - 1, 0); items.forEach(el => el.classList.remove('active')); items[p].classList.add('active'); items[p].scrollIntoView({ block: 'nearest' }); }
    else if (e.key === 'Enter' && active) { e.preventDefault(); active.click(); }
  });

  return { getCodes, stocks };
}

let chartInstance = null;
let _activeIndicators = []; // [{name, label, params, data}]
let _currentBars = [];

const INDICATOR_COLORS = ['#f44336','#2196f3','#4caf50','#ff9800','#9c27b0','#00bcd4','#ff5722','#607d8b'];
const INDICATOR_PARAMS = {
  SMA: [{k:'period',def:20,min:2,max:200}],
  EMA: [{k:'period',def:20,min:2,max:200}],
  MACD: [{k:'fast',def:12,min:2,max:60},{k:'slow',def:26,min:5,max:120},{k:'signal',def:9,min:2,max:60}],
  RSI: [{k:'period',def:14,min:2,max:100}],
  BOLL: [{k:'period',def:20,min:2,max:200},{k:'std_dev',def:2,min:0.5,max:5}],
  KDJ: [{k:'period',def:9,min:2,max:60},{k:'k_smooth',def:3,min:1,max:10},{k:'d_smooth',def:3,min:1,max:10}],
};

function setupIndicatorUI() {
  const sel = $('#indicatorSelect');
  sel.addEventListener('change', () => {
    const name = sel.value;
    const container = $('#indicatorParams');
    if (!name || !INDICATOR_PARAMS[name]) { container.innerHTML = ''; $('#btnApplyIndicator').style.display = 'none'; return; }
    container.innerHTML = INDICATOR_PARAMS[name].map(p =>
      `<span style="font-size:11px;color:var(--text2)">${p.k}</span>
       <input type="number" class="indicator-param-input" id="ip_${p.k}" value="${p.def}" min="${p.min}" max="${p.max}" step="${p.k==='std_dev'?'0.1':'1'}" />`
    ).join('');
    $('#btnApplyIndicator').style.display = 'inline-block';
  });
}

function getIndicatorParams() {
  const name = $('#indicatorSelect').value;
  if (!name || !INDICATOR_PARAMS[name]) return null;
  const params = {};
  INDICATOR_PARAMS[name].forEach(p => {
    const el = document.getElementById(`ip_${p.k}`);
    params[p.k] = p.k === 'std_dev' ? parseFloat(el.value) : parseInt(el.value);
  });
  return params;
}

async function applyIndicator() {
  const name = $('#indicatorSelect').value;
  if (!name || !selectedStock) return;
  const params = getIndicatorParams();
  if (!params) return;

  try {
    const result = await window.quant.request(`/indicators/calculate?name=${name}&code=${encodeURIComponent(selectedStock)}&params=${encodeURIComponent(JSON.stringify(params))}`);
    const bars = result.bars || [];
    if (!bars.length) return;

    const label = `${name}(${Object.values(params).join(',')})`;
    _activeIndicators.push({ name, label, params, data: bars });
    renderActiveIndicators();
    renderChart();
  } catch (e) { showToast('指标计算失败: ' + e.message, 'error'); }
}

function removeIndicator(idx) {
  _activeIndicators.splice(idx, 1);
  renderActiveIndicators();
  renderChart();
}

function renderActiveIndicators() {
  const container = $('#activeIndicators');
  container.innerHTML = _activeIndicators.map((ind, i) =>
    `<span class="indicator-tag" onclick="removeIndicator(${i})">${ind.label} <span class="tag-del">×</span></span>`
  ).join('');
}

function getIndicatorSeries(bars, dates) {
  const series = [];
  _activeIndicators.forEach((ind, idx) => {
    const color = INDICATOR_COLORS[idx % INDICATOR_COLORS.length];
    if (ind.name === 'SMA' || ind.name === 'EMA') {
      const key = `${ind.name.toLowerCase()}_${ind.params.period}`;
      const data = bars.map(b => b[key]);
      series.push({ name: ind.label, type: 'line', data, smooth: true, symbol: 'none', lineStyle: { color, width: 1.5 }, xAxisIndex: 0, yAxisIndex: 0 });
    } else if (ind.name === 'MACD') {
      const diff = bars.map(b => b['macd_diff']);
      const dea = bars.map(b => b['macd_dea']);
      const hist = bars.map(b => b['macd_hist']);
      series.push({ name: ind.label+'_DIF', type: 'line', data: diff, smooth: true, symbol: 'none', lineStyle: { color, width: 1 }, xAxisIndex: 0, yAxisIndex: 0 });
      series.push({ name: ind.label+'_DEA', type: 'line', data: dea, smooth: true, symbol: 'none', lineStyle: { color: '#ff9800', width: 1 }, xAxisIndex: 0, yAxisIndex: 0 });
      series.push({ name: ind.label+'_BAR', type: 'bar', data: hist.map(v => [v, v >= 0 ? '#ef5350' : '#4caf50']), xAxisIndex: 0, yAxisIndex: 0, itemStyle: { color: (p) => p.data[1] } });
    } else if (ind.name === 'RSI') {
      const key = `rsi_${ind.params.period}`;
      const data = bars.map(b => b[key]);
      series.push({ name: ind.label, type: 'line', data, smooth: true, symbol: 'none', lineStyle: { color, width: 1.5 }, xAxisIndex: 0, yAxisIndex: 0 });
      series.push({ name: 'RSI_70', type: 'line', data: dates.map(() => 70), symbol: 'none', lineStyle: { color: 'rgba(255,255,255,0.1)', width: 1, type: 'dashed' }, xAxisIndex: 0, yAxisIndex: 0 });
      series.push({ name: 'RSI_30', type: 'line', data: dates.map(() => 30), symbol: 'none', lineStyle: { color: 'rgba(255,255,255,0.1)', width: 1, type: 'dashed' }, xAxisIndex: 0, yAxisIndex: 0 });
    } else if (ind.name === 'BOLL') {
      const mid = bars.map(b => b['boll_mid']);
      const up = bars.map(b => b['boll_up']);
      const low = bars.map(b => b['boll_low']);
      series.push({ name: ind.label+'_MID', type: 'line', data: mid, smooth: true, symbol: 'none', lineStyle: { color, width: 1.5 }, xAxisIndex: 0, yAxisIndex: 0 });
      series.push({ name: ind.label+'_UP', type: 'line', data: up, smooth: true, symbol: 'none', lineStyle: { color: 'rgba(255,255,255,0.3)', width: 1, type: 'dashed' }, xAxisIndex: 0, yAxisIndex: 0 });
      series.push({ name: ind.label+'_LOW', type: 'line', data: low, smooth: true, symbol: 'none', lineStyle: { color: 'rgba(255,255,255,0.3)', width: 1, type: 'dashed' }, xAxisIndex: 0, yAxisIndex: 0 });
    } else if (ind.name === 'KDJ') {
      const k = bars.map(b => b['kdj_k']);
      const d = bars.map(b => b['kdj_d']);
      const j = bars.map(b => b['kdj_j']);
      series.push({ name: ind.label+'_K', type: 'line', data: k, smooth: true, symbol: 'none', lineStyle: { color, width: 1 }, xAxisIndex: 0, yAxisIndex: 0 });
      series.push({ name: ind.label+'_D', type: 'line', data: d, smooth: true, symbol: 'none', lineStyle: { color: '#ff9800', width: 1 }, xAxisIndex: 0, yAxisIndex: 0 });
      series.push({ name: ind.label+'_J', type: 'line', data: j, smooth: true, symbol: 'none', lineStyle: { color: '#4caf50', width: 1 }, xAxisIndex: 0, yAxisIndex: 0 });
    }
  });
  return series;
}

async function showChart(code) {
  $('#chartCard').style.display = 'block';
  $('#chartTitle').textContent = `${code} K线图`;
  _activeIndicators = [];
  renderActiveIndicators();

  try {
    const data = await api.getBars(code, '2023-01-01', '', '');
    _currentBars = data.bars || [];
    if (!_currentBars.length) return;
    renderChart();
  } catch {}
}

function renderChart() {
  const bars = _currentBars;
  if (!bars.length) return;
  if (chartInstance) chartInstance.dispose();
  chartInstance = echarts.init(document.getElementById('chart'));

  const dates = bars.map(b => b.date);
  const baseSeries = [{
    type: 'candlestick', xAxisIndex: 0, yAxisIndex: 0,
    data: bars.map(b => [b.open, b.close, b.low, b.high]),
    itemStyle: { color: '#ef5350', color0: '#4caf50', borderColor: '#ef5350', borderColor0: '#4caf50' },
  }, {
    type: 'bar', xAxisIndex: 1, yAxisIndex: 1,
    data: bars.map(b => b.volume || 0),
    itemStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1, [{offset:0,color:'#4fc3f7'},{offset:1,color:'#1a1a3e'}]) },
  }];

  chartInstance.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    grid: [{ left: '8%', right: '5%', top: '5%', height: '55%' }, { left: '8%', right: '5%', top: '65%', height: '18%' }],
    xAxis: [{
      type: 'category', data: dates, axisLine: { lineStyle: { color: '#444' } },
      axisLabel: { color: '#888', fontSize: 10 }, gridIndex: 0,
    }, {
      type: 'category', data: dates, axisLine: { lineStyle: { color: '#444' } },
      axisLabel: { show: false }, gridIndex: 1,
    }],
    yAxis: [{
      type: 'value', scale: true, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } },
      axisLabel: { color: '#888' }, gridIndex: 0,
    }, {
      type: 'value', scale: true, splitLine: { show: false }, gridIndex: 1,
      axisLabel: { color: '#888' },
    }],
    dataZoom: [
      { type: 'inside', xAxisIndex: [0, 1], start: 0, end: 100 },
      { type: 'slider', xAxisIndex: [0, 1], start: 0, end: 100,
        bottom: 0, height: 22, borderColor: '#333',
        backgroundColor: 'rgba(255,255,255,0.03)',
        fillerColor: 'rgba(79,195,247,0.15)',
        textStyle: { color: '#888', fontSize: 10 },
        labelFormatter: (v) => dates[Math.round(v)]?.slice(5) || '' },
    ],
    series: [...baseSeries, ...getIndicatorSeries(bars, dates)],
  });
}

async function loadMoreData() {
  if (!selectedStock) return;
  try {
    const today = new Date().toISOString().slice(0, 10);
    const res = await api.fetchBars([selectedStock], '2023-01-01', today, '');
    showChart(selectedStock);
  } catch (e) { addNotif('获取数据失败: ' + e.message, 'error'); }
}

// ── Strategy Lab ───────────────────────────────────────────────
async function loadStrategies() {
  try {
    const res = await api.getStrategies();
    allStrategies = res.strategies || [];
    const sel = $('#strategySelect');
    const optSel = $('#optStrategySelect');
    sel.innerHTML = allStrategies.map(s => `<option value="${s.name}">${s.name} - ${s.description}</option>`).join('');
    optSel.innerHTML = sel.innerHTML;
    onStrategyChange();
  } catch {}
}

function onStrategyChange() {
  const name = $('#strategySelect').value;
  const s = allStrategies.find(x => x.name === name);
  const fields = $('#paramFields');
  if (!s || !s.params_spec) { fields.innerHTML = ''; return; }
  fields.innerHTML = s.params_spec.map(p => {
    const val = p.default !== undefined ? p.default : '';
    return `<div class="form-row"><label>${p.name}</label>
      <input type="${p.type === 'float' ? 'number' : 'number'}" class="input" id="param_${p.name}"
        value="${val}" step="${p.type === 'float' ? '0.1' : '1'}"
        min="${p.min ?? ''}" max="${p.max ?? ''}" style="width:80px" />
      <span style="font-size:11px;color:var(--text2)">${p.min ?? ''} ~ ${p.max ?? ''}</span>
    </div>`;
  }).join('');
  loadStrategySource(name);
}

let _codeVisible = false;
function toggleCode() {
  _codeVisible = !_codeVisible;
  $('#codePanel').style.display = _codeVisible ? 'block' : 'none';
  $('#btnToggleCode').textContent = _codeVisible ? '收起' : '展开';
  if (_codeVisible) loadStrategySource($('#strategySelect').value);
}

async function loadStrategySource(name) {
  if (!_codeVisible) return;
  try {
    const result = await window.quant.request(`/strategies/${name}/source`);
    $('#strategyCode').value = result.source || '';
    $('#btnSaveNewStrategy').style.display = 'inline-block';
  } catch (e) {
    $('#strategyCode').value = '// 无法加载源码: ' + e.message;
    $('#btnSaveNewStrategy').style.display = 'none';
  }
}

async function saveNewStrategy() {
  const name = $('#newStrategyName').value.trim();
  const desc = $('#newStrategyDesc').value.trim();
  const source = $('#strategyCode').value.trim();
  const origName = $('#strategySelect').value;

  if (!name) { addNotif('请输入新策略名称', 'info'); return; }
  if (!source) { addNotif('源码为空', 'info'); return; }

  // Get params_spec from original strategy
  const orig = allStrategies.find(s => s.name === origName);
  const params_spec = orig?.params_spec || [];
  try {
    const result = await window.quant.request('/strategies/save', {
      method: 'POST',
      body: JSON.stringify({ name, description: desc || `${name} (forked from ${origName})`, source, params_spec }),
    });
    addNotif(`新策略 "${result.name}" 已保存`, 'success');
    // Reload strategies list
    const res = await window.quant.request('/strategies');
    allStrategies = res.strategies || [];
    const sel = $('#strategySelect');
    sel.innerHTML = allStrategies.map(s => `<option value="${s.name}">${s.name} - ${s.description}</option>`).join('');
    sel.value = result.name;
    onStrategyChange();
  } catch (e) { addNotif('保存失败: ' + e.message, 'error'); }
}

async function runBacktest() {
  const name = $('#strategySelect').value;
  const codes = window._btTagInput ? window._btTagInput.getCodes() : [];
  if (!codes.length) { addNotif('请先添加股票代码', 'info'); return; }

  const params = {};
  const s = allStrategies.find(x => x.name === name);
  if (s && s.params_spec) {
    s.params_spec.forEach(p => {
      const el = $(`#param_${p.name}`);
      if (el) params[p.name] = p.type === 'float' ? parseFloat(el.value) : parseInt(el.value);
    });
  }

  const data = {
    strategy_name: name,
    params,
    codes,
    start_date: $('#btStart').value,
    end_date: $('#btEnd').value || new Date().toISOString().slice(0,10),
    initial_capital: parseFloat($('#btCapital').value) || 1000000,
  };

  const progress = $('#btProgress');
  const fill = $('#btProgressFill');
  progress.style.display = 'block';
  fill.style.width = '10%';

  try {
    const result = await api.runBacktest(data);
    fill.style.width = '100%';
    setTimeout(() => { progress.style.display = 'none'; fill.style.width = '0%'; }, 1000);
    if (result.error) { addNotif('回测错误: ' + result.error, 'error'); return; }
    addNotif(`回测完成! ${result.metrics?.total_return_pct || 0}%`, 'success');
    navigate('results');
    loadRuns();
    setTimeout(() => showResult(result.run_id), 300);
  } catch (e) {
    progress.style.display = 'none';
    addNotif('回测失败: ' + e.message, 'error');
  }
}

// ── Debug Run ───────────────────────────────────────────────
async function runDebug() {
  const name = $('#strategySelect').value;
  const codes = window._btTagInput ? window._btTagInput.getCodes() : [];
  if (!codes.length) { addNotif('请先添加股票代码', 'info'); return; }

  const params = {};
  const s = allStrategies.find(x => x.name === name);
  if (s && s.params_spec) {
    s.params_spec.forEach(p => {
      const el = $(`#param_${p.name}`);
      if (el) params[p.name] = p.type === 'float' ? parseFloat(el.value) : parseInt(el.value);
    });
  }

  const panel = $('#debugPanel');
  const log = $('#debugLog');
  panel.style.display = 'block';
  log.innerHTML = '<div style="color:var(--text-muted)">正在运行调试...</div>';

  try {
    const result = await window.quant.request('/backtest/debug', {
      method: 'POST',
      body: JSON.stringify({
        strategy_name: name, params, codes,
        start_date: $('#btStart').value,
        end_date: $('#btEnd').value || new Date().toISOString().slice(0,10),
        initial_capital: parseFloat($('#btCapital').value) || 1000000,
      }),
    });

    if (result.error) { log.innerHTML = `<div style="color:var(--red)">错误: ${result.error}</div>`; return; }

    $('#debugSummary').textContent = `共 ${result.total_bars} 个交易日 · ${result.trades_count} 笔交易 · 收益率 ${result.total_return_pct}%`;

    // Render logs
    const logs = result.logs || [];
    log.innerHTML = logs.map((entry, i) => {
      const parts = [`<span style="color:var(--text-muted)">#${i}</span>`];
      parts.push(`<span style="color:var(--accent)">${entry.date}</span>`);
      parts.push(`<span style="color:var(--text2)">${entry.code}</span>`);
      parts.push(`收盘:<span style="color:#fff">${entry.close}</span>`);
      parts.push(`持仓:<span style="color:${entry.position > 0 ? 'var(--green)' : 'var(--text-muted)'}">${entry.position}</span>`);

      // Show indicator values
      ['sma_5','sma_20','ema_20','rsi_14','boll_mid','macd_diff','kdj_k'].forEach(k => {
        if (entry[k] !== undefined && entry[k] !== null) {
          parts.push(`${k}:<span style="color:#ff9800">${typeof entry[k] === 'number' ? entry[k].toFixed(2) : entry[k]}</span>`);
        }
      });

      if (entry.signal) {
        parts.push(`▶ <span style="color:${entry.action === 'buy' ? 'var(--green)' : 'var(--red)'};font-weight:700">${entry.signal}</span>`);
      }

      return '<div style="border-bottom:1px solid rgba(255,255,255,0.03);padding:2px 0">' + parts.join(' ') + '</div>';
    }).join('');

    if (logs.length === 0) {
      log.innerHTML += '<div style="color:var(--text-muted);padding:4px">(无详细日志 - 可能策略未产生任何信号)</div>';
    } else if (logs.length >= 500) {
      log.innerHTML += '<div style="color:var(--text-muted);padding:4px">... 日志已截断 (最多500条) ...</div>';
    }
  } catch (e) {
    log.innerHTML = `<div style="color:var(--red)">调试失败: ${e.message}</div>`;
  }
}

// ── Results ────────────────────────────────────────────────────
let allRuns = [];
let _selectedRuns = new Set();

async function loadRuns() {
  try {
    const res = await api.getRuns();
    allRuns = res.runs || [];
    const container = $('#runsList');
    if (allRuns.length === 0) { container.innerHTML = '<div class="empty">暂无回测记录</div>'; return; }

    const selectAll = _selectedRuns.size === allRuns.length;
    container.innerHTML = `
      <div class="batch-toolbar">
        <label style="display:flex;align-items:center;gap:4px;cursor:pointer;font-size:12px;color:var(--text2)">
          <input type="checkbox" id="selAll" ${selectAll ? 'checked' : ''} onchange="toggleSelectAll()" />
          全选
        </label>
        <span style="color:var(--text-muted);font-size:11px" id="selCount">${_selectedRuns.size} 条选中</span>
        <button class="btn btn-sm btn-danger" id="btnBatchDel" onclick="batchDelete()" style="${_selectedRuns.size ? '' : 'display:none'};font-size:11px">删除选中</button>
      </div>
    ` + allRuns.map(r => {
      const m = r.metrics || {};
      const ret = (m.total_return_pct || 0);
      const checked = _selectedRuns.has(r.id) ? 'checked' : '';
      return `<div class="run-row">
        <input type="checkbox" class="run-cb" data-id="${r.id}" ${checked} onchange="toggleRun(${r.id})" style="margin-right:4px" />
        <div class="info" onclick="showResult(${r.id})" style="cursor:pointer;flex:1">
          <div class="name">${r.strategy_name}</div>
          <div class="meta">${r.codes} · ${r.start_date} ~ ${r.end_date}</div>
        </div>
        <div class="stat" style="text-align:right;margin-right:8px">
          <div class="val" style="color:${ret >= 0 ? 'var(--green)' : 'var(--red)'}">${ret >= 0 ? '+' : ''}${ret.toFixed(2)}%</div>
          <div class="lbl">夏普 ${(m.sharpe_ratio||0).toFixed(2)}</div>
        </div>
        <button class="btn btn-sm btn-danger" onclick="event.stopPropagation();deleteRun(${r.id})" style="font-size:11px;padding:3px 10px">单个</button>
      </div>`;
    }).join('');
  } catch {}
}

function toggleSelectAll() {
  const checked = document.getElementById('selAll').checked;
  if (checked) allRuns.forEach(r => _selectedRuns.add(r.id));
  else _selectedRuns.clear();
  loadRuns();
}

function toggleRun(id) {
  if (_selectedRuns.has(id)) _selectedRuns.delete(id);
  else _selectedRuns.add(id);
  document.getElementById('selCount').textContent = _selectedRuns.size + ' 条选中';
  document.getElementById('btnBatchDel').style.display = _selectedRuns.size ? '' : 'none';
  const selAll = document.getElementById('selAll');
  if (selAll) selAll.checked = _selectedRuns.size === allRuns.length;
}

async function batchDelete() {
  if (_selectedRuns.size === 0) return;
  if (!confirm(`确定删除选中的 ${_selectedRuns.size} 条回测记录？`)) return;
  try {
    const ids = Array.from(_selectedRuns);
    await api.batchDeleteRuns(ids);
    addNotif(`已删除 ${ids.length} 条回测记录`, 'success');
    _selectedRuns.clear();
    loadRuns();
  } catch (e) { addNotif('批量删除失败: ' + e.message, 'error'); }
}

async function deleteRun(runId) {
  if (!confirm('确定删除该回测记录？')) return;
  try {
    await api.deleteRun(runId);
    addNotif('已删除回测记录', 'success');
    loadRuns();
  } catch (e) { addNotif('删除失败: ' + e.message, 'error'); }
}

async function showResult(runId) {
  try {
    const runs = allRuns.length ? allRuns : (await api.getRuns()).runs || [];
    const run = runs.find(r => r.id === runId);
    if (!run) return;

    navigate('results');
    const detail = $('#resultDetail');
    detail.style.display = 'block';
    $('#resultTitle').textContent = `${run.strategy_name} 回测详情`;

    const m = run.metrics || {};
    const metricsHtml = [
      { k: '总收益率', v: `${(m.total_return_pct||0).toFixed(2)}%`, cls: (m.total_return_pct||0) >= 0 ? 'good' : 'bad' },
      { k: '年化收益', v: `${(m.annualized_return_pct||0).toFixed(2)}%`, cls: (m.annualized_return_pct||0) >= 0 ? 'good' : 'bad' },
      { k: '夏普比率', v: (m.sharpe_ratio||0).toFixed(2), cls: (m.sharpe_ratio||0) >= 1 ? 'good' : 'neutral' },
      { k: '最大回撤', v: `${(m.max_drawdown_pct||0).toFixed(2)}%`, cls: 'bad' },
      { k: '交易次数', v: m.total_trades || 0, cls: 'neutral' },
      { k: '胜率', v: `${(m.win_rate||0).toFixed(1)}%`, cls: (m.win_rate||0) > 50 ? 'good' : 'bad' },
      { k: '盈亏比', v: m.profit_factor || 0, cls: (m.profit_factor||0) >= 2 ? 'good' : 'neutral' },
      { k: '最终权益', v: (m.final_equity||0).toLocaleString(), cls: 'neutral' },
    ];
    $('#metricsGrid').innerHTML = metricsHtml.map(x =>
      `<div class="metric-item ${x.cls}"><div class="val">${x.v}</div><div class="lbl">${x.k}</div></div>`
    ).join('');

    // Evaluation
    renderEval(runId);

    // Trades
    try {
      const trades = await api.getTrades(runId);
      renderTrades(trades.trades || []);
    } catch { $('#tradesTable').innerHTML = ''; }

    // Equity curve chart
    renderEquityCurve(run);

  } catch (e) { console.error(e); }
}

function renderTrades(trades) {
  const container = $('#tradesTable');
  if (!trades.length) { container.innerHTML = '<div class="empty">暂无交易</div>'; return; }
  container.innerHTML = `<table>
    <tr><th>日期</th><th>股票</th><th>方向</th><th>价格</th><th>数量</th><th>盈亏</th></tr>
    ${trades.map(t => `<tr>
      <td>${t.date}</td><td>${t.code}</td>
      <td style="color:${t.direction === 'buy' ? 'var(--green)' : 'var(--red)'}">${t.direction === 'buy' ? '买入' : '卖出'}</td>
      <td>${t.price.toFixed(2)}</td><td>${t.shares.toFixed(0)}</td>
      <td style="color:${(t.pnl||0) >= 0 ? 'var(--green)' : 'var(--red)'}">${(t.pnl||0).toFixed(2)}</td>
    </tr>`).join('')}
  </table>`;
}

// ── Evaluation ───────────────────────────────────────────────
let currentEvalRunId = null;

async function renderEval(runId) {
  currentEvalRunId = runId;
  try {
    const data = await window.quant.request(`/backtest/runs/${runId}/eval`);
    renderStars(data.rating || 0);
    $('#evalNotes').value = data.notes || '';
    $('#evalSaved').style.display = 'none';
  } catch {}
}

function renderStars(rating) {
  const stars = document.querySelectorAll('#starRating span');
  stars.forEach((span, i) => {
    span.textContent = i < rating ? '★' : '☆';
    span.style.color = i < rating ? '#ff9800' : '#555';
    span.onclick = () => selectStar(i + 1);
  });
}

function selectStar(rating) {
  renderStars(rating);
}

async function saveEval() {
  const notes = $('#evalNotes').value.trim();
  const stars = document.querySelectorAll('#starRating span');
  let rating = 0;
  stars.forEach((s, i) => { if (s.textContent === '★') rating = i + 1; });
  try {
    await window.quant.request(`/backtest/runs/${currentEvalRunId}/eval`, {
      method: 'POST',
      body: JSON.stringify({ rating, notes, tags: '' }),
    });
    $('#evalSaved').style.display = 'inline';
    setTimeout(() => $('#evalSaved').style.display = 'none', 2000);
  } catch (e) { addNotif('保存失败: ' + e.message, 'error'); }
}

function renderEquityCurve(run) {
  // Try to get equity curve from API - for now use simulated data from metrics
  // In production the API would return the equity curve array
  if (chartInstance) chartInstance.dispose();
  chartInstance = echarts.init(document.getElementById('equityChart'));

  // Generate a simple equity curve based on metrics
  const points = 100;
  const totalRet = (run.metrics?.total_return_pct || 0) / 100;
  const data = [];
  for (let i = 0; i <= points; i++) {
    const t = i / points;
    // Simple curve from 0 to totalRet
    const val = 1 + totalRet * t * (1 + 0.3 * Math.sin(t * Math.PI * 3));
    data.push((val * (run.initial_capital || 1000000)).toFixed(2));
  }

  chartInstance.setOption({
    tooltip: { trigger: 'axis', valueFormatter: v => '¥' + Number(v).toLocaleString() },
    grid: { left: '5%', right: '5%', top: '5%', bottom: '5%' },
    xAxis: { type: 'category', show: false },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } }, axisLabel: { color: '#888' } },
    series: [{
      type: 'line', data, smooth: true, showSymbol: false,
      lineStyle: { color: '#4fc3f7', width: 2 },
      areaStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1, [{offset:0,color:'rgba(79,195,247,0.3)'},{offset:1,color:'rgba(79,195,247,0.01)'}]) },
    }],
  });
}

// ── Optimization ──────────────────────────────────────────────
async function runOptimize() {
  const name = $('#optStrategySelect').value;
  const codes = window._optTagInput ? window._optTagInput.getCodes() : [];
  if (!codes.length) { addNotif('请先添加股票代码', 'info'); return; }

  const s = allStrategies.find(x => x.name === name);
  if (!s || !s.params_spec) { addNotif('请选择策略', 'info'); return; }

  const paramGrid = {};
  s.params_spec.forEach(p => {
    const vals = prompt(`请输入 ${p.name} 的取值范围（用逗号分隔，如 ${p.default || 1},${(p.default||1)*2}）`);
    if (vals) paramGrid[p.name] = vals.split(/[,，]+/).map(v => p.type === 'float' ? parseFloat(v) : parseInt(v)).filter(v => !isNaN(v));
  });

  if (Object.keys(paramGrid).length === 0) return;

  const data = {
    strategy_name: name,
    base_params: {},
    param_grid: paramGrid,
    codes,
    start_date: $('#optStart').value,
    end_date: $('#optEnd').value || new Date().toISOString().slice(0,10),
    initial_capital: 1000000,
  };

  try {
    const res = await api.optimize(data);
    const results = res.results || [];
    const container = $('#optResults');
    container.style.display = 'block';

    if (results.length === 0) { $('#optTable').innerHTML = '<div class="empty">无结果</div>'; return; }

    const paramKeys = Object.keys(paramGrid);
    $('#optTable').innerHTML = `<table class="opt-table">
      <tr><th>#</th>${paramKeys.map(k => `<th>${k}</th>`).join('')}<th>收益率</th><th>夏普</th><th>回撤</th><th>交易</th></tr>
      ${results.map((r, i) => `<tr class="${i === 0 ? 'best' : ''}">
        <td>${i + 1}</td>
        ${paramKeys.map(k => `<td>${r.params[k]}</td>`).join('')}
        <td style="color:${(r.metrics.total_return_pct||0) >= 0 ? 'var(--green)' : 'var(--red)'}">${(r.metrics.total_return_pct||0).toFixed(2)}%</td>
        <td>${(r.metrics.sharpe_ratio||0).toFixed(2)}</td>
        <td>${(r.metrics.max_drawdown_pct||0).toFixed(1)}%</td>
        <td>${r.metrics.total_trades||0}</td>
      </tr>`).join('')}
    </table>`;
  } catch (e) { addNotif('优化失败: ' + e.message, 'error'); }
}

// ── Init ───────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  // Set default end date to today
  const today = new Date().toISOString().slice(0, 10);
  $('#btEnd').value = today;
  $('#optEnd').value = today;

  loadStrategies();
  loadDashboard();
  setupAutocomplete();
  setupIndicatorUI();
  window._btTagInput = createStockTagInput('btTagContainer', 'btTagList', 'btCodes', 'btDropdown', 5);
  window._optTagInput = createStockTagInput('optTagContainer', 'optTagList', 'optCodes', 'optDropdown', 5);
  addNotif('系统已就绪', 'info');
  showStockTip('点「拉取股票列表」导入数据，或在输入框中搜索');

  // Copy strategy select to optimize
  setInterval(() => {
    if ($('#optStrategySelect').options.length === 0 && $('#strategySelect').options.length > 0) {
      $('#optStrategySelect').innerHTML = $('#strategySelect').innerHTML;
    }
  }, 1000);
});
