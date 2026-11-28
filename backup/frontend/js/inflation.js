/* Inflation Calculator page */
(() => {
  "use strict";
  const { $, esc, fmt, api, toast, showErrors } = window.Aura;
  let countries = null;

  async function loadCountries() {
    if (countries) return;
    const data = await api("/api/calc/inflation-rates");
    countries = data.countries;
    $("inf-country").innerHTML = Object.entries(countries)
      .map(([code, c]) => `<option value="${esc(code)}">${esc(c.name)} (${c.rate}%)</option>`).join("");
    $("inf-country").value = "IN";
    syncPlaceholder();
    $("inf-source").textContent = data.as_of;
  }

  function syncPlaceholder() {
    const code = $("inf-country").value;
    const rate = countries && countries[code] ? countries[code].rate : "";
    $("inf-rate").placeholder = rate === "" ? "" : `${rate} (country default)`;
  }

  function render(d) {
    $("inf-cost").textContent = fmt(d.future_cost);
    $("inf-power").textContent = fmt(d.purchasing_power);
    $("inf-lost").textContent = `${d.value_lost_pct.toFixed(1)}%`;
    $("inf-rate-used").textContent = `${d.rate_used}% per year · ${d.rate_source}`;
    $("inf-body").innerHTML = d.schedule.map((row) => `
      <tr>
        <td>${row.year}</td>
        <td class="num">${fmt(row.cost)}</td>
        <td class="num">${fmt(row.purchasing_power)}</td>
        <td class="num">${row.value_lost_pct.toFixed(1)}%</td>
      </tr>`).join("");
  }

  async function calculate() {
    const button = $("inf-submit");
    const payload = {
      amount: $("inf-amount").value,
      years: $("inf-years").value,
      country: $("inf-country").value,
      rate: $("inf-rate").value,
    };
    button.disabled = true;
    try {
      const data = await api("/api/calc/inflation", { method: "POST", body: JSON.stringify(payload) });
      showErrors($("inf-form"), {});
      render(data);
    } catch (err) {
      showErrors($("inf-form"), err.details || {});
      toast(err.message, true);
    } finally {
      button.disabled = false;
    }
  }

  $("inf-form").addEventListener("submit", (event) => {
    event.preventDefault();
    calculate();
  });

  $("inf-country").addEventListener("change", syncPlaceholder);

  window.Pages = window.Pages || {};
  window.Pages.inflation = {
    show: () => loadCountries().then(calculate).catch((e) => toast(e.message, true)),
  };
})();
