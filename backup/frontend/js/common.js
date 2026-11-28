/* Shared helpers for the calculator and investment pages. */
(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
  const inr0 = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });
  const inr2 = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const fmt = (value) => inr0.format(value);
  const fmt2 = (value) => inr2.format(value);
  const fmtCurrency = (value, code, digits = 2) =>
    new Intl.NumberFormat("en-US", { style: "currency", currency: code, maximumFractionDigits: digits }).format(value);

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

  let toastTimer = null;
  function toast(message, isError = false) {
    const el = $("toast");
    el.textContent = message;
    el.classList.toggle("error", isError);
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 3500);
  }

  function showErrors(form, errors = {}) {
    form.querySelectorAll("[data-error-for]").forEach((el) => { el.textContent = ""; });
    form.querySelectorAll(".input").forEach((el) => el.classList.remove("invalid"));
    Object.entries(errors).forEach(([key, message]) => {
      const span = form.querySelector(`[data-error-for="${key}"]`);
      if (span) span.textContent = message;
      const input = form.querySelector(`[name="${key}"]`);
      if (input) input.classList.add("invalid");
    });
  }

  window.Aura = { $, esc, fmt, fmt2, fmtCurrency, api, toast, showErrors };
})();
