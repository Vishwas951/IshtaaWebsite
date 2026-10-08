// Ishtaa — shared interactions
// Apply web fonts without blocking first paint (the <link> is media="print")
var _gf = document.getElementById("gfont"); if (_gf) _gf.media = "all";


/* =====================================================================
   TAX / CHARGE CONFIGURATION — edit these two numbers when your
   accountant confirms the rates. 0.06 = 6%, 0.10 = 10%.
   ===================================================================== */
const TAX_CONFIG = {
  serviceChargeRate: 0.10,
  sstRate: 0.06,
};

// ---------------------------------------------------------------------
// UI strings per language (page language comes from <html lang>)
// ---------------------------------------------------------------------
const L10N = {
  "zh-CN": { item: "项", items: "项", view: "查看账单 ▴", hide: "收起 ▾", add: "添加", remove: "移除", zoom: "查看大图", close: "关闭图片" },
  "ja":    { item: "品", items: "品", view: "会計を見る ▴", hide: "閉じる ▾", add: "追加", remove: "削除", zoom: "写真を拡大", close: "写真を閉じる" },
  "ko":    { item: "개", items: "개", view: "예상 금액 보기 ▴", hide: "접기 ▾", add: "추가", remove: "삭제", zoom: "사진 크게 보기", close: "사진 닫기" },
}[document.documentElement.lang] || { item: "item", items: "items", view: "View estimate ▴", hide: "Hide ▾", add: "Add", remove: "Remove", zoom: "View photo", close: "Close photo" };

// ---------------------------------------------------------------------
// Language switcher dropdown
// ---------------------------------------------------------------------
const langBtn = document.getElementById("langBtn");
const langMenu = document.getElementById("langMenu");
if (langBtn && langMenu) {
  langBtn.addEventListener("click", () => {
    const open = langMenu.hidden;
    langMenu.hidden = !open;
    langBtn.setAttribute("aria-expanded", open);
  });
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".lang")) { langMenu.hidden = true; langBtn.setAttribute("aria-expanded", "false"); }
  });
}

