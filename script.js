// Ishtaa — shared interactions

/* =====================================================================
   TAX / CHARGE CONFIGURATION — edit these two numbers when your
   accountant confirms the rates. 0.06 = 6%, 0.10 = 10%.
   ===================================================================== */
const TAX_CONFIG = {
  serviceChargeRate: 0.10,
  sstRate: 0.06,
};

// ---------------------------------------------------------------------
// Scroll-reveal
// ---------------------------------------------------------------------
const io = new IntersectionObserver(
  (entries) => {
    for (const e of entries) {
      if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    }
  },
  { threshold: 0.12, rootMargin: "0px 0px -40px 0px" }
);
document.querySelectorAll(".reveal").forEach((el) => io.observe(el));

// ---------------------------------------------------------------------
// Category FAB (menu page)
// ---------------------------------------------------------------------
const fabBtn = document.getElementById("fabBtn");
const fabPanel = document.getElementById("fabPanel");
if (fabBtn && fabPanel) {
  fabBtn.addEventListener("click", () => {
    const open = fabPanel.classList.toggle("open");
    fabBtn.setAttribute("aria-expanded", open);
  });
  fabPanel.addEventListener("click", (e) => {
    if (e.target.closest("a")) { fabPanel.classList.remove("open"); fabBtn.setAttribute("aria-expanded", "false"); }
  });
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".fab") && !e.target.closest(".fab-panel")) {
      fabPanel.classList.remove("open");
      fabBtn.setAttribute("aria-expanded", "false");
    }
  });
}

// ---------------------------------------------------------------------
// Veg / Non-Veg filter toggles (mutually exclusive, Swiggy-style)
// ---------------------------------------------------------------------
const vegToggle = document.getElementById("vegToggle");
const nonvegToggle = document.getElementById("nonvegToggle");
if (vegToggle && nonvegToggle) {
  let mode = null; // null | "veg" | "nonveg"

  function applyDietFilter() {
    // Dish cards: infer diet from indicator
    document.querySelectorAll(".dish").forEach((card) => {
      const isVeg = !!card.querySelector(".veg-ind");
      const hide = (mode === "veg" && !isVeg) || (mode === "nonveg" && isVeg);
      card.style.display = hide ? "none" : "";
    });
    // Beverage tables are vegetarian
    document.querySelectorAll(".bev-wrap").forEach((w) => {
      w.style.display = mode === "nonveg" ? "none" : "";
    });
    // Hide sections left with nothing visible
    document.querySelectorAll(".menu-section").forEach((sec) => {
      const anyVisible = [...sec.querySelectorAll(".dish, .bev-wrap")].some((el) => el.style.display !== "none");
      sec.style.display = anyVisible ? "" : "none";
    });
    // Keep the FAB category list in sync
    document.querySelectorAll(".fab-panel a").forEach((a) => {
      const sec = document.querySelector(a.getAttribute("href"));
      a.style.display = sec && sec.style.display === "none" ? "none" : "";
    });
    // Reflect state on the switches
    vegToggle.classList.toggle("on", mode === "veg");
    nonvegToggle.classList.toggle("on", mode === "nonveg");
    vegToggle.setAttribute("aria-pressed", mode === "veg");
    nonvegToggle.setAttribute("aria-pressed", mode === "nonveg");
  }

  vegToggle.addEventListener("click", () => { mode = mode === "veg" ? null : "veg"; applyDietFilter(); });
  nonvegToggle.addEventListener("click", () => { mode = mode === "nonveg" ? null : "nonveg"; applyDietFilter(); });
}

