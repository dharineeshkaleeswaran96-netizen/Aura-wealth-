/* Router: switches between the five pages using the URL hash (#/dashboard, #/sip, ...). */
(() => {
  "use strict";

  const TITLES = {
    dashboard: "Dashboard",
    currency: "Currency Converter",
    inflation: "Inflation Calculator",
    sip: "SIP Calculator",
    investments: "Investment Management",
  };

  function routeFromHash() {
    const route = (location.hash || "").replace(/^#\/?/, "").split("?")[0];
    return TITLES[route] ? route : "dashboard";
  }

  function show(route) {
    document.querySelectorAll("[data-page]").forEach((section) => {
      section.hidden = section.dataset.page !== route;
    });
    document.querySelectorAll("#nav a").forEach((link) => {
      const active = link.dataset.route === route;
      link.classList.toggle("active", active);
      if (active) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    });
    document.getElementById("page-title").textContent = TITLES[route];
    document.title = `${TITLES[route]} · Aura Wealth`;
    const page = window.Pages && window.Pages[route];
    if (page && page.show) page.show();
    window.scrollTo({ top: 0 });
  }

  window.addEventListener("hashchange", () => show(routeFromHash()));
  if (!location.hash) history.replaceState(null, "", "#/dashboard");
  show(routeFromHash());
})();