// ---------------------------------------------------------------------
// Scroll-reveal
// ---------------------------------------------------------------------
// The head script hides .reveal content optimistically; we only keep it
// hidden if the observer actually starts. Any failure here reveals
// everything rather than leaving the page blank.
try {
  const io = new IntersectionObserver(
    (entries) => {
      for (const e of entries) {
        if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
      }
    },
    { threshold: 0.12, rootMargin: "0px 0px -40px 0px" }
  );
  document.querySelectorAll(".reveal").forEach((el) => io.observe(el));
  // Constructing an observer is not proof it fires — some environments
  // accept one and never deliver entries. Probe with an element that is
  // always intersecting; if nothing arrives, show everything.
  let probeTimer;
  const probe = new IntersectionObserver((entries, obs) => {
    window.__revealReady = true;
    clearTimeout(probeTimer);
    obs.disconnect();
  });
  probe.observe(document.body);
  probeTimer = setTimeout(() => {
    probe.disconnect();
    document.documentElement.classList.remove("js-reveal");
  }, 1200);
} catch (err) {
  document.documentElement.classList.remove("js-reveal");
}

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
// Menu filters: veg/non-veg toggles + text search, combined
// ---------------------------------------------------------------------
const vegToggle = document.getElementById("vegToggle");
const nonvegToggle = document.getElementById("nonvegToggle");
const menuSearch = document.getElementById("menuSearch");
if (vegToggle && nonvegToggle) {
  let mode = null; // null | "veg" | "nonveg"
  let query = "";

  // Every typed word must appear somewhere in the text, any order —
  // "chicken lemak" and "nasi chicken" both find Nasi Lemak with Chicken
  function textMatches(text) {
    const t = text.toLowerCase();
    return query.split(/\s+/).filter(Boolean).every((tok) => t.includes(tok));
  }

  function applyMenuFilters() {
    let matchesWithoutDiet = 0;
    // Dish cards: diet from indicator, text from full card content
    document.querySelectorAll(".dish").forEach((card) => {
      const isVeg = !!card.querySelector(".veg-ind");
      const dietOk = !((mode === "veg" && !isVeg) || (mode === "nonveg" && isVeg));
      const textOk = !query || textMatches(card.textContent + " " + (card.dataset.en || ""));
      if (textOk) matchesWithoutDiet++;
      card.style.display = dietOk && textOk ? "" : "none";
    });
    // Hide drink groups whose cards are all filtered out
    document.querySelectorAll(".sub-group").forEach((g) => {
      const any = [...g.querySelectorAll(".dish")].some((d) => d.style.display !== "none");
      g.style.display = any ? "" : "none";
    });
    // Hide sections left with nothing visible
    document.querySelectorAll(".menu-section").forEach((sec) => {
      const anyVisible = [...sec.querySelectorAll(".dish")].some((el) => el.style.display !== "none");
      sec.style.display = anyVisible ? "" : "none";
    });
    // Keep the FAB category list in sync
    document.querySelectorAll(".fab-panel a").forEach((a) => {
      const sec = document.querySelector(a.getAttribute("href"));
      a.style.display = sec && sec.style.display === "none" ? "none" : "";
    });
    // Empty state
    const anySection = [...document.querySelectorAll(".menu-section")].some((s) => s.style.display !== "none");
    const noRes = document.getElementById("noResults");
    if (noRes) noRes.hidden = anySection;
    // Blame the dietary filter only when clearing it will actually help.
    const dietHidesMatches = !anySection && !!mode && matchesWithoutDiet > 0;
    [
      ["noResultsGeneral", dietHidesMatches],
      ["noResultsVeg", !dietHidesMatches || mode !== "veg"],
      ["noResultsNonveg", !dietHidesMatches || mode !== "nonveg"],
      ["clearDietFilter", !dietHidesMatches],
    ].forEach(([id, hidden]) => {
      const el = document.getElementById(id);
      if (el) el.hidden = hidden; // Tolerate an older cached HTML page.
    });
    // Reflect state on the switches
    vegToggle.classList.toggle("on", mode === "veg");
    nonvegToggle.classList.toggle("on", mode === "nonveg");
    vegToggle.setAttribute("aria-pressed", mode === "veg");
    nonvegToggle.setAttribute("aria-pressed", mode === "nonveg");
  }

  vegToggle.addEventListener("click", () => { mode = mode === "veg" ? null : "veg"; applyMenuFilters(); refreshSuggestions(); });
  nonvegToggle.addEventListener("click", () => { mode = mode === "nonveg" ? null : "nonveg"; applyMenuFilters(); refreshSuggestions(); });
  document.getElementById("clearDietFilter")?.addEventListener("click", () => {
    mode = null;
    applyMenuFilters();
    refreshSuggestions();
    menuSearch.focus();
  });

  // Keep an open suggestion list honest when the dietary filter changes
  function refreshSuggestions() {
    if (suggestBox && !suggestBox.hidden) renderSuggestions();
  }

  // Live suggestions (Spotlight-style) under the search field
  const suggestBox = document.getElementById("searchSuggest");
  const searchIndex = [
    ...[...document.querySelectorAll(".dish")].map((d) => ({
      name: d.querySelector("h3").textContent,
      // Same text the card filter searches, so "carrot" finds the juice both ways
      search: d.textContent + " " + (d.dataset.en || ""),
      veg: !!d.querySelector(".veg-ind"),
      el: d,
    })),
  ];
  // Suggestions must obey the same dietary filter as the cards, or we offer
  // dishes that cannot be shown once selected.
  function dietMatches(item) {
    if (mode === "veg") return item.veg;
    if (mode === "nonveg") return !item.veg;
    return true;
  }
  let activeIdx = -1;

  function pickSuggestion(item) {
    menuSearch.value = item.name;
    query = item.name.toLowerCase();
    applyMenuFilters();
    hideSuggestions();
    menuSearch.focus({ preventScroll: true });
    item.el.scrollIntoView({ block: "center" });
  }

  function hideSuggestions() {
    if (!suggestBox) return;
    suggestBox.hidden = true;
    activeIdx = -1;
    menuSearch.setAttribute("aria-expanded", "false");
  }

  function renderSuggestions() {
    if (!suggestBox) return;
    if (!query) { hideSuggestions(); return; }
    const matches = searchIndex.filter((it) => dietMatches(it) && textMatches(it.search)).slice(0, 7);
    suggestBox.textContent = "";
    activeIdx = -1;
    if (!matches.length) { hideSuggestions(); return; }
    matches.forEach((it) => {
      const b = document.createElement("button");
      b.type = "button";
      const n = document.createElement("span");
      n.textContent = it.name;
      b.appendChild(n);
      // Read the price now, not at page load: a drink's switch may have changed
      // it. Name the chosen version so "RM 7.00" is not mistaken for the hot one.
      const price = it.el.querySelector(".price")?.textContent;
      if (price) {
        const p = document.createElement("span");
        p.className = "s-price";
        const version = it.el.querySelector(".variant-switch input:checked + span")?.textContent;
        p.textContent = version ? `${price} · ${version}` : price;
        b.appendChild(p);
      }
      // Retain input focus for a pointer pick, but activate through click so
      // touch, Enter/Space and assistive-technology activation also work.
      b.addEventListener("mousedown", (ev) => ev.preventDefault());
      b.addEventListener("click", () => pickSuggestion(it));
      suggestBox.appendChild(b);
    });
    suggestBox.hidden = false;
    menuSearch.setAttribute("aria-expanded", "true");
  }

  menuSearch?.addEventListener("input", () => {
    query = menuSearch.value.trim().toLowerCase();
    applyMenuFilters();
    renderSuggestions();
  });
  menuSearch?.addEventListener("keydown", (e) => {
    const btns = suggestBox ? [...suggestBox.querySelectorAll("button")] : [];
    if (e.key === "Escape") { hideSuggestions(); return; }
    if (!btns.length || suggestBox.hidden) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      activeIdx = activeIdx < 0
        ? (e.key === "ArrowDown" ? 0 : btns.length - 1)
        : (activeIdx + (e.key === "ArrowDown" ? 1 : -1) + btns.length) % btns.length;
      btns.forEach((b, i) => b.classList.toggle("active", i === activeIdx));
    } else if (e.key === "Enter" && activeIdx >= 0) {
      e.preventDefault();
      btns[activeIdx].click();
    }
  });
  const searchWrap = menuSearch?.closest(".menu-search-wrap");
  searchWrap?.addEventListener("focusout", (e) => {
    if (!searchWrap.contains(e.relatedTarget)) hideSuggestions();
  });
  searchWrap?.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && suggestBox && !suggestBox.hidden) {
      hideSuggestions();
      menuSearch.focus();
      e.stopPropagation();
    }
  });
  document.addEventListener("click", (e) => {
    if (searchWrap && !searchWrap.contains(e.target)) hideSuggestions();
  });

  document.getElementById("searchClear")?.addEventListener("click", () => {
    menuSearch.value = "";
    query = "";
    applyMenuFilters();
    hideSuggestions();
    menuSearch.focus();
  });
}

