/* Currency Converter page */
(() => {
  "use strict";
  const { $, esc, fmtCurrency, api, toast, showErrors } = window.Aura;
  let currencies = [];
  let names = {};
  let ready = false;

  const SOURCE_TEXT = {
    live: "Live rates (European Central Bank via Frankfurter)",
    mixed: "Live rates where available, sample rates for the rest",
    sample: "Sample rates (offline)",
  };

  function fillSelect(select, value) {
    select.innerHTML = currencies
      .map((c) => `<option value="${esc(c.code)}">${esc(c.code)} · ${esc(c.name)}</option>`).join("");
    select.value = value;
  }

  async function loadRates(base) {
    const data = await api(`/api/fx/rates?base=${encodeURIComponent(base)}`);
    $("cur-rates-title").textContent = `1 ${base} equals`;
    $("cur-rates-body").innerHTML = Object.entries(data.rates).map(([code, rate]) => `
      <tr>
        <td>${esc(code)}</td>
        <td>${esc(names[code] || "")}</td>
        <td class="num">${Number(rate).toLocaleString("en-US", { maximumFractionDigits: 6 })}</td>
      </tr>`).join("");
  }

  async function convert() {
    const params = new URLSearchParams({
      amount: $("cur-amount").value,
      from: $("cur-from").value,
      to: $("cur-to").value,
    });
    try {
      const d = await api(`/api/fx/convert?${params}`);
      showErrors($("cur-form"), {});
      $("cur-result").textContent = fmtCurrency(d.converted, d.to);
      $("cur-rate-line").textContent =
        `1 ${d.from} = ${Number(d.rate).toLocaleString("en-US", { maximumFractionDigits: 6 })} ${d.to}`;
      $("cur-source").textContent = `${SOURCE_TEXT[d.source] || d.source} · ${d.as_of}`;
      await loadRates(d.from);
    } catch (err) {
      showErrors($("cur-form"), err.details || {});
      toast(err.message, true);
    }
  }

  async function init() {
    if (ready) return;
    const data = await api("/api/fx/currencies");
    currencies = data.currencies;
    names = Object.fromEntries(currencies.map((c) => [c.code, c.name]));
    fillSelect($("cur-from"), "INR");
    fillSelect($("cur-to"), "USD");
    ready = true;
    await convert();
  }

  $("cur-form").addEventListener("submit", (e) => { e.preventDefault(); convert(); });
  $("cur-from").addEventListener("change", convert);
  $("cur-to").addEventListener("change", convert);
  $("cur-swap").addEventListener("click", () => {
    const from = $("cur-from").value;
    $("cur-from").value = $("cur-to").value;
    $("cur-to").value = from;
    convert();
  });

  window.Pages = window.Pages || {};
  window.Pages.currency = { show: () => init().catch((e) => toast(e.message, true)) };
})();
