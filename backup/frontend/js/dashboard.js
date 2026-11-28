(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
  const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));

  const FIELD_IDS = {
    name: "input-name", category: "input-category",
    revenue: "input-revenue", expenses: "input-expenses", operating: "input-operating",
  };
  const STEP_ICON = { completed: "check_circle", active: "schedule", planned: "lock" };
  const STEP_FOOT = {
    completed: { icon: "done", prefix: "Completed " },
    active: { icon: "trending_up", prefix: "Target: " },
    planned: { icon: "event", prefix: "Scheduled " },
  };

  let toastTimer = null;

  // ---------- helpers ----------
  async function api(path, options = {}) {
    const response = await fetch(path, {
      ...options,
      headers: { "Content-Type": "application/json", Accept: "application/json" },
    });
    let body = null;
    try { body = await response.json(); } catch (_) { body = null; }
    if (!response.ok) {
      const error = new Error((body && body.error) || `Request failed (${response.status})`);
      error.details = body && body.errors;
      throw error;
    }
    return body;
  }

  function toast(message, isError = false) {
    const el = $("toast");
    el.textContent = message;
    el.classList.toggle("error", isError);
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 3500);
  }

  function setNote(id, icon, text) {
    $(id).innerHTML = `<span class="material-symbols-outlined">${esc(icon)}</span><span>${esc(text)}</span>`;
  }

  function setFieldErrors(errors = {}) {
    document.querySelectorAll(".field-error").forEach((el) => { el.textContent = ""; });
    document.querySelectorAll(".input").forEach((el) => el.classList.remove("invalid"));
    Object.entries(errors).forEach(([key, message]) => {
      const err = $("err-" + key);
      if (err) err.textContent = message;
      const input = $(FIELD_IDS[key]);
      if (input) input.classList.add("invalid");
    });
  }

  // ---------- renderers ----------
  function renderHeader(profile) {
    $("display-business-name").textContent = profile.name;
    $("display-id").textContent = `ID: ${profile.id}`;
    $("display-status").textContent = profile.status;
    $("display-category").textContent = profile.category;
  }

  function renderForm(profile, categories) {
    const select = $("input-category");
    if (select.options.length !== categories.length) {
      select.innerHTML = categories.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("");
    }
    $("input-name").value = profile.name;
    select.value = profile.category;
    $("input-revenue").value = profile.monthly_revenue;
    $("input-expenses").value = profile.monthly_expenses;
    $("input-operating").value = profile.operating_costs;
  }

  function renderMetrics(data) {
    const m = data.metrics;
    const c = data.cards;

    $("metric-revenue").textContent = usd.format(m.revenue);
    const change = data.revenue_change;
    const changeIcon = change === null ? "remove" : change >= 0 ? "arrow_upward" : "arrow_downward";
    setNote("metric-revenue-note", changeIcon, c.revenue_note);

    $("metric-expenses").textContent = usd.format(m.total_expenses);
    setNote("metric-expenses-note", "remove", c.expenses_note);

    const profit = $("metric-profit");
    profit.textContent = usd.format(m.net_profit);
    profit.classList.toggle("negative", m.net_profit < 0);
    profit.classList.toggle("positive", m.net_profit >= 0);
    setNote("metric-profit-note", m.net_profit >= 0 ? "arrow_upward" : "arrow_downward", c.profit_note);

    $("metric-margin").textContent = `${m.profit_margin.toFixed(1)}%`;
    setNote("metric-margin-note", "verified", c.margin_note);
  }

  function renderChart(history) {
    const max = Math.max(1, ...history.flatMap((h) => [h.revenue, h.expenses]));
    const pct = (value) => ((value / max) * 100).toFixed(1);
    $("chart").innerHTML = history.map((h) => `
      <div class="bar-col">
        <div class="bars">
          <div class="bar rev${h.current ? " current" : ""}" style="height:${pct(h.revenue)}%"
               title="Revenue ${esc(usd.format(h.revenue))}"></div>
          <div class="bar exp${h.current ? " current" : ""}" style="height:${pct(h.expenses)}%"
               title="Expenses ${esc(usd.format(h.expenses))}"></div>
        </div>
        <span class="bar-label">${esc(h.label)}</span>
      </div>`).join("");
  }

  function renderBreakEven(data) {
    $("breakeven-amount").textContent = usd.format(data.metrics.break_even);
    $("breakeven-note").textContent = data.cards.breakeven_note;
  }

  function renderSuggestions(list) {
    const box = $("suggestions");
    if (!list.length) {
      box.innerHTML = `<div class="card empty">No urgent recommendations right now. Your figures look healthy.</div>`;
      return;
    }
    box.innerHTML = list.map((s) => `
      <article class="card suggestion">
        <div class="suggestion-head">
          <span class="chip">${esc(s.tag)}</span>
          <span class="material-symbols-outlined">${esc(s.icon)}</span>
        </div>
        <h4>${esc(s.title)}</h4>
        <p>${esc(s.body)}</p>
        <div class="suggestion-foot">
          <span>Est. Impact: ${esc(s.impact)}</span>
          <button class="link-btn" type="button" data-id="${esc(s.id)}" data-action="${esc(s.action)}">
            ${esc(s.action)} <span class="material-symbols-outlined">arrow_forward</span>
          </button>
        </div>
      </article>`).join("");
  }

  function renderRoadmap(roadmap) {
    $("roadmap-progress").textContent = roadmap.progress_label;
    $("roadmap").innerHTML = roadmap.steps.map((step) => {
      const foot = STEP_FOOT[step.status] || STEP_FOOT.planned;
      const phase = `Phase ${step.phase}${step.status === "active" ? " (Active)" : ""}`;
      return `
        <div class="step ${esc(step.status)}">
          <div>
            <div class="step-head">
              <span class="chip">${esc(phase)}</span>
              <span class="material-symbols-outlined">${STEP_ICON[step.status] || "lock"}</span>
            </div>
            <h4>${esc(step.title)}</h4>
            <p>${esc(step.description)}</p>
          </div>
          <div class="step-foot">
            <span class="material-symbols-outlined">${foot.icon}</span>
            <span>${esc(foot.prefix + step.date)}</span>
          </div>
        </div>`;
    }).join("");
  }

  function render(data) {
    renderHeader(data.profile);
    renderForm(data.profile, data.categories);
    renderMetrics(data);
    renderChart(data.history);
    renderBreakEven(data);
    renderSuggestions(data.suggestions);
    renderRoadmap(data.roadmap);
  }

  // ---------- events ----------
  $("advisor-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = $("btn-run");
    const original = button.innerHTML;
    const payload = {
      name: $("input-name").value.trim(),
      category: $("input-category").value,
      revenue: $("input-revenue").value,
      expenses: $("input-expenses").value,
      operating: $("input-operating").value,
    };

    button.disabled = true;
    button.innerHTML = `<span class="material-symbols-outlined spin">progress_activity</span>Running diagnostic…`;
    try {
      const data = await api("/api/diagnostic", { method: "POST", body: JSON.stringify(payload) });
      setFieldErrors({});
      render(data);
      toast("Diagnostic complete. Figures saved.");
    } catch (err) {
      setFieldErrors(err.details || {});
      toast(err.message, true);
    } finally {
      button.disabled = false;
      button.innerHTML = original;
    }
  });

  $("btn-update").addEventListener("click", () => {
    $("advisor-form").scrollIntoView({ behavior: "smooth", block: "start" });
    setTimeout(() => $("input-name").focus({ preventScroll: true }), 400);
  });

  $("btn-notifications").addEventListener("click", () => toast("No new notifications."));

  $("suggestions").addEventListener("click", (event) => {
    const button = event.target.closest("button[data-id]");
    if (!button) return;
    toast(`${button.dataset.action} is a preview. The full workflow arrives in a later release.`);
  });

  async function load() {
    try {
      render(await api("/api/dashboard"));
    } catch (err) {
      toast(`Could not load dashboard: ${err.message}`, true);
    }
  }

  window.Pages = window.Pages || {};
  window.Pages.dashboard = { show: load };
})();