// ---------------------------------------------------------------------
// Bill estimator
// ---------------------------------------------------------------------
const tray = document.getElementById("tray");
// A disclosure, not a modal: leave the page available and collapse when
// keyboard focus returns to it. Floating controls must not sit under it.
function setEstimateOpen(open) {
  if (!tray) return;
  tray.classList.toggle("open", open);
  document.getElementById("trayBar").setAttribute("aria-expanded", open);
  document.getElementById("trayHint").textContent = open ? L10N.hide : L10N.view;
  if (open && fabPanel) {
    fabPanel.classList.remove("open");
    fabBtn?.setAttribute("aria-expanded", "false");
  }
  [fabBtn, document.querySelector(".filter-bar")].forEach((el) => {
    if (el) el.inert = open;
  });
}
if (tray) {
  const cart = new Map(); // name -> { price, qty, note }
  let lastAddTrigger = null;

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
    takeaway: document.getElementById("tTakeaway"),
    takeawayAmt: document.getElementById("tTakeawayAmt"),
    total: document.getElementById("tTotal"),
    clear: document.getElementById("tClear"),
    bar: document.getElementById("trayBar"),
  };

  function render() {
    const focusWasInTray = tray.contains(document.activeElement);
    const removeIndex = [...els.items.querySelectorAll("[data-remove]")].indexOf(document.activeElement);
    let count = 0, subtotal = 0;
    els.items.innerHTML = "";
    for (const [name, { price, qty, note }] of cart) {
      count += qty;
      subtotal += price * qty;
      // Built with DOM APIs (not innerHTML) so item names can never inject markup
      const row = document.createElement("div");
      row.className = "t-row";
      const nm = document.createElement("span");
      nm.className = "t-name";
      nm.textContent = `${qty} × ${name}`;
      if (note) {
        const n = document.createElement("small");
        n.className = "t-note";
        n.textContent = note;
        nm.append(n);
      }
      const amt = document.createElement("span");
      amt.textContent = fmt(price * qty);
      const x = document.createElement("button");
      x.className = "t-x";
      x.textContent = "✕";
      x.setAttribute("aria-label", `${L10N.remove} ${name}`);
      x.dataset.remove = name;
      row.append(nm, amt, x);
      els.items.appendChild(row);
    }
    const svc = els.service.checked ? subtotal * TAX_CONFIG.serviceChargeRate : 0;
    const sst = els.sst.checked ? (subtotal + svc) * TAX_CONFIG.sstRate : 0;
    // Owner-confirmed flat fee per nonempty takeaway bill, not per dish.
    // Optional access also supports older HTML cached without this control.
    const takeaway = count > 0 && els.takeaway?.checked ? 2 : 0;
    const total = subtotal + svc + sst + takeaway;
    els.subtotal.textContent = fmt(subtotal);
    els.serviceAmt.textContent = fmt(svc);
    els.sstAmt.textContent = fmt(sst);
    if (els.takeawayAmt) els.takeawayAmt.textContent = fmt(takeaway);
    els.total.textContent = fmt(total);
    els.summary.textContent = `${count} ${count === 1 ? L10N.item : L10N.items} · ${fmt(total)}`;
    tray.classList.toggle("visible", count > 0);
    tray.inert = count === 0;
    if (count === 0) {
      // Collapsing on empty must also reset the label and announced state
      setEstimateOpen(false);
    }
    // sync steppers
    document.querySelectorAll(".stepper").forEach((s) => {
      const q = cart.get(s.dataset.item)?.qty || 0;
      s.dataset.qty = q;
      s.querySelector(".qty").textContent = q;
    });
    // Rebuilding rows removes their focused buttons. Emptying the tray also
    // hides every control in it, so return the keyboard to a visible control.
    if (focusWasInTray && count === 0) {
      const returnTo = lastAddTrigger?.isConnected && lastAddTrigger.getClientRects().length
        ? lastAddTrigger : menuSearch;
      returnTo?.focus();
    } else if (removeIndex >= 0) {
      const buttons = els.items.querySelectorAll("[data-remove]");
      (buttons[Math.min(removeIndex, buttons.length - 1)] || els.bar).focus();
    }
  }

  function add(name, price, delta, note) {
    const cur = cart.get(name) || { price, qty: 0, note };
    cur.qty += delta;
    if (cur.qty <= 0) cart.delete(name); else cart.set(name, cur);
    render();
  }

  document.addEventListener("click", (e) => {
    const stepBtn = e.target.closest(".stepper button");
    if (stepBtn) {
      const s = stepBtn.closest(".stepper");
      if (stepBtn.classList.contains("plus")) lastAddTrigger = stepBtn;
      // "From 4 pm" items stay addable; the estimate says when they are served
      const note = s.closest(".dish")?.querySelector(".when-off")?.textContent;
      add(s.dataset.item, parseFloat(s.dataset.price), stepBtn.classList.contains("plus") ? 1 : -1, note);
      return;
    }
    const rm = e.target.closest("[data-remove]");
    if (rm) { const n = rm.dataset.remove; const cur = cart.get(n); if (cur) { cart.delete(n); render(); } }
  });

  document.addEventListener("change", (e) => {
    const pick = e.target.closest(".variant-switch input");
    if (!pick) return;
    const card = pick.closest(".dish");
    const step = card.querySelector(".stepper");
    step.dataset.item = pick.dataset.item;
    step.dataset.price = pick.dataset.price;
    labelStepper(step);
    card.querySelector(".price").textContent = fmt(parseFloat(pick.dataset.price));
    const photo = card.querySelector(".dish-photo");
    if (photo && pick.dataset.photo && !photo.src.endsWith(pick.dataset.photo)) {
      photo.src = pick.dataset.photo;
      if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
        photo.animate([{ opacity: 0.35 }, { opacity: 1 }], { duration: 260, easing: "cubic-bezier(0.22, 1, 0.36, 1)" });
      }
    }
    render(); // the stepper now counts the other version
  });

  els.bar.addEventListener("click", () => {
    setEstimateOpen(!tray.classList.contains("open"));
  });
  document.addEventListener("focusin", (e) => {
    if (tray.classList.contains("open") && !tray.contains(e.target)) setEstimateOpen(false);
    if (!tray.classList.contains("visible") || tray.contains(e.target) ||
        !e.target.matches(":focus-visible")) return;
    // The collapsed bar can also cover a link the browser considers already
    // on-screen. Reveal it immediately, including with reduced motion enabled.
    const target = e.target.getBoundingClientRect();
    const overlay = tray.getBoundingClientRect();
    if (target.bottom > overlay.top && target.top < overlay.bottom &&
        target.right > overlay.left && target.left < overlay.right) {
      e.target.scrollIntoView({block: "center", behavior: "instant"});
    }
  });
  els.service.addEventListener("change", render);
  els.sst.addEventListener("change", render);
  els.takeaway?.addEventListener("change", render);
  els.clear.addEventListener("click", () => { cart.clear(); render(); });
}

