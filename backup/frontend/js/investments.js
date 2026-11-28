/* Investment Management page */
(() => {
  "use strict";
  const { $, esc, fmt, fmt2, api, toast, showErrors } = window.Aura;

  function renderSummary(d) {
    $("inv-invested").textContent = fmt(d.totals.invested);
    $("inv-value").textContent = fmt(d.totals.value);
    const gain = $("inv-gain");
    gain.textContent = fmt(d.totals.gain);
    gain.classList.toggle("pos", d.totals.gain >= 0);
    gain.classList.toggle("neg", d.totals.gain < 0);
    $("inv-gain-pct").textContent = `${d.totals.gain_pct.toFixed(2)}% overall`;
    $("inv-types-count").textContent = d.allocation.length;
  }

  function renderAllocation(d) {
    if (!d.allocation.length) {
      $("inv-allocation").innerHTML = `<p class="empty">No holdings yet.</p>`;
      return;
    }
    $("inv-allocation").innerHTML = d.allocation.map((a) => `
      <div class="alloc-row">
        <span>${esc(a.type)}</span>
        <div class="alloc-bar"><span style="width:${a.share_pct}%"></span></div>
        <span class="num">${a.share_pct.toFixed(1)}%</span>
      </div>`).join("");
  }

  function renderHoldings(d) {
    const body = $("inv-body");
    if (!d.holdings.length) {
      body.innerHTML = `<tr><td colspan="8" class="empty">No holdings yet. Add one above.</td></tr>`;
      return;
    }
    body.innerHTML = d.holdings.map((h) => `
      <tr>
        <td><strong>${esc(h.name)}</strong>${h.symbol ? `<div class="muted-text">${esc(h.symbol)}</div>` : ""}</td>
        <td>${esc(h.asset_type)}</td>
        <td class="num">${Number(h.units).toLocaleString("en-IN", { maximumFractionDigits: 4 })}</td>
        <td class="num">${fmt2(h.avg_cost)}</td>
        <td class="num">
          <input class="input price-input" type="number" min="0" step="any"
                 value="${h.current_price}" data-price-for="${esc(h.id)}" aria-label="Current price for ${esc(h.name)}" />
        </td>
        <td class="num">${fmt(h.value)}</td>
        <td class="num ${h.gain >= 0 ? "pos" : "neg"}">${fmt(h.gain)}<div>${h.gain_pct.toFixed(2)}%</div></td>
        <td class="num actions">
          <button class="btn ghost small" type="button" data-action="save" data-id="${esc(h.id)}">Save price</button>
          <button class="btn danger small" type="button" data-action="delete" data-id="${esc(h.id)}">Delete</button>
        </td>
      </tr>`).join("");
  }

  function render(d) {
    renderSummary(d);
    renderAllocation(d);
    renderHoldings(d);
  }

  async function load() {
    try {
      render(await api("/api/investments"));
    } catch (err) {
      toast(err.message, true);
    }
  }

  function fillAssetTypes(types) {
    const select = $("inv-type");
    if (select.options.length) return;
    select.innerHTML = types.map((t) => `<option value="${esc(t)}">${esc(t)}</option>`).join("");
  }

  $("inv-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = $("inv-form");
    const payload = Object.fromEntries(new FormData(form).entries());
    const button = $("inv-submit");
    button.disabled = true;
    try {
      const d = await api("/api/investments", { method: "POST", body: JSON.stringify(payload) });
      showErrors(form, {});
      form.reset();
      fillAssetTypes(d.asset_types);
      render(d);
      toast("Holding added.");
    } catch (err) {
      showErrors(form, err.details || {});
      toast(err.message, true);
    } finally {
      button.disabled = false;
    }
  });

  $("inv-body").addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    const id = button.dataset.id;
    try {
      if (button.dataset.action === "save") {
        const input = $("inv-body").querySelector(`[data-price-for="${id}"]`);
        const d = await api(`/api/investments/${id}/price`, {
          method: "PATCH",
          body: JSON.stringify({ current_price: input.value }),
        });
        render(d);
        toast("Price updated.");
      } else if (button.dataset.action === "delete") {
        if (!window.confirm("Delete this holding?")) return;
        render(await api(`/api/investments/${id}`, { method: "DELETE" }));
        toast("Holding deleted.");
      }
    } catch (err) {
      toast(err.message, true);
    }
  });

  window.Pages = window.Pages || {};
  window.Pages.investments = {
    show: async () => {
      await load();
      try {
        fillAssetTypes((await api("/api/investments")).asset_types);
      } catch (_) { /* already reported by load() */ }
    },
  };
})();
