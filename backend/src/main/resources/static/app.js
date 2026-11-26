/* Stock Portfolio Tracker - dashboard logic. Talks only to the Spring Boot REST API (/api/...). */
(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const esc = Charts.esc;
  const state = { portfolios: [], stocks: [], portfolioId: null, dashStale: true, alertTimer: null };

  // ------------------------------------------------------------ formatting
  const inr = (v) => v == null ? '\u2013' : (v < 0 ? '-' : '') + '\u20B9' + Math.abs(v).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const signedInr = (v) => (v > 0 ? '+' : '') + inr(v);
  const pct = (v, d) => v == null ? '\u2013' : (v * 100).toFixed(d == null ? 2 : d) + '%';        // v is a fraction
  const pct100 = (v) => v == null ? '\u2013' : (v > 0 ? '+' : '') + v.toFixed(2) + '%';           // v is already in percent
  const dec = (v, d) => v == null ? '\u2013' : Number(v).toFixed(d == null ? 2 : d);
  const sign = (v) => v > 0 ? 'pos' : v < 0 ? 'neg' : '';
  const today = () => new Date().toISOString().slice(0, 10);

  // ------------------------------------------------------------ API helper
  async function api(path, options) {
    let res;
    try {
      res = await fetch(path, Object.assign({ headers: { 'Content-Type': 'application/json' } }, options));
    } catch (e) {
      throw new Error('Cannot reach the server. Is Spring Boot running on port 8080?');
    }
    if (res.status === 204) return null;
    const data = await res.json().catch(() => null);
    if (!res.ok) throw new Error((data && data.error) || ('Request failed (' + res.status + ')'));
    return data;
  }

  function showAlert(message, kind) {
    const box = $('alert');
    box.className = 'alert ' + (kind || 'error');
    box.textContent = message;
    clearTimeout(state.alertTimer);
    if (kind === 'ok') state.alertTimer = setTimeout(() => box.classList.add('hidden'), 4000);
  }
  const clearAlert = () => $('alert').classList.add('hidden');

  // ------------------------------------------------------------ small HTML builders
  function kpi(label, value, sub, cls, tip) {
    return '<div class="kpi"><div class="label"' + (tip ? ' title="' + esc(tip) + '"' : '') + '>' + esc(label) + '</div>' +
      '<div class="value ' + (cls || '') + '">' + value + '</div>' + (sub ? '<div class="sub">' + sub + '</div>' : '') + '</div>';
  }
  function table(el, head, rows, emptyText) {
    if (!rows.length) { el.innerHTML = '<tbody><tr><td style="text-align:left">' + esc(emptyText || 'Nothing here yet.') + '</td></tr></tbody>'; return; }
    el.innerHTML = '<thead><tr>' + head.map((h) => '<th>' + h + '</th>').join('') + '</tr></thead><tbody>' + rows.join('') + '</tbody>';
  }
  const signalBadge = (s) => '<span class="badge ' + s.toLowerCase() + '">' + esc(s) + '</span>';

  // ------------------------------------------------------------ tabs
  function showTab(name) {
    document.querySelectorAll('.tab').forEach((t) => t.classList.toggle('active', t.dataset.tab === name));
    document.querySelectorAll('.panel').forEach((p) => p.classList.toggle('hidden', p.id !== 'tab-' + name));
    if (name === 'dashboard') { if (state.dashStale) loadDashboard(); else pollQuotes(); }
    if (name === 'trades') loadTrades();
    if (name === 'signals') loadLeaderboard();
  }

  // ------------------------------------------------------------ reference data
  async function loadStocks() {
    state.stocks = await api('/api/stocks');
    const tradable = state.stocks.filter((s) => s.sector !== 'Index');
    const opt = (s) => '<option value="' + esc(s.symbol) + '">' + esc(s.symbol) + ' \u2013 ' + esc(s.companyName) + '</option>';
    $('tfSymbol').innerHTML = tradable.map(opt).join('');
    $('sgSymbol').innerHTML = state.stocks.map(opt).join('');
  }

  async function loadPortfolios(selectId) {
    state.portfolios = await api('/api/portfolios');
    const sel = $('portfolioSelect');
    sel.innerHTML = state.portfolios.map((p) => '<option value="' + p.id + '">' + esc(p.portfolioName) + '</option>').join('');
    if (selectId) sel.value = String(selectId);
    state.portfolioId = sel.value ? Number(sel.value) : null;
  }

  // ------------------------------------------------------------ dashboard
  async function loadDashboard() {
    if (state.portfolioId == null) {
      $('dashEmpty').textContent = 'Create a portfolio in the "Trades & Stocks" tab to get started.';
      $('dashEmpty').classList.remove('hidden'); $('dashContent').classList.add('hidden'); return;
    }
    clearAlert();
    $('dashEmpty').classList.add('hidden'); $('dashContent').classList.add('hidden'); $('dashLoading').classList.remove('hidden');
    $('refreshBtn').disabled = true;
    try {
      const d = await api('/api/portfolios/' + state.portfolioId + '/dashboard?period=' + $('periodSelect').value);
      renderDashboard(d);
      state.dashStale = false;
    } catch (e) {
      $('dashEmpty').textContent = 'Could not build the dashboard. See the message above.';
      $('dashEmpty').classList.remove('hidden');
      $('sourceBadge').className = 'badge muted'; $('sourceBadge').textContent = 'no data';
      showAlert(e.message, 'error');
    } finally {
      $('dashLoading').classList.add('hidden'); $('refreshBtn').disabled = false;
    }
  }

  // ---- live prices ---------------------------------------------------------
  const live = { timer: null, marketTimer: null, holdings: [], realised: 0, quotes: {}, prev: {}, polling: false };

  /** True during NSE trading hours (Mon-Fri 9:15-15:30 IST). Exchange holidays are not considered. */
  function marketOpen() {
    const parts = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date());
    const get = (t) => parts.find((p) => p.type === t).value;
    const mins = Number(get('hour')) * 60 + Number(get('minute'));
    return !['Sat', 'Sun'].includes(get('weekday')) && mins >= 9 * 60 + 15 && mins <= 15 * 60 + 30;
  }
  function updateMarketBadge() {
    const open = marketOpen(), b = $('marketBadge');
    b.className = 'badge ' + (open ? 'buy' : 'hold');
    b.textContent = open ? 'NSE market open' : 'NSE market closed';
    b.title = 'NSE hours: Mon-Fri 9:15-15:30 IST. Exchange holidays are not considered.';
  }

  /** Re-prices every holding with the latest quotes (or the last known price if no quote yet). */
  function computeRows() {
    const rows = live.holdings.map((h) => {
      const q = live.quotes[h.symbol];
      const price = q ? q.price : h.last_price;
      const mv = h.quantity * price;
      return Object.assign({}, h, {
        last_price: price, market_value: mv, unrealised_pnl: mv - h.invested, unrealised_pnl_pct: (mv / h.invested - 1) * 100,
        day_pnl: q ? h.quantity * (price - q.previous_close) : null, day_pct: q ? q.change_pct : null
      });
    });
    const total = rows.reduce((s, r) => s + r.market_value, 0);
    rows.forEach((r) => { r.weight_pct = total ? r.market_value / total * 100 : 0; });
    return rows;
  }

  function renderPortfolio() {
    const rows = computeRows();
    const sum = (f) => rows.reduce((t, r) => t + f(r), 0);
    const invested = sum((r) => r.invested), value = sum((r) => r.market_value), unreal = value - invested;
    const haveDay = rows.length > 0 && rows.every((r) => r.day_pnl != null);
    const day = haveDay ? sum((r) => r.day_pnl) : null;

    $('pnlCards').innerHTML =
      kpi('Market value', inr(value), 'Invested ' + inr(invested), '', 'Current value of all open positions at the latest price') +
      kpi('Today\'s P&L', day == null ? '\u2013' : signedInr(day), day == null ? 'Waiting for live quotes' : pct100(day / (value - day) * 100) + ' since previous close', sign(day), 'Change in value since yesterday\'s close') +
      kpi('Unrealised P&L', signedInr(unreal), pct100(invested ? (unreal / invested) * 100 : 0) + ' on invested amount', sign(unreal), 'Profit or loss on shares you still hold') +
      kpi('Realised P&L', signedInr(live.realised), 'From shares already sold', sign(live.realised), 'Profit or loss locked in by selling, after fees') +
      kpi('Total P&L', signedInr(unreal + live.realised), 'Realised + unrealised', sign(unreal + live.realised));

    const sectorOf = {}; state.stocks.forEach((s) => { sectorOf[s.symbol] = s.sector || 'Other'; });
    const bySector = {}; rows.forEach((r) => { const k = sectorOf[r.symbol] || 'Other'; bySector[k] = (bySector[k] || 0) + r.market_value; });
    Charts.doughnut($('chartStock'), rows.map((r) => ({ label: r.symbol.replace('.NS', ''), value: r.market_value })), { label: 'Allocation by stock' });
    Charts.doughnut($('chartSector'), Object.entries(bySector).map(([k, v]) => ({ label: k, value: v })), { label: 'Allocation by sector' });
    Charts.bars($('chartPnl'), rows.map((r) => ({ label: r.symbol.replace('.NS', ''), value: r.unrealised_pnl })), { signed: true, label: 'Unrealised P&L by stock' });

    table($('holdingsTable'), ['Stock', 'Qty', 'Avg cost', 'Last price', 'Today', 'Invested', 'Market value', 'P&L', 'P&L %', 'Weight'],
      rows.map((r) => {
        const before = live.prev[r.symbol];
        const flash = before != null && r.last_price !== before ? (r.last_price > before ? 'flash-up' : 'flash-down') : '';
        live.prev[r.symbol] = r.last_price;
        return '<tr><td><span class="sym">' + esc(r.symbol) + '</span><span class="co">' + esc(r.company_name || '') + '</span></td>' +
          '<td>' + r.quantity + '</td><td>' + inr(r.avg_cost) + '</td><td class="' + flash + '">' + inr(r.last_price) + '</td>' +
          '<td class="' + sign(r.day_pnl) + '">' + (r.day_pct == null ? '\u2013' : pct100(r.day_pct)) + '</td><td>' + inr(r.invested) + '</td>' +
          '<td>' + inr(r.market_value) + '</td><td class="' + sign(r.unrealised_pnl) + '">' + signedInr(r.unrealised_pnl) + '</td>' +
          '<td class="' + sign(r.unrealised_pnl_pct) + '">' + pct100(r.unrealised_pnl_pct) + '</td><td>' + r.weight_pct.toFixed(1) + '%</td></tr>';
      }));

    const sources = Object.values(live.quotes).map((q) => q.source);
    const allLive = sources.length > 0 && sources.every((x) => x === 'live');
    $('sourceBadge').className = 'badge ' + (allLive ? 'live' : 'cached');
    $('sourceBadge').textContent = allLive ? 'Live prices' : 'Cached prices (offline)';
  }

  function setLiveStatus(text, on) {
    $('liveStatus').textContent = text;
    $('liveDot').classList.toggle('off', !on);
  }

  async function pollQuotes() {
    const active = document.querySelector('.tab.active').dataset.tab;
    if (live.polling || document.hidden || active !== 'dashboard' || !live.holdings.length) return;
    live.polling = true;
    try {
      const symbols = live.holdings.map((h) => h.symbol);
      const results = await Promise.allSettled(symbols.map((s) => api('/api/market/quote/' + encodeURIComponent(s))));
      let ok = 0;
      results.forEach((res, i) => { if (res.status === 'fulfilled' && res.value) { live.quotes[symbols[i]] = res.value; ok++; } });
      if (ok) {
        renderPortfolio();
        const ms = Number($('liveInterval').value);
        setLiveStatus('Updated ' + new Date().toLocaleTimeString('en-IN') + (ms ? ' \u00B7 refreshes every ' + ms / 1000 + ' s' : ' \u00B7 auto-refresh off'), ms > 0);
      } else {
        setLiveStatus('Could not fetch new prices, showing the last known ones. Retrying\u2026', false);
      }
    } finally { live.polling = false; }
  }

  function startLive() {
    clearInterval(live.timer);
    const ms = Number($('liveInterval').value);
    if (ms > 0) live.timer = setInterval(pollQuotes, ms);
    else setLiveStatus('Auto-refresh is off. Press Refresh to update prices.', false);
    clearInterval(live.marketTimer); updateMarketBadge(); live.marketTimer = setInterval(updateMarketBadge, 60000);
    pollQuotes();
  }

  function renderDashboard(d) {
    const s = d.summary, r = d.risk, holdings = d.holdings || [];
    live.holdings = holdings; live.realised = s.realised_pnl; live.quotes = {}; live.prev = {};

    if (!holdings.length) {
      $('dashContent').classList.add('hidden');
      $('dashEmpty').textContent = 'No open holdings. Realised P&L so far: ' + inr(s.realised_pnl);
      $('dashEmpty').classList.remove('hidden');
      return;
    }

    if (r) {
      $('riskHint').textContent = r.period + ' \u00B7 ' + r.observations + ' trading days \u00B7 risk-free rate ' + (r.risk_free_rate * 100).toFixed(1) + '% \u00B7 based on daily history, press Refresh to recalculate';
      $('riskCards').innerHTML =
        kpi('Sharpe ratio', dec(r.sharpe_ratio), r.sharpe_ratio >= 1 ? 'Good risk-adjusted return' : r.sharpe_ratio >= 0 ? 'Modest risk-adjusted return' : 'Return below risk-free rate', sign(r.sharpe_ratio),
          'Excess return over the risk-free rate per unit of volatility (annualised). Above 1 is generally considered good.') +
        kpi('Beta vs NIFTY 50', dec(r.beta), r.beta == null ? '' : r.beta > 1 ? 'Moves more than the market' : 'Moves less than the market', '',
          'How strongly the portfolio moves with the NIFTY 50. 1 = same as market, above 1 = more volatile, below 1 = calmer.') +
        kpi('Annual return', pct(r.annual_return), 'Annualised, past period', sign(r.annual_return), 'Return over the chosen period, scaled to a year (uses today\'s weights)') +
        kpi('Volatility', pct(r.volatility), 'Annualised std. deviation', '', 'How much daily returns swing. Higher means a bumpier ride.') +
        kpi('Max drawdown', pct(r.max_drawdown), 'Worst peak-to-trough fall', 'neg', 'Largest fall from a previous high in the chosen period') +
        kpi('1-day VaR (95%)', pct(r.var_95), 'Loss not exceeded on 95% of days', '', 'Historical Value at Risk: on 95 of 100 days the loss should be smaller than this');

      const per = Object.entries(r.per_stock || {});
      table($('riskTable'), ['Stock', 'Annual return', 'Volatility', 'Sharpe', 'Beta', 'Max drawdown'],
        per.map(([sym, m]) => '<tr><td><span class="sym">' + esc(sym) + '</span></td><td class="' + sign(m.annual_return) + '">' + pct(m.annual_return) +
          '</td><td>' + pct(m.volatility) + '</td><td>' + dec(m.sharpe_ratio) + '</td><td>' + dec(m.beta) + '</td><td class="neg">' + pct(m.max_drawdown) + '</td></tr>'));
    }

    // company names and sector data are filled in by the server; the P&L numbers are recomputed live in the browser
    renderPortfolio();
    $('sourceBadge').className = 'badge ' + (s.price_source === 'live' ? 'live' : 'cached');
    $('sourceBadge').textContent = s.price_source === 'live' ? 'Live prices' : 'Cached prices (offline)';
    $('dashContent').classList.remove('hidden');
    startLive();
  }

  // ------------------------------------------------------------ trades
  async function loadTrades() {
    if (state.portfolioId == null) { table($('tradesTable'), [], [], 'Create a portfolio first.'); return; }
    try {
      const list = await api('/api/portfolios/' + state.portfolioId + '/trades');
      table($('tradesTable'), ['Date', 'Stock', 'Type', 'Qty', 'Price', 'Fees', ''],
        list.slice().reverse().map((t) => '<tr><td>' + esc(t.tradeDate) + '</td><td><span class="sym">' + esc(t.symbol) + '</span></td>' +
          '<td>' + signalBadge(t.tradeType) + '</td><td>' + t.quantity + '</td><td>' + inr(t.price) + '</td><td>' + inr(t.fees) +
          '</td><td><button class="btn small danger" data-del="' + t.id + '">Delete</button></td></tr>'),
        'No trades yet. Add your first trade above.');
    } catch (e) { showAlert(e.message, 'error'); }
  }

  async function submitTrade(ev) {
    ev.preventDefault();
    clearAlert();
    const body = {
      symbol: $('tfSymbol').value, tradeType: $('tfType').value, quantity: Number($('tfQty').value),
      price: Number($('tfPrice').value), fees: Number($('tfFees').value || 0), tradeDate: $('tfDate').value
    };
    try {
      await api('/api/portfolios/' + state.portfolioId + '/trades', { method: 'POST', body: JSON.stringify(body) });
      $('tfQty').value = ''; $('tfPrice').value = '';
      state.dashStale = true;
      showAlert('Trade added.', 'ok');
      loadTrades();
    } catch (e) { showAlert(e.message, 'error'); }
  }

  async function deleteTrade(id) {
    if (!confirm('Delete this trade?')) return;
    try {
      await api('/api/portfolios/' + state.portfolioId + '/trades/' + id, { method: 'DELETE' });
      state.dashStale = true;
      showAlert('Trade deleted.', 'ok');
      loadTrades();
    } catch (e) { showAlert(e.message, 'error'); }
  }

  async function submitStock(ev) {
    ev.preventDefault();
    clearAlert();
    const body = { symbol: $('sfSymbol').value.trim(), companyName: $('sfName').value.trim(), sector: $('sfSector').value.trim() || null };
    try {
      const s = await api('/api/stocks', { method: 'POST', body: JSON.stringify(body) });
      $('stockForm').reset();
      await loadStocks();
      showAlert(s.symbol + ' added. You can now trade it and run signals on it.', 'ok');
    } catch (e) { showAlert(e.message, 'error'); }
  }

  async function submitPortfolio(ev) {
    ev.preventDefault();
    clearAlert();
    try {
      const p = await api('/api/portfolios', { method: 'POST', body: JSON.stringify({ portfolioName: $('pfName').value.trim() }) });
      $('portfolioForm').reset();
      await loadPortfolios(p.id);
      state.dashStale = true;
      showAlert('Portfolio "' + p.portfolioName + '" created and selected.', 'ok');
      loadTrades();
    } catch (e) { showAlert(e.message, 'error'); }
  }

  // ------------------------------------------------------------ signals
  async function runSignals(ev) {
    ev.preventDefault();
    clearAlert();
    const symbol = $('sgSymbol').value, strategy = $('sgStrategy').value, period = $('sgPeriod').value;
    const btn = ev.target.querySelector('button');
    $('sgResult').classList.add('hidden');
    $('sgLoading').textContent = strategy === 'LSTM'
      ? 'Training the LSTM network on ' + symbol + '\u2026 this can take 1\u20132 minutes.'
      : 'Running ' + strategy.replace('_', ' ').toLowerCase() + ' on ' + symbol + '\u2026';
    $('sgLoading').classList.remove('hidden');
    btn.disabled = true;
    try {
      const r = await api('/api/signals/' + encodeURIComponent(symbol) + '?strategy=' + strategy + '&period=' + period);
      renderSignals(r);
      loadLeaderboard();
    } catch (e) { showAlert(e.message, 'error'); }
    finally { $('sgLoading').classList.add('hidden'); btn.disabled = false; }
  }

  function renderSignals(r) {
    const b = r.backtest, ls = r.latest_signal, m = r.model;
    const beat = b.strategy_return > b.benchmark_return;
    $('sgCards').innerHTML =
      kpi('Latest signal', signalBadge(ls.signal), esc(ls.date) + (ls.confidence != null ? ' \u00B7 P(up) ' + pct(ls.confidence, 1) : ''), '', 'What the strategy would do on the most recent trading day') +
      kpi('Strategy return', pct(b.strategy_return, 1), 'After 0.1% cost per trade', sign(b.strategy_return)) +
      kpi('Buy & hold return', pct(b.benchmark_return, 1), beat ? 'Strategy beat buy & hold' : 'Strategy did not beat buy & hold', sign(b.benchmark_return), 'Simply buying on the first day and holding') +
      kpi('Sharpe ratio', dec(b.sharpe_ratio), 'Strategy only', sign(b.sharpe_ratio)) +
      kpi('Max drawdown', pct(b.max_drawdown, 1), 'Worst fall of the strategy', 'neg') +
      kpi('Trades made', b.num_trades, esc(b.start_date) + ' to ' + esc(b.end_date));

    Charts.lines($('chartCurve'), {
      dates: r.curve.dates, baseline: 1, label: 'Growth of 1 rupee',
      format: (v) => ((v - 1) * 100 >= 0 ? '+' : '') + ((v - 1) * 100).toFixed(1) + '%',
      series: [{ name: 'Strategy', values: r.curve.strategy, color: Charts.PALETTE[0] },
               { name: 'Buy & hold', values: r.curve.buy_hold, color: Charts.PALETTE[2] }]
    });

    if (m) {
      const better = m.test_accuracy > m.baseline_accuracy;
      let html =
        '<div class="model-line"><span>Test accuracy</span><b>' + pct(m.test_accuracy, 1) + '</b></div>' +
        '<div class="model-line"><span title="Accuracy of always guessing the more common direction">Baseline accuracy</span><b>' + pct(m.baseline_accuracy, 1) + '</b></div>' +
        '<div class="model-line"><span>Precision (BUY calls)</span><b>' + pct(m.test_precision, 1) + '</b></div>' +
        '<div class="model-line"><span>Training / test days</span><b>' + m.train_rows + ' / ' + m.test_rows + '</b></div>';
      html += '<div class="verdict ' + (better ? 'good' : '') + '">' + (better
        ? 'The model beats the simple baseline on unseen data, but a small edge can be luck. Treat it with caution.'
        : 'On unseen data the model did not beat the "always guess the common direction" baseline. Daily stock moves are very hard to predict.') + '</div>';
      if (m.feature_importance) html += '<h3 style="margin-top:14px">What the model looked at</h3><div id="fiChart"></div>';
      $('modelBody').innerHTML = html;
      if (m.feature_importance) {
        Charts.bars($('fiChart'), Object.entries(m.feature_importance).map(([k, v]) => ({ label: k, value: v })),
          { format: (v) => (v * 100).toFixed(1) + '%', label: 'Feature importance' });
      }
    } else {
      $('modelBody').innerHTML = '<p class="note">Rule-based strategy: there is no trained model to evaluate. It buys when the ' +
        r.parameters.fast + '-day average rises above the ' + r.parameters.slow + '-day average and sells when it falls below.</p>';
    }

    $('recentSignals').innerHTML = r.recent_signals.length
      ? '<div class="signal-list">' + r.recent_signals.map((s) => '<span class="signal-chip">' + signalBadge(s.signal) + esc(s.date) + '</span>').join('') + '</div>'
      : '<p class="note">No BUY or SELL signals in this period.</p>';
    $('sgResult').classList.remove('hidden');
  }

  async function loadLeaderboard() {
    try {
      const rows = await api('/api/backtests/leaderboard');
      table($('leaderTable'), ['Strategy', 'Avg Sharpe', 'Avg return', 'Runs'],
        rows.map((x) => '<tr><td><span class="sym">' + esc(x.strategy) + '</span></td><td>' + dec(x.avg_sharpe) + '</td><td class="' + sign(x.avg_return) + '">' +
          pct(x.avg_return, 1) + '</td><td>' + x.runs + '</td></tr>'),
        'Run a simulation above and the results will be summarised here.');
    } catch (e) { /* leaderboard is optional; ignore */ }
  }

  // ------------------------------------------------------------ start-up
  async function init() {
    $('tfDate').value = today(); $('tfDate').max = today();
    document.querySelectorAll('.tab').forEach((t) => t.addEventListener('click', () => showTab(t.dataset.tab)));
    $('refreshBtn').addEventListener('click', loadDashboard);
    $('periodSelect').addEventListener('change', () => { state.dashStale = true; loadDashboard(); });
    $('portfolioSelect').addEventListener('change', () => {
      state.portfolioId = Number($('portfolioSelect').value); state.dashStale = true;
      const active = document.querySelector('.tab.active').dataset.tab;
      if (active === 'dashboard') loadDashboard(); else if (active === 'trades') loadTrades();
    });
    $('liveInterval').addEventListener('change', startLive);
    document.addEventListener('visibilitychange', () => { if (!document.hidden) pollQuotes(); });
    $('tradeForm').addEventListener('submit', submitTrade);
    $('stockForm').addEventListener('submit', submitStock);
    $('portfolioForm').addEventListener('submit', submitPortfolio);
    $('signalForm').addEventListener('submit', runSignals);
    $('tradesTable').addEventListener('click', (ev) => { const id = ev.target.dataset && ev.target.dataset.del; if (id) deleteTrade(id); });

    try {
      await Promise.all([loadStocks(), loadPortfolios()]);
    } catch (e) { showAlert(e.message, 'error'); return; }
    loadDashboard();
  }

  document.addEventListener('DOMContentLoaded', init);
})();