// ---------------------------------------------------------------------
// Homepage "We recommend" cards: pick 3 of the 6 pre-rendered cards by
// time of day. To integrate the POS API later, replace pickRecIds() with
// a fetch that returns an array of data-rec ids (same contract).
// ---------------------------------------------------------------------
const recCards = document.querySelectorAll("#favourites .fav-card[data-rec]");
if (recCards.length) {
  // Only dishes served all day belong here. Apricot Delight was retired,
  // polichattu is "available soon", and nasi lemak starts at 4 pm.
  const REC_POOLS = {
    morning: ["banana-leaf", "green-chicken-masala", "chicken-65"],
    lunch: ["banana-leaf", "green-chicken-masala", "prawn-sambal"],
    tea: ["chicken-65", "butter-cake", "green-chicken-masala"],
    dinner: ["banana-leaf", "mutton-masala", "prawn-sambal"],
    late: ["chicken-65", "mutton-masala", "butter-cake"],
  };
  function pickRecIds() {
    const h = new Date().getHours();
    const part = h < 5 || h >= 23 ? "late" : h < 11 ? "morning" : h < 15 ? "lunch" : h < 18 ? "tea" : "dinner";
    return REC_POOLS[part];
  }
  const ids = pickRecIds();
  recCards.forEach((card) => {
    const i = ids.indexOf(card.dataset.rec);
    card.hidden = i === -1;
    card.style.order = i === -1 ? "" : String(i);
  });
}

