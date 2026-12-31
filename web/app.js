/* Stock Screener Interactive Dashboard Logic */
(function () {
  "use strict";

  const state = {
    rawPayload: null,
    stocks: [],
    market: "ALL",
    signal: "ALL",
    search: "",
    techWeight: 50,
    sortKey: "dynamic_score",
    sortDir: "desc",
    selectedTicker: null,
    chartDays: 90,
  };

  const els = {
    updatedAt: document.getElementById("updated-at"),
    btnRefresh: document.getElementById("btn-refresh"),
    btnTheme: document.getElementById("btn-theme"),
    kpiTopName: document.getElementById("kpi-top-name"),
    kpiTopSub: document.getElementById("kpi-top-sub"),
    kpiStrongCount: document.getElementById("kpi-strong-count"),
    kpiStrongSub: document.getElementById("kpi-strong-sub"),
    kpiTrendCount: document.getElementById("kpi-trend-count"),
    kpiValueCount: document.getElementById("kpi-value-count"),
    searchInput: document.getElementById("search-input"),
    weightSlider: document.getElementById("weight-slider"),
    weightReadout: document.getElementById("weight-readout"),
    filteredCount: document.getElementById("filtered-count"),
    tbody: document.getElementById("stock-tbody"),
    detailContent: document.getElementById("detail-content"),
  };

  function fmtNum(val, digits = 1, suffix = "") {
    if (val === null || val === undefined || Number.isNaN(val)) return "—";
    return Number(val).toLocaleString("ja-JP", {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    }) + suffix;
  }

  function fmtPrice(val, currency) {
    if (val === null || val === undefined) return "—";
    if (currency === "JPY") return "¥" + Math.round(val).toLocaleString("ja-JP");
    return "$" + Number(val).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function fmtPct(val) {
    if (val === null || val === undefined) return "—";
    const sign = val > 0 ? "+" : "";
    return `${sign}${val.toFixed(2)}%`;
  }

  function fmtMarketCap(val, currency) {
    if (!val) return "—";
    if (currency === "JPY") {
      if (val >= 1e12) return (val / 1e12).toFixed(1) + "兆円";
      return (val / 1e8).toFixed(0) + "億円";
    }
    if (val >= 1e12) return "$" + (val / 1e12).toFixed(2) + "T";
    if (val >= 1e9) return "$" + (val / 1e9).toFixed(1) + "B";
    return "$" + (val / 1e6).toFixed(0) + "M";
  }

  function scoreClass(score) {
    if (score >= 70) return "score-high";
    if (score >= 52) return "score-mid";
    return "score-low";
  }

  function calcDynamicScore(stock) {
    const tw = state.techWeight / 100;
    const fw = 1 - tw;
    return Math.round((stock.technical_score * tw + stock.fundamental_score * fw) * 10) / 10;
  }

  function getProcessedStocks() {
    const q = state.search.trim().toLowerCase();
    const list = state.stocks
      .map((s) => ({ ...s, dynamic_score: calcDynamicScore(s) }))
      .filter((s) => {
        if (state.market !== "ALL" && s.market !== state.market) return false;
        if (state.signal !== "ALL") {
          const sigs = (s.signals || []).join(" ");
          if (state.signal === "成長") {
            if (!sigs.includes("成長") && !sigs.includes("増益")) return false;
          } else if (!sigs.includes(state.signal)) {
            return false;
          }
        }
        if (q) {
          const hay = `${s.ticker} ${s.name} ${s.short_name || ""} ${s.sector || ""}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

    // Rank by dynamic score first for display rank
    const byScore = [...list].sort((a, b) => b.dynamic_score - a.dynamic_score);
    const rankMap = new Map(byScore.map((item, idx) => [item.ticker, idx + 1]));
    list.forEach((item) => {
      item.dynamic_rank = rankMap.get(item.ticker);
    });

    const dir = state.sortDir === "asc" ? 1 : -1;
    list.sort((a, b) => {
      const key = state.sortKey === "rank" ? "dynamic_rank" : state.sortKey;
      const va = a[key];
      const vb = b[key];
      if (va == null && vb == null) return 0;
      if (va == null) return 1;
      if (vb == null) return -1;
      return (va - vb) * dir;
    });

    return list;
  }

  function updateKPIs(filtered) {
    if (!filtered.length) {
      els.kpiTopName.textContent = "該当なし";
      els.kpiTopSub.textContent = "条件を緩めてお試しください";
      els.kpiStrongCount.textContent = "0銘柄";
      els.kpiStrongSub.textContent = "対象 0銘柄中";
      els.kpiTrendCount.textContent = "0銘柄";
      els.kpiValueCount.textContent = "0銘柄";
      return;
    }

    const sortedByScore = [...filtered].sort((a, b) => b.dynamic_score - a.dynamic_score);
    const top = sortedByScore[0];
    els.kpiTopName.textContent = `${top.name} (${top.ticker})`;
    els.kpiTopSub.textContent = `総合 ${top.dynamic_score.toFixed(1)}点 / Tech ${top.technical_score} ・ Fund ${top.fundamental_score}`;

    const strong = filtered.filter((s) => s.dynamic_score >= 70);
    els.kpiStrongCount.textContent = `${strong.length} 銘柄`;
    els.kpiStrongSub.textContent = `表示中 ${filtered.length}銘柄中 (${Math.round((strong.length / filtered.length) * 100)}%)`;

    const trend = filtered.filter((s) =>
      (s.technical_signals || []).some((t) => t.includes("パーフェクト") || t.includes("GC") || t.includes("ゴールデンクロス"))
    );
    els.kpiTrendCount.textContent = `${trend.length} 銘柄`;

    const value = filtered.filter((s) =>
      (s.fundamental_signals || []).some((f) => f.includes("割安") || f.includes("PBR") || f.includes("高配当"))
    );
    els.kpiValueCount.textContent = `${value.length} 銘柄`;
  }

  function renderTable() {
    const list = getProcessedStocks();
    els.filteredCount.textContent = String(list.length);
    updateKPIs(list);

    if (!list.length) {
      els.tbody.innerHTML = '<tr><td colspan="11" class="empty-cell">条件に一致する銘柄がありません。</td></tr>';
      return;
    }

    if (!state.selectedTicker || !list.some((s) => s.ticker === state.selectedTicker)) {
      state.selectedTicker = list[0].ticker;
    }

    els.tbody.innerHTML = list
      .map((s) => {
        const retCls = s.ret_1d > 0 ? "pos" : s.ret_1d < 0 ? "neg" : "";
        const selectedCls = s.ticker === state.selectedTicker ? "selected" : "";
        const sigHtml = (s.signals || [])
          .slice(0, 3)
          .map((sig) => {
            let cls = "tech";
            if (sig.includes("過熱")) cls = "warn";
            else if ((s.fundamental_signals || []).includes(sig)) cls = "fund";
            return `<span class="sig-badge ${cls}">${sig}</span>`;
          })
          .join("");

        return `
          <tr class="${selectedCls}" data-ticker="${s.ticker}">
            <td class="num">${s.dynamic_rank}</td>
            <td>
              <div class="stock-cell">
                <div class="stock-name-row">
                  <span class="stock-name">${s.name}</span>
                  <span class="mkt-tag">${s.market}</span>
                </div>
                <div class="stock-meta">${s.ticker} · ${s.sector}</div>
              </div>
            </td>
            <td class="num">${fmtPrice(s.price, s.currency)}</td>
            <td class="num ${retCls}">${fmtPct(s.ret_1d)}</td>
            <td class="num"><span class="score-pill ${scoreClass(s.dynamic_score)}">${s.dynamic_score.toFixed(1)}</span></td>
            <td class="num">${s.technical_score.toFixed(1)}</td>
            <td class="num">${s.fundamental_score.toFixed(1)}</td>
            <td class="num">${fmtNum(s.per, 1)}</td>
            <td class="num">${fmtNum(s.pbr, 2)}</td>
            <td class="num">${fmtNum(s.dividend_yield, 2, "%")}</td>
            <td><div class="sig-list">${sigHtml}</div></td>
          </tr>
        `;
      })
      .join("");

    els.tbody.querySelectorAll("tr[data-ticker]").forEach((tr) => {
      tr.addEventListener("click", () => {
        state.selectedTicker = tr.dataset.ticker;
        renderTable();
      });
    });

    const selectedStock = list.find((s) => s.ticker === state.selectedTicker);
    if (selectedStock) renderDetail(selectedStock);
  }

  function renderDetail(s) {
    const retCls = s.ret_1d > 0 ? "pos" : s.ret_1d < 0 ? "neg" : "";
    const tb = s.technical_breakdown || {};
    const fb = s.fundamental_breakdown || {};

    const sigBadges = (s.signals || [])
      .map((sig) => {
        let cls = "tech";
        if (sig.includes("過熱")) cls = "warn";
        else if ((s.fundamental_signals || []).includes(sig)) cls = "fund";
        return `<span class="sig-badge ${cls}">${sig}</span>`;
      })
      .join("");

    els.detailContent.className = "";
    els.detailContent.innerHTML = `
      <div class="detail-head">
        <div class="detail-title">
          <h3>${s.name}</h3>
          <div class="sub">${s.ticker} · ${s.market === "JP" ? "東証プライム" : s.market === "ETF" ? "主要ETF" : "米国市場"} · ${s.sector} · リスク:${s.risk_level || "中"}</div>
        </div>
        <div class="detail-price-box">
          <div class="detail-price mono">${fmtPrice(s.price, s.currency)}</div>
          <div class="mono ${retCls}" style="font-size:12px;">前日比 ${fmtPct(s.ret_1d)} / 1ヶ月 ${fmtPct(s.ret_1m)}</div>
        </div>
      </div>

      <div class="reason-box">
        <strong>ピックアップ理由：</strong>${s.reason}
        <div class="sig-list" style="max-width:none; margin-top:6px;">${sigBadges || '<span class="sig-badge">中立シグナル</span>'}</div>
      </div>

      <div class="chart-controls">
        <div class="legend-row">
          <span><i class="legend-dot" style="background:var(--sma5)"></i>SMA5</span>
          <span><i class="legend-dot" style="background:var(--sma25)"></i>SMA25</span>
          <span><i class="legend-dot" style="background:var(--sma75)"></i>SMA75</span>
        </div>
        <div class="preset-btns">
          <button class="preset-btn ${state.chartDays === 60 ? "active" : ""}" data-days="60" type="button">3ヶ月</button>
          <button class="preset-btn ${state.chartDays === 120 ? "active" : ""}" data-days="120" type="button">6ヶ月</button>
        </div>
      </div>

      <div class="chart-wrap">
        <canvas id="price-canvas" width="600" height="290"></canvas>
        <div id="chart-tooltip" class="chart-tooltip mono"></div>
      </div>

      <div class="score-bars">
        <div>
          <div class="bar-group-title"><span>テクニカル内訳</span><span class="mono">${s.technical_score.toFixed(1)} / 100</span></div>
          ${renderBar("移動平均・GC", tb.ma_trend || 0, 30, "")}
          ${renderBar("MACDモメンタム", tb.macd || 0, 25, "")}
          ${renderBar("52週高値圏", tb.high_breakout || 0, 25, "")}
          ${renderBar("出来高・RSIバランス", tb.volume_rsi || 0, 20, "")}
        </div>
        <div>
          <div class="bar-group-title"><span>ファンダメンタル内訳</span><span class="mono">${s.fundamental_score.toFixed(1)} / 100</span></div>
          ${renderBar("割安性 (PER)", fb.per || 0, 25, "fund")}
          ${renderBar("資産価値 (PBR)", fb.pbr || 0, 20, "fund")}
          ${renderBar("配当利回り", fb.dividend || 0, 20, "fund")}
          ${renderBar("成長性 (売上/利益)", fb.growth || 0, 20, "fund")}
          ${renderBar("収益性 (ROE)", fb.roe || 0, 15, "fund")}
        </div>
      </div>

      <div class="metrics-grid">
        <div class="metric-box"><div class="k">予想/実績 PER</div><div class="v mono">${fmtNum(s.per, 1, "倍")}</div></div>
        <div class="metric-box"><div class="k">PBR</div><div class="v mono">${fmtNum(s.pbr, 2, "倍")}</div></div>
        <div class="metric-box"><div class="k">配当利回り</div><div class="v mono">${fmtNum(s.dividend_yield, 2, "%")}</div></div>
        <div class="metric-box"><div class="k">売上成長率</div><div class="v mono">${fmtNum(s.revenue_growth, 1, "%")}</div></div>
        <div class="metric-box"><div class="k">利益成長率</div><div class="v mono">${fmtNum(s.earnings_growth, 1, "%")}</div></div>
        <div class="metric-box"><div class="k">ROE</div><div class="v mono">${fmtNum(s.roe, 1, "%")}</div></div>
        <div class="metric-box"><div class="k">25日線乖離率</div><div class="v mono">${fmtPct(s.sma25_dev_pct)}</div></div>
        <div class="metric-box"><div class="k">年率ボラ (リスク)</div><div class="v mono">${fmtNum(s.volatility_20d, 1, "%")} (${s.risk_level || "中"})</div></div>
        <div class="metric-box"><div class="k">直近20日サポート</div><div class="v mono">${fmtPrice(s.support_20d, s.currency)}</div></div>
        <div class="metric-box"><div class="k">RSI (14)</div><div class="v mono">${fmtNum(s.rsi14, 1)}</div></div>
        <div class="metric-box"><div class="k">52週高値比</div><div class="v mono">${fmtNum(s.pct_from_high, 1, "%")}</div></div>
        <div class="metric-box"><div class="k">時価総額/純資産</div><div class="v mono">${fmtMarketCap(s.market_cap, s.currency)}</div></div>
      </div>
    `;

    els.detailContent.querySelectorAll("button[data-days]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.chartDays = Number(btn.dataset.days);
        renderDetail(s);
      });
    });

    drawChart(s);
  }

  function renderBar(label, value, max, cls) {
    const pct = Math.max(0, Math.min(100, (value / max) * 100));
    return `
      <div class="bar-row">
        <div class="bar-row-head"><span>${label}</span><span class="mono">${value}/${max}</span></div>
        <div class="bar-track"><div class="bar-fill ${cls}" style="width:${pct}%"></div></div>
      </div>
    `;
  }

  function drawChart(stock, hoverIdx = -1) {
    const canvas = document.getElementById("price-canvas");
    if (!canvas) return;
    const tooltip = document.getElementById("chart-tooltip");
    const data = (stock.chart || []).slice(-state.chartDays);
    if (!data.length) return;

    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    const width = Math.max(300, rect.width);
    const height = 290;
    canvas.width = width * dpr;
    canvas.height = height * dpr;

    const ctx = canvas.getContext("2d");
    ctx.scale(dpr, dpr);

    const cs = getComputedStyle(document.documentElement);
    const cBg = cs.getPropertyValue("--surface").trim();
    const cBorder = cs.getPropertyValue("--border").trim();
    const cMuted = cs.getPropertyValue("--text-muted").trim();
    const cBull = cs.getPropertyValue("--bull").trim();
    const cBear = cs.getPropertyValue("--bear").trim();
    const cSma5 = cs.getPropertyValue("--sma5").trim();
    const cSma25 = cs.getPropertyValue("--sma25").trim();
    const cSma75 = cs.getPropertyValue("--sma75").trim();
    const cPrimary = cs.getPropertyValue("--primary").trim();

    ctx.fillStyle = cBg;
    ctx.fillRect(0, 0, width, height);

    const padL = 10, padR = 56, padT = 14, padB = 22;
    const priceH = 180;
    const macdTop = padT + priceH + 14;
    const macdH = height - macdTop - padB;
    const plotW = width - padL - padR;

    // Price range
    let minP = Infinity, maxP = -Infinity;
    data.forEach((d) => {
      [d.l, d.h, d.s5, d.s25, d.s75].forEach((v) => {
        if (v != null) {
          if (v < minP) minP = v;
          if (v > maxP) maxP = v;
        }
      });
    });
    const padRange = (maxP - minP) * 0.06 || 1;
    minP -= padRange;
    maxP += padRange;

    const xAt = (i) => padL + ((i + 0.5) / data.length) * plotW;
    const yPrice = (p) => padT + ((maxP - p) / (maxP - minP)) * priceH;

    // Grid lines
    ctx.strokeStyle = cBorder;
    ctx.lineWidth = 1;
    ctx.fillStyle = cMuted;
    ctx.font = "11px ui-monospace, monospace";
    for (let g = 0; g <= 3; g++) {
      const y = padT + (priceH / 3) * g;
      const val = maxP - ((maxP - minP) / 3) * g;
      ctx.beginPath();
      ctx.moveTo(padL, y);
      ctx.lineTo(width - padR, y);
      ctx.stroke();
      const label = stock.currency === "JPY" ? Math.round(val).toLocaleString() : val.toFixed(1);
      ctx.fillText(label, width - padR + 4, y + 4);
    }

    // Candlesticks
    const candleW = Math.max(2, (plotW / data.length) * 0.62);
    data.forEach((d, i) => {
      if (d.o == null || d.c == null) return;
      const x = xAt(i);
      const up = d.c >= d.o;
      ctx.strokeStyle = up ? cBull : cBear;
      ctx.fillStyle = up ? cBull : cBear;

      ctx.beginPath();
      ctx.moveTo(x, yPrice(d.h));
      ctx.lineTo(x, yPrice(d.l));
      ctx.stroke();

      const yTop = yPrice(Math.max(d.o, d.c));
      const yBot = yPrice(Math.min(d.o, d.c));
      ctx.fillRect(x - candleW / 2, yTop, candleW, Math.max(1.5, yBot - yTop));
    });

    // Moving averages
    function drawLine(key, color) {
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      let started = false;
      data.forEach((d, i) => {
        if (d[key] == null) return;
        const x = xAt(i), y = yPrice(d[key]);
        if (!started) { ctx.moveTo(x, y); started = true; }
        else ctx.lineTo(x, y);
      });
      ctx.stroke();
    }
    drawLine("s5", cSma5);
    drawLine("s25", cSma25);
    drawLine("s75", cSma75);

    // MACD panel divider
    ctx.strokeStyle = cBorder;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(padL, macdTop - 4);
    ctx.lineTo(width - padR, macdTop - 4);
    ctx.stroke();
    ctx.fillStyle = cMuted;
    ctx.fillText("MACD", width - padR + 4, macdTop + 10);

    let maxM = 0.001;
    data.forEach((d) => {
      [d.m, d.ms, d.mh].forEach((v) => {
        if (v != null && Math.abs(v) > maxM) maxM = Math.abs(v);
      });
    });
    const yMacd = (v) => macdTop + macdH / 2 - (v / (maxM * 1.15)) * (macdH / 2);

    // Zero line
    ctx.strokeStyle = cBorder;
    ctx.beginPath();
    ctx.moveTo(padL, yMacd(0));
    ctx.lineTo(width - padR, yMacd(0));
    ctx.stroke();

    // MACD Histogram
    data.forEach((d, i) => {
      if (d.mh == null) return;
      const x = xAt(i);
      const y0 = yMacd(0);
      const yv = yMacd(d.mh);
      ctx.fillStyle = d.mh >= 0 ? cBull : cBear;
      ctx.globalAlpha = 0.45;
      ctx.fillRect(x - candleW / 2, Math.min(y0, yv), candleW, Math.max(1, Math.abs(yv - y0)));
      ctx.globalAlpha = 1;
    });

    // MACD & Signal lines
    function drawMacdLine(key, color) {
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.25;
      ctx.beginPath();
      let started = false;
      data.forEach((d, i) => {
        if (d[key] == null) return;
        const x = xAt(i), y = yMacd(d[key]);
        if (!started) { ctx.moveTo(x, y); started = true; }
        else ctx.lineTo(x, y);
      });
      ctx.stroke();
    }
    drawMacdLine("m", cPrimary);
    drawMacdLine("ms", cSma25);

    // X-axis date ticks
    ctx.fillStyle = cMuted;
    const tickIdxs = [0, Math.floor(data.length / 2), data.length - 1];
    tickIdxs.forEach((ti) => {
      if (data[ti]) {
        const tx = Math.min(width - padR - 42, Math.max(padL, xAt(ti) - 24));
        ctx.fillText(data[ti].d.slice(5), tx, height - 6);
      }
    });

    // Hover crosshair
    if (hoverIdx >= 0 && hoverIdx < data.length) {
      const d = data[hoverIdx];
      const hx = xAt(hoverIdx);
      ctx.strokeStyle = cMuted;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(hx, padT);
      ctx.lineTo(hx, height - padB);
      ctx.stroke();
      ctx.setLineDash([]);

      tooltip.style.display = "block";
      tooltip.innerHTML =
        `${d.d} | 終値 ${fmtPrice(d.c, stock.currency)}<br>` +
        `始 ${d.o} 高 ${d.h} 安 ${d.l}<br>` +
        `SMA25 ${d.s25 ?? "—"} | MACD ${d.m ?? "—"}`;
    } else if (tooltip) {
      tooltip.style.display = "none";
    }

    canvas.onmousemove = (e) => {
      const r = canvas.getBoundingClientRect();
      const mx = e.clientX - r.left;
      const idx = Math.floor(((mx - padL) / plotW) * data.length);
      if (idx >= 0 && idx < data.length) drawChart(stock, idx);
    };
    canvas.onmouseleave = () => drawChart(stock, -1);
  }

  async function loadStocks() {
    try {
      const res = await fetch("/api/stocks");
      if (!res.ok) throw new Error("データ未取得");
      const data = await res.json();
      state.rawPayload = data;
      state.stocks = data.stocks || [];
      const dt = data.generated_at ? new Date(data.generated_at).toLocaleString("ja-JP") : "—";
      els.updatedAt.textContent = `最終更新: ${dt} (${state.stocks.length}銘柄)`;
      renderTable();
    } catch (err) {
      els.updatedAt.textContent = "未取得";
      els.tbody.innerHTML = `<tr><td colspan="11" class="empty-cell">データが見つかりません。「再クローリング」ボタンを押して取得してください。</td></tr>`;
    }
  }

  async function triggerRefresh() {
    els.btnRefresh.disabled = true;
    els.btnRefresh.textContent = "クローリング中...";
    try {
      await fetch("/api/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ market: "ALL", force_refresh: false }),
      });
      const timer = setInterval(async () => {
        const st = await (await fetch("/api/status")).json();
        if (!st.running) {
          clearInterval(timer);
          els.btnRefresh.disabled = false;
          els.btnRefresh.textContent = "再クローリング";
          await loadStocks();
        }
      }, 2500);
    } catch {
      els.btnRefresh.disabled = false;
      els.btnRefresh.textContent = "再クローリング";
    }
  }

  // Bind UI events
  document.querySelectorAll(".seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.market = btn.dataset.market;
      renderTable();
    });
  });

  document.querySelectorAll("#signal-filters .chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll("#signal-filters .chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      state.signal = chip.dataset.signal;
      renderTable();
    });
  });

  els.searchInput.addEventListener("input", (e) => {
    state.search = e.target.value;
    renderTable();
  });

  function setTechWeight(val) {
    state.techWeight = Number(val);
    els.weightSlider.value = String(state.techWeight);
    els.weightReadout.textContent = `テクニカル ${state.techWeight}% : ファンダ ${100 - state.techWeight}%`;
    document.querySelectorAll(".preset-btn[data-tech]").forEach((b) => {
      b.classList.toggle("active", Number(b.dataset.tech) === state.techWeight);
    });
    renderTable();
  }

  els.weightSlider.addEventListener("input", (e) => setTechWeight(e.target.value));
  document.querySelectorAll(".preset-btn[data-tech]").forEach((b) => {
    b.addEventListener("click", () => setTechWeight(b.dataset.tech));
  });

  document.querySelectorAll("thead th.sortable").forEach((th) => {
    th.addEventListener("click", () => {
      const key = th.dataset.sort;
      if (state.sortKey === key) {
        state.sortDir = state.sortDir === "desc" ? "asc" : "desc";
      } else {
        state.sortKey = key;
        state.sortDir = key === "rank" ? "asc" : "desc";
      }
      document.querySelectorAll("thead th.sortable").forEach((h) => h.classList.remove("active-sort"));
      th.classList.add("active-sort");
      renderTable();
    });
  });

  els.btnRefresh.addEventListener("click", triggerRefresh);
  els.btnTheme.addEventListener("click", () => {
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    document.documentElement.setAttribute("data-theme", isDark ? "light" : "dark");
    els.btnTheme.textContent = isDark ? "ダーク" : "ライト";
    const list = getProcessedStocks();
    const sel = list.find((s) => s.ticker === state.selectedTicker);
    if (sel) drawChart(sel);
  });

  loadStocks();
})();
