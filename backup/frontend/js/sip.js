/* SIP Calculator page */
(() => {
  "use strict";
  const { $, esc, fmt, api, toast, showErrors } = window.Aura;

  function renderChart(schedule) {
    const max = Math.max(1, ...schedule.map((r) => r.value));
    const pct = (v) => ((v / max) * 100).toFixed(1);
    $("sip-chart").innerHTML = schedule.map((r) => {
      const label = r.year === 1 || r.year % 5 === 0 ? `Y${r.year}` : "";
      return `
        <div class="bar-col">
          <div class="bars">
            <div class="bar rev" style="height:${pct(r.value)}%" title="Value ${esc(fmt(r.value))}"></div>
            <div class="bar exp" style="height:${pct(r.invested)}%" title="Invested ${esc(fmt(r.invested))}"></div>
          </div>
          <span class="bar-label">${label}</span>
        </div>`;
    }).join("");
  }

  function render(d) {
    $("sip-invested").textContent = fmt(d.invested);
    $("sip-value").textContent = fmt(d.value);
    $("sip-gains").textContent = fmt(d.gains);
    $("sip-return-pct").textContent = `${d.return_pct.toFixed(1)}% total return`;
    $("sip-summary").textContent =
      `${fmt(d.monthly)} a month for ${d.years} year${d.years > 1 ? "s" : ""} at ${d.return_rate}% a year` +
      (d.step_up ? `, increasing ${d.step_up}% each year` : "") + ".";
    $("sip-body").innerHTML = d.schedule.map((r) => `
      <tr>
        <td>${r.year}</td>
        <td class="num">${fmt(r.invested)}</td>
        <td class="num">${fmt(r.value)}</td>
        <td class="num pos">${fmt(r.gains)}</td>
      </tr>`).join("");
    renderChart(d.schedule);
  }

  async function calculate() {
    const button = $("sip-submit");
    const payload = {
      monthly: $("sip-monthly").value,
      return_rate: $("sip-return").value,
      years: $("sip-years").value,
      step_up: $("sip-stepup").value,
    };
    button.disabled = true;
    try {
      const data = await api("/api/calc/sip", { method: "POST", body: JSON.stringify(payload) });
      showErrors($("sip-form"), {});
      render(data);
    } catch (err) {
      showErrors($("sip-form"), err.details || {});
      toast(err.message, true);
    } finally {
      button.disabled = false;
    }
  }

  $("sip-form").addEventListener("submit", (event) => {
    event.preventDefault();
    calculate();
  });

  window.Pages = window.Pages || {};
  window.Pages.sip = { show: () => calculate().catch((e) => toast(e.message, true)) };
})();