// ---------------------------------------------------------------------
// Cursor spotlight on glass cards (hover devices only)
// ---------------------------------------------------------------------
if (window.matchMedia("(hover: hover)").matches) {
  document.querySelectorAll(".glass-hover, .nav, .menu-search").forEach((card) => {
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
function labelStepper(s) {
  const item = s.dataset.item;
  s.querySelector(".plus")?.setAttribute("aria-label", `${L10N.add} ${item}`);
  s.querySelector(".minus")?.setAttribute("aria-label", `${L10N.remove} ${item}`);
}
document.querySelectorAll(".stepper").forEach(labelStepper);
document.querySelectorAll(".veg-ind").forEach((el) => {
  el.setAttribute("role", "img");
  el.setAttribute("aria-label", "Vegetarian");
});
document.querySelectorAll(".nonveg-ind").forEach((el) => {
  el.setAttribute("role", "img");
  el.setAttribute("aria-label", el.title || "Non-vegetarian");
});

// ---------------------------------------------------------------------
// Defer the Google Maps embed (~460 KiB) until the visitor nears the map.
// Native loading="lazy" fires too early (Chrome preloads iframes ~2000px
// out); a tight observer keeps it off the initial-load critical path.
// ---------------------------------------------------------------------
const mapFrame = document.querySelector("iframe[data-src]");
if (mapFrame) {
  const loadMap = () => { mapFrame.src = mapFrame.dataset.src; mapFrame.removeAttribute("data-src"); };
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) { io.disconnect(); loadMap(); }
    }, { rootMargin: "600px" });
    io.observe(mapFrame);
  } else {
    loadMap();
  }
}

// ---------------------------------------------------------------------
// ROUND B — Grainient homepage hero
// ---------------------------------------------------------------------