// ---------------------------------------------------------------------
// Bill estimator
// ---------------------------------------------------------------------
const tray = document.getElementById("tray");
if (tray) {
  const cart = new Map(); // name -> { price, qty }

  const fmt = (n) => "RM " + n.toFixed(2);
  const els = {
    summary: document.getElementById("traySummary"),
    hint: document.getElementById("trayHint"),
    items: document.getElementById("trayItems"),
    subtotal: document.getElementById("tSubtotal"),
    service: document.getElementById("tService"),
    serviceAmt: document.getElementById("tServiceAmt"),
    sst: document.getElementById("tSst"),
    sstAmt: document.getElementById("tSstAmt"),
    total: document.getElementById("tTotal"),
    clear: document.getElementById("tClear"),
    bar: document.getElementById("trayBar"),
  };

  function render() {
    let count = 0, subtotal = 0;
    els.items.innerHTML = "";
    for (const [name, { price, qty }] of cart) {
      count += qty;
      subtotal += price * qty;
      // Built with DOM APIs (not innerHTML) so item names can never inject markup
      const row = document.createElement("div");
      row.className = "t-row";
      const nm = document.createElement("span");
      nm.className = "t-name";
      nm.textContent = `${qty} × ${name}`;
      const amt = document.createElement("span");
      amt.textContent = fmt(price * qty);
      const x = document.createElement("button");
      x.className = "t-x";
      x.textContent = "✕";
      x.setAttribute("aria-label", `Remove ${name}`);
      x.dataset.remove = name;
      row.append(nm, amt, x);
      els.items.appendChild(row);
    }
    const svc = els.service.checked ? subtotal * TAX_CONFIG.serviceChargeRate : 0;
    const sst = els.sst.checked ? (subtotal + svc) * TAX_CONFIG.sstRate : 0;
    els.subtotal.textContent = fmt(subtotal);
    els.serviceAmt.textContent = fmt(svc);
    els.sstAmt.textContent = fmt(sst);
    els.total.textContent = fmt(subtotal + svc + sst);
    els.summary.textContent = `${count} item${count === 1 ? "" : "s"} · ${fmt(subtotal + svc + sst)}`;
    tray.classList.toggle("visible", count > 0);
    if (count === 0) tray.classList.remove("open");
    // sync steppers
    document.querySelectorAll(".stepper").forEach((s) => {
      const q = cart.get(s.dataset.item)?.qty || 0;
      s.dataset.qty = q;
      s.querySelector(".qty").textContent = q;
    });
  }

  function add(name, price, delta) {
    const cur = cart.get(name) || { price, qty: 0 };
    cur.qty += delta;
    if (cur.qty <= 0) cart.delete(name); else cart.set(name, cur);
    render();
  }

  document.addEventListener("click", (e) => {
    const stepBtn = e.target.closest(".stepper button");
    if (stepBtn) {
      const s = stepBtn.closest(".stepper");
      add(s.dataset.item, parseFloat(s.dataset.price), stepBtn.classList.contains("plus") ? 1 : -1);
      return;
    }
    const mini = e.target.closest(".mini-add");
    if (mini) { add(mini.dataset.item, parseFloat(mini.dataset.price), 1); return; }
    const rm = e.target.closest("[data-remove]");
    if (rm) { const n = rm.dataset.remove; const cur = cart.get(n); if (cur) { cart.delete(n); render(); } }
  });

  els.bar.addEventListener("click", () => {
    const open = tray.classList.toggle("open");
    els.bar.setAttribute("aria-expanded", open);
    els.hint.textContent = open ? "Hide ▾" : "View estimate ▴";
  });
  els.service.addEventListener("change", render);
  els.sst.addEventListener("change", render);
  els.clear.addEventListener("click", () => { cart.clear(); render(); });
}

// ---------------------------------------------------------------------
// Cursor spotlight on glass cards (hover devices only)
// ---------------------------------------------------------------------
if (window.matchMedia("(hover: hover)").matches) {
  document.querySelectorAll(".glass-hover").forEach((card) => {
    card.addEventListener("pointermove", (e) => {
      const r = card.getBoundingClientRect();
      card.style.setProperty("--mx", e.clientX - r.left + "px");
      card.style.setProperty("--my", e.clientY - r.top + "px");
    });
  });
}

// ---------------------------------------------------------------------
// Accessible names for menu controls and dietary indicators
// ---------------------------------------------------------------------
document.querySelectorAll(".stepper").forEach((s) => {
  const item = s.dataset.item;
  s.querySelector(".plus")?.setAttribute("aria-label", `Add ${item}`);
  s.querySelector(".minus")?.setAttribute("aria-label", `Remove ${item}`);
});
document.querySelectorAll(".mini-add").forEach((b) => {
  b.setAttribute("aria-label", `Add ${b.dataset.item}`);
});
document.querySelectorAll(".veg-ind").forEach((el) => {
  el.setAttribute("role", "img");
  el.setAttribute("aria-label", "Vegetarian");
});
document.querySelectorAll(".nonveg-ind").forEach((el) => {
  el.setAttribute("role", "img");
  el.setAttribute("aria-label", el.title || "Non-vegetarian");
});