// Grainient background — WebGL2 port of the reference shader.
(function grainient() {
  const cv = document.getElementById("grainient");
  if (!cv) return;
  let gl;
  try { gl = cv.getContext("webgl2", { antialias: false, alpha: false }); } catch (e) { gl = null; }
  if (!gl) return; // CSS gradient fallback on .hero-canvas remains

  const VERT = `#version 300 es
in vec2 position;
void main(){ gl_Position = vec4(position, 0.0, 1.0); }`;

  const FRAG = `#version 300 es
precision highp float;
uniform vec2 iResolution;
uniform float iTime;
uniform float uTimeSpeed,uColorBalance,uWarpStrength,uWarpFrequency,uWarpSpeed,uWarpAmplitude;
uniform float uBlendAngle,uBlendSoftness,uRotationAmount,uNoiseScale,uGrainAmount,uGrainScale;
uniform float uGrainAnimated,uContrast,uGamma,uSaturation,uZoom;
uniform vec2 uCenterOffset;
uniform vec3 uColor1,uColor2,uColor3;
out vec4 fragColor;
#define S(a,b,t) smoothstep(a,b,t)
mat2 Rot(float a){float s=sin(a),c=cos(a);return mat2(c,-s,s,c);}
vec2 hash(vec2 p){p=vec2(dot(p,vec2(2127.1,81.17)),dot(p,vec2(1269.5,283.37)));return fract(sin(p)*43758.5453);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p),u=f*f*(3.0-2.0*f);float n=mix(mix(dot(-1.0+2.0*hash(i+vec2(0.0,0.0)),f-vec2(0.0,0.0)),dot(-1.0+2.0*hash(i+vec2(1.0,0.0)),f-vec2(1.0,0.0)),u.x),mix(dot(-1.0+2.0*hash(i+vec2(0.0,1.0)),f-vec2(0.0,1.0)),dot(-1.0+2.0*hash(i+vec2(1.0,1.0)),f-vec2(1.0,1.0)),u.x),u.y);return 0.5+0.5*n;}
void main(){
  float t=iTime*uTimeSpeed;
  vec2 uv=gl_FragCoord.xy/iResolution.xy;
  float ratio=iResolution.x/iResolution.y;
  vec2 tuv=uv-0.5+uCenterOffset;
  tuv/=max(uZoom,0.001);
  float degree=noise(vec2(t*0.1,tuv.x*tuv.y)*uNoiseScale);
  tuv.y*=1.0/ratio;
  tuv*=Rot(radians((degree-0.5)*uRotationAmount+180.0));
  tuv.y*=ratio;
  float frequency=uWarpFrequency;
  float ws=max(uWarpStrength,0.001);
  float amplitude=uWarpAmplitude/ws;
  float warpTime=t*uWarpSpeed;
  tuv.x+=sin(tuv.y*frequency+warpTime)/amplitude;
  tuv.y+=sin(tuv.x*(frequency*1.5)+warpTime)/(amplitude*0.5);
  float b=uColorBalance;
  float s=max(uBlendSoftness,0.0);
  mat2 blendRot=Rot(radians(uBlendAngle));
  float blendX=(tuv*blendRot).x;
  float edge0=-0.3-b-s;
  float edge1=0.2-b+s;
  vec3 layer1=mix(uColor3,uColor2,S(edge0,edge1,blendX));
  vec3 layer2=mix(uColor2,uColor1,S(edge0,edge1,blendX));
  vec3 col=mix(layer1,layer2,S(0.5-b+s,-0.3-b-s,tuv.y));
  vec2 grainUv=uv*max(uGrainScale,0.001);
  if(uGrainAnimated>0.5){grainUv+=vec2(iTime*0.05);}
  float grain=fract(sin(dot(grainUv,vec2(12.9898,78.233)))*43758.5453);
  col+=(grain-0.5)*uGrainAmount;
  col=(col-0.5)*uContrast+0.5;
  float luma=dot(col,vec3(0.2126,0.7152,0.0722));
  col=mix(vec3(luma),col,uSaturation);
  col=pow(max(col,vec3(0.0)),vec3(1.0/max(uGamma,0.001)));
  fragColor=vec4(clamp(col,0.0,1.0),1.0);
}`;

  function compile(type, src) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) return null;
    return sh;
  }
  const vs = compile(gl.VERTEX_SHADER, VERT);
  const fs = compile(gl.FRAGMENT_SHADER, FRAG);
  if (!vs || !fs) return;
  const prog = gl.createProgram();
  gl.attachShader(prog, vs);
  gl.attachShader(prog, fs);
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return;
  gl.useProgram(prog);

  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(prog, "position");
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

  const U = (n) => gl.getUniformLocation(prog, n);
  const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
  // Brand palette: gold light, royal navy mid, deep navy base
  gl.uniform3fv(U("uColor1"), hex("#b69554"));
  gl.uniform3fv(U("uColor2"), hex("#2a3a7d"));
  gl.uniform3fv(U("uColor3"), hex("#131b3f"));
  gl.uniform1f(U("uTimeSpeed"), 0.45);
  gl.uniform1f(U("uColorBalance"), 0);
  gl.uniform1f(U("uWarpStrength"), 1);
  gl.uniform1f(U("uWarpFrequency"), 5);
  gl.uniform1f(U("uWarpSpeed"), 2.2);
  gl.uniform1f(U("uWarpAmplitude"), 50);
  gl.uniform1f(U("uBlendAngle"), 0);
  gl.uniform1f(U("uBlendSoftness"), 0.05);
  gl.uniform1f(U("uRotationAmount"), 500);
  gl.uniform1f(U("uNoiseScale"), 2);
  gl.uniform1f(U("uGrainAmount"), 0.0);
  gl.uniform1f(U("uGrainScale"), 2);
  gl.uniform1f(U("uGrainAnimated"), 0);
  gl.uniform1f(U("uContrast"), 1.15);
  gl.uniform1f(U("uGamma"), 1);
  gl.uniform1f(U("uSaturation"), 1);
  gl.uniform2f(U("uCenterOffset"), 0, 0);
  gl.uniform1f(U("uZoom"), 0.9);
  const uRes = U("iResolution");
  const uTime = U("iTime");

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    const w = Math.max(1, Math.round(cv.clientWidth * dpr));
    const h = Math.max(1, Math.round(cv.clientHeight * dpr));
    if (cv.width !== w || cv.height !== h) {
      cv.width = w;
      cv.height = h;
      gl.viewport(0, 0, w, h);
    }
    gl.uniform2f(uRes, cv.width, cv.height);
  }

  const motionPreference = window.matchMedia("(prefers-reduced-motion: reduce)");
  let reduceMotion = motionPreference.matches;
  let visible = true;
  let raf = 0;
  const t0 = performance.now();
  function frame() {
    resize();
    gl.uniform1f(uTime, (performance.now() - t0) / 1000);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (!reduceMotion && visible) raf = requestAnimationFrame(frame);
  }
  new ResizeObserver(() => { if (reduceMotion || !visible) frame(); }).observe(cv);
  new IntersectionObserver(([e]) => {
    visible = e.isIntersecting;
    if (visible && !reduceMotion) { cancelAnimationFrame(raf); raf = requestAnimationFrame(frame); }
    else cancelAnimationFrame(raf);
  }).observe(cv);
  motionPreference.addEventListener("change", (e) => {
    reduceMotion = e.matches;
    cancelAnimationFrame(raf);
    // Paint a complete static frame, or resume exactly one animation loop.
    frame();
  });
  frame();
})();


// ---------------------------------------------------------------------
// ROUND E — Mobile hamburger sheet
// ---------------------------------------------------------------------
const burgerBtn = document.getElementById("navBurger");
const burgerPanel = document.getElementById("burgerPanel");
if (burgerBtn && burgerPanel) {
  burgerBtn.addEventListener("click", () => {
    const open = burgerPanel.hidden;
    burgerPanel.hidden = !open;
    burgerBtn.setAttribute("aria-expanded", open);
  });
  burgerPanel.addEventListener("click", (e) => {
    if (e.target.closest("a")) { burgerPanel.hidden = true; burgerBtn.setAttribute("aria-expanded", "false"); }
  });
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".nav-burger") && !e.target.closest(".burger-panel")) {
      burgerPanel.hidden = true;
      burgerBtn.setAttribute("aria-expanded", "false");
    }
  });
}

// ---------------------------------------------------------------------
// ROUND E — Liquid lens (static Fluid Glass): SVG displacement map as
// backdrop-filter, with chromatic aberration. Blink-only; other engines
// keep the frosted fallback styling.
// ---------------------------------------------------------------------
(function liquidLens() {
  const els = document.querySelectorAll(".liquid-lens");
  if (!els.length || !window.chrome) return;
  const NS = "http://www.w3.org/2000/svg";
  const host = document.createElementNS(NS, "svg");
  host.setAttribute("width", "0");
  host.setAttribute("height", "0");
  host.style.position = "absolute";
  host.setAttribute("aria-hidden", "true");
  const defs = document.createElementNS(NS, "defs");
  host.appendChild(defs);
  document.body.appendChild(host);

  const SCALE = -120, R_OFF = 0, G_OFF = 10, B_OFF = 20;

  function makeMap(w, h, radius) {
    const edge = Math.min(w, h) * 0.035;
    const svg = `<svg viewBox="0 0 ${w} ${h}" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="rg" x1="100%" y1="0%" x2="0%" y2="0%">
          <stop offset="0%" stop-color="#0000"/><stop offset="100%" stop-color="red"/>
        </linearGradient>
        <linearGradient id="bg" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stop-color="#0000"/><stop offset="100%" stop-color="blue"/>
        </linearGradient>
      </defs>
      <rect width="${w}" height="${h}" fill="black"/>
      <rect width="${w}" height="${h}" rx="${radius}" fill="url(#rg)"/>
      <rect width="${w}" height="${h}" rx="${radius}" fill="url(#bg)" style="mix-blend-mode: difference"/>
      <rect x="${edge}" y="${edge}" width="${w - edge * 2}" height="${h - edge * 2}" rx="${radius}" fill="hsl(0 0% 50% / 0.93)" style="filter:blur(11px)"/>
    </svg>`;
    return "data:image/svg+xml," + encodeURIComponent(svg);
  }

  let n = 0;
  els.forEach((el) => {
    const id = "lens-" + ++n;
    const f = document.createElementNS(NS, "filter");
    f.setAttribute("id", id);
    f.setAttribute("color-interpolation-filters", "sRGB");
    const img = document.createElementNS(NS, "feImage");
    img.setAttribute("result", "map");
    img.setAttribute("preserveAspectRatio", "none");
    f.appendChild(img);
    const keep = { R: "1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0",
                   G: "0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0",
                   B: "0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" };
    [["R", R_OFF], ["G", G_OFF], ["B", B_OFF]].forEach(([ch, off]) => {
      const d = document.createElementNS(NS, "feDisplacementMap");
      d.setAttribute("in", "SourceGraphic");
      d.setAttribute("in2", "map");
      d.setAttribute("scale", String(SCALE + off));
      d.setAttribute("xChannelSelector", "R");
      d.setAttribute("yChannelSelector", "G");
      d.setAttribute("result", "d" + ch);
      const m = document.createElementNS(NS, "feColorMatrix");
      m.setAttribute("in", "d" + ch);
      m.setAttribute("type", "matrix");
      m.setAttribute("values", keep[ch]);
      m.setAttribute("result", "c" + ch);
      f.appendChild(d);
      f.appendChild(m);
    });
    const b1 = document.createElementNS(NS, "feBlend");
    b1.setAttribute("in", "cR"); b1.setAttribute("in2", "cG");
    b1.setAttribute("mode", "screen"); b1.setAttribute("result", "rg");
    const b2 = document.createElementNS(NS, "feBlend");
    b2.setAttribute("in", "rg"); b2.setAttribute("in2", "cB");
    b2.setAttribute("mode", "screen");
    f.appendChild(b1);
    f.appendChild(b2);
    defs.appendChild(f);

    function refresh() {
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) return;
      const radius = Math.min(parseFloat(getComputedStyle(el).borderRadius) || r.height / 2, r.height / 2);
      img.setAttribute("href", makeMap(Math.round(r.width), Math.round(r.height), radius));
      el.style.backdropFilter = `url(#${id}) saturate(1.5) brightness(1.08)`;
    }
    new ResizeObserver(refresh).observe(el);
    refresh();
  });
})();

// ---------------------------------------------------------------------
// Escape closes any open dropdown and returns focus to its trigger
// ---------------------------------------------------------------------
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  const close = (panel, btn, how) => {
    if (!panel || !btn) return false;
    const isOpen = how === "hidden" ? !panel.hidden : panel.classList.contains("open");
    if (!isOpen) return false;
    if (how === "hidden") panel.hidden = true; else panel.classList.remove("open");
    btn.setAttribute("aria-expanded", "false");
    btn.focus();
    return true;
  };
  const byId = (id) => document.getElementById(id);
  const closed = close(byId("burgerPanel"), byId("navBurger"), "hidden") ||
    close(byId("langMenu"), byId("langBtn"), "hidden") ||
    close(byId("fabPanel"), byId("fabBtn"), "class");
  if (!closed && tray?.classList.contains("open")) {
    setEstimateOpen(false);
    byId("trayBar").focus();
  }
});

// ---------------------------------------------------------------------
// Photo zoom: tap a dish photo to see it alone over a blurred page.
// Native <dialog>: Escape, focus containment and ::backdrop come free.
// ---------------------------------------------------------------------
(function () {
  const photos = document.querySelectorAll(".dish img.dish-photo, .fav-card img.dish-photo");
  if (!photos.length || typeof HTMLDialogElement !== "function") return;
  const dlg = document.createElement("dialog");
  dlg.className = "photo-zoom";
  const big = document.createElement("img");
  const shut = document.createElement("button");
  shut.type = "button";
  shut.className = "photo-zoom-close";
  shut.setAttribute("aria-label", L10N.close);
  shut.textContent = "×";
  dlg.append(big, shut);
  document.body.append(dlg);
  let opener = null;
  function open(img) {
    opener = img;
    const small = img.currentSrc || img.src;
    big.src = small;                          // already cached, so it shows instantly
    big.alt = img.alt;
    dlg.setAttribute("aria-label", img.alt);
    dlg.showModal();
    // Then swap in the sharper photos/zoom/ version. If it is missing the card
    // photo simply stays; the guard stops a slow load replacing a later photo.
    const sharp = small.replace("/photos/", "/photos/zoom/");
    if (sharp !== small) {
      const hi = new Image();
      hi.onload = () => { if (dlg.open && opener === img) big.src = sharp; };
      hi.src = sharp;
    }
  }
  dlg.addEventListener("click", () => dlg.close());   // anywhere, photo included
  dlg.addEventListener("close", () => opener && opener.focus({ preventScroll: true }));
  photos.forEach((img) => {
    img.tabIndex = 0;
    img.setAttribute("role", "button");
    img.setAttribute("aria-label", `${L10N.zoom}: ${img.alt}`);
    img.addEventListener("click", () => open(img));
    img.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(img); }
    });
  });
})();

// ---------------------------------------------------------------------
// Served-from times (nasi lemak 4 pm, evening specials 6 pm, tea time
// 3 to 6 pm) follow the restaurant's clock, not the visitor's, and flip
// between "From 4 pm" and "Serving now" while the page stays open.
// ---------------------------------------------------------------------
const whenTags = document.querySelectorAll(".when[data-from]");
if (whenTags.length) {
  const klClock = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kuala_Lumpur", weekday: "short", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  });
  const updateWhen = () => {
    const now = Object.fromEntries(klClock.formatToParts(new Date()).map((p) => [p.type, p.value]));
    const mins = Number(now.hour) * 60 + Number(now.minute);
    whenTags.forEach((tag) => {
      // Closed on Mondays, so nothing is "serving now" then
      const on = now.weekday !== "Mon" && mins >= tag.dataset.from * 60 && mins < tag.dataset.to * 60;
      tag.classList.toggle("is-on", on);
      tag.querySelector(".when-on").hidden = !on;
      tag.querySelector(".when-off").hidden = on;
    });
  };
  updateWhen();
  setInterval(updateWhen, 15000); // ponytail: polling, flips within 15 s of the hour
  document.addEventListener("visibilitychange", () => { if (!document.hidden) updateWhen(); });
}
