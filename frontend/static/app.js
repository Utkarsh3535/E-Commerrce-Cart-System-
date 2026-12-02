/* Everyday Market - frontend logic (vanilla JS) */
"use strict";

/* ---------- small helpers ---------- */
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const page = document.body.dataset.page || "";

const inr = (n) => {
  // show the price as it was set: 500 -> ₹500, 499.5 -> ₹499.50
  const v = Math.round(Number(n || 0) * 100) / 100;
  const whole = Number.isInteger(v);
  return "₹" + v.toLocaleString("en-IN", { minimumFractionDigits: whole ? 0 : 2, maximumFractionDigits: 2 });
};

const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function toast(message, type = "ok", action) {
  const box = $("#toasts");
  if (!box) return;
  const el = document.createElement("div");
  el.className = "toast toast-" + type;
  el.innerHTML = `<span>${esc(message)}</span>`;
  if (action) {
    const a = document.createElement("a");
    a.href = action.href;
    a.textContent = action.label;
    el.appendChild(a);
  }
  box.appendChild(el);
  setTimeout(() => {
    el.classList.add("out");
    setTimeout(() => el.remove(), 250);
  }, 3600);
}

async function api(url, options = {}) {
  const resp = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let data = null;
  try {
    data = await resp.json();
  } catch (_) {
    /* empty body */
  }
  if (!resp.ok) {
    const detail = data && data.detail;
    const msg = typeof detail === "string" ? detail : Array.isArray(detail) ? detail.map((d) => d.msg).join(", ") : "Something went wrong";
    const err = new Error(msg);
    err.status = resp.status;
    throw err;
  }
  return data;
}

/* ---------- who is shopping? (guest id or logged-in user id) ---------- */
let currentUser = null;

function guestId() {
  let id = localStorage.getItem("guestId");
  if (!id) {
    id = "guest_" + Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);
    localStorage.setItem("guestId", id);
  }
  return id;
}

function ownerId() {
  return currentUser ? currentUser.user_id : guestId();
}

const authReady = (async () => {
  try {
    currentUser = await api("/api/me");
  } catch (_) {
    currentUser = null;
  }
  renderAuthArea();
})();

function renderAuthArea() {
  const el = $("#auth-area");
  if (!el) return;
  if (currentUser) {
    const first = esc(currentUser.name.split(" ")[0]);
    const dash = currentUser.role === "shopkeeper" ? `<a class="nav-link" href="/seller">Seller Centre</a>` : "";
    el.innerHTML = `${dash}<span class="hello">Hi, ${first}</span><button type="button" class="link-btn" id="logout-btn">Log out</button>`;
    $("#logout-btn").addEventListener("click", logoutUser);
  } else {
    el.innerHTML = `<a class="nav-link" href="/login">Log in</a><a class="btn btn-small btn-dark" href="/signup">Sign up</a>`;
  }
}

async function logoutUser() {
  try {
    await api("/logout", { method: "POST" });
  } catch (_) {
    /* ignore */
  }
  currentUser = null;
  window.location.href = "/";
}

/* ---------- cart API ---------- */
const getCodes = () => (localStorage.getItem("promoCodes") || "").split(",").filter(Boolean);
const setCodes = (codes) => localStorage.setItem("promoCodes", codes.join(","));

async function fetchCart() {
  await authReady;
  const q = new URLSearchParams({ ownerId: ownerId() });
  const codes = getCodes();
  if (codes.length) q.set("codes", codes.join(","));
  return api("/api/cart?" + q.toString());
}

async function refreshCartCount() {
  try {
    const cart = await fetchCart();
    const n = cart.items.reduce((sum, i) => sum + i.quantity, 0);
    const badge = $("#cart-count");
    if (badge) {
      badge.textContent = n > 99 ? "99+" : n;
      badge.hidden = n === 0;
    }
    return cart;
  } catch (_) {
    return null;
  }
}

async function addToCart(productId, qty = 1, size = null, quiet = false) {
  await authReady;
  const body = { productId, quantity: Number(qty) || 1 };
  if (size) body.size = size;
  try {
    await api(`/cart/items?ownerId=${encodeURIComponent(ownerId())}`, { method: "POST", body: JSON.stringify(body) });
    if (!quiet) toast("Added to your cart", "ok", { href: "/cart", label: "View cart" });
    refreshCartCount();
    return true;
  } catch (err) {
    toast(err.message, "error");
    return false;
  }
}

async function setQuantity(cartKey, qty) {
  qty = Number(qty);
  if (!Number.isFinite(qty) || qty < 0) return;
  try {
    await api(`/cart/items/${encodeURIComponent(cartKey)}?ownerId=${encodeURIComponent(ownerId())}`, {
      method: "PATCH",
      body: JSON.stringify({ quantity: qty }),
    });
  } catch (err) {
    toast(err.message, "error");
  }
  await loadCartPage();
}

async function removeFromCart(cartKey) {
  try {
    await api(`/cart/items/${encodeURIComponent(cartKey)}?ownerId=${encodeURIComponent(ownerId())}`, { method: "DELETE" });
  } catch (err) {
    toast(err.message, "error");
  }
  await loadCartPage();
}

/* product catalogue (names, images) so AI suggestions can show real product cards */
let catalogCache = null;
async function catalog() {
  if (!catalogCache) {
    const data = await api("/api/products");
    catalogCache = Object.fromEntries(data.products.map((p) => [p.productId, p]));
  }
  return catalogCache;
}

/* ---------- pricing block (cart + checkout) ---------- */
function pricingHTML(p) {
  const row = (label, value, cls = "") => `<div class="price-line ${cls}"><span>${label}</span><span>${value}</span></div>`;
  return (
    row("Subtotal", inr(p.subtotal.amount)) +
    (p.discount.amount > 0 ? row("Discount", "−" + inr(p.discount.amount), "good") : "") +
    row("Tax (8%)", inr(p.tax.amount)) +
    row("Delivery", p.shipping.amount === 0 ? "Free" : inr(p.shipping.amount), p.shipping.amount === 0 ? "good" : "") +
    row("Total", inr(p.grandTotal.amount), "total")
  );
}

function renderPromo(cart) {
  const applied = $("#promo-applied");
  if (!applied) return;
  const codes = cart.pricing.appliedDiscountCodes || [];
  applied.innerHTML = codes
    .map((c) => `<span class="chip chip-good">${esc(c)}<button type="button" data-remove-code="${esc(c)}" aria-label="Remove ${esc(c)}">×</button></span>`)
    .join("");
  $$("[data-remove-code]", applied).forEach((b) =>
    b.addEventListener("click", () => {
      setCodes(getCodes().filter((c) => c !== b.dataset.removeCode));
      page === "checkout" ? loadCheckoutPage() : loadCartPage();
    })
  );
}

function wirePromo() {
  const btn = $("#promo-apply");
  const input = $("#promo-input");
  if (!btn || !input) return;
  const apply = async () => {
    const code = input.value.trim().toUpperCase();
    if (!code) return;
    if (!["SAVE10", "FLAT5"].includes(code)) {
      toast(`"${code}" is not a valid code. Try SAVE10 or FLAT5.`, "error");
      return;
    }
    const codes = getCodes();
    if (!codes.includes(code)) codes.push(code);
    setCodes(codes);
    input.value = "";
    toast(`${code} applied`);
    page === "checkout" ? loadCheckoutPage() : loadCartPage();
  };
  btn.addEventListener("click", apply);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      apply();
    }
  });
}

/* ---------- cart page ---------- */
async function loadCartPage() {
  let cart;
  try {
    cart = await fetchCart();
  } catch (err) {
    $("#cart-sub").textContent = "We could not load your cart. Please refresh the page.";
    return;
  }
  refreshCartCount();
  const list = $("#cart-items");
  const empty = $("#cart-empty");
  const box = $("#summary-box");
  const ai = $("#ai-block");
  const count = cart.items.reduce((s, i) => s + i.quantity, 0);

  if (!cart.items.length) {
    list.innerHTML = "";
    empty.hidden = false;
    box.hidden = true;
    ai.innerHTML = "";
    $("#cart-sub").textContent = "Nothing here yet.";
    return;
  }
  empty.hidden = true;
  box.hidden = false;
  $("#cart-sub").textContent = `${count} item${count === 1 ? "" : "s"} in your cart`;

  list.innerHTML = cart.items
    .map((i) => {
      const max = i.availableQuantity || 99;
      return `
    <article class="cart-row">
      <a href="/product/${esc(i.baseProductId)}" class="cart-img"><img src="${esc(i.imageUrl)}" alt="${esc(i.name)}"></a>
      <div class="cart-info">
        <div class="card-brand">${esc(i.brand || "")}</div>
        <h3><a href="/product/${esc(i.baseProductId)}">${esc(i.name)}</a></h3>
        <p class="muted">${i.size ? `Size ${esc(i.size)} · ` : ""}${inr(i.unitPrice.amount)} each${i.inStock ? "" : " · <span class='bad'>Sold out</span>"}</p>
        <div class="cart-controls">
          <div class="stepper small">
            <button type="button" data-q="${esc(i.productId)}" data-to="${i.quantity - 1}" aria-label="Decrease quantity">−</button>
            <input type="number" min="1" max="${max}" value="${i.quantity}" data-qty-input="${esc(i.productId)}" aria-label="Quantity for ${esc(i.name)}">
            <button type="button" data-q="${esc(i.productId)}" data-to="${i.quantity + 1}" aria-label="Increase quantity" ${i.quantity >= max ? "disabled" : ""}>+</button>
          </div>
          <button type="button" class="link-btn danger" data-remove="${esc(i.productId)}">Remove</button>
        </div>
      </div>
      <div class="cart-total">${inr(i.lineTotal.amount)}</div>
    </article>`;
    })
    .join("");

  $$("[data-q]", list).forEach((b) => b.addEventListener("click", () => setQuantity(b.dataset.q, b.dataset.to)));
  $$("[data-qty-input]", list).forEach((inp) =>
    inp.addEventListener("change", () => setQuantity(inp.dataset.qtyInput, Math.max(0, parseInt(inp.value, 10) || 0)))
  );
  $$("[data-remove]", list).forEach((b) => b.addEventListener("click", () => removeFromCart(b.dataset.remove)));

  $("#pricing").innerHTML = pricingHTML(cart.pricing);
  renderPromo(cart);
  renderAI(cart);
}

async function renderAI(cart) {
  const ai = $("#ai-block");
  if (!ai || !cart.ai) return;
  let cat = {};
  try {
    cat = await catalog();
  } catch (_) {
    return;
  }
  let html = "";

  const recs = (cart.ai.recommendations || []).map((id) => cat[id]).filter(Boolean);
  if (recs.length) {
    html += `<section class="ai-section"><h2>Frequently bought together</h2><p class="muted">Based on what other shoppers add with these items.</p>
    <div class="mini-grid">${recs
      .map(
        (p) => `<article class="mini-card"><a href="/product/${esc(p.productId)}"><img src="${esc(p.imageUrl)}" alt="${esc(p.name)}" loading="lazy"></a>
        <div class="mini-body"><div class="card-brand">${esc(p.brand)}</div><a class="mini-name" href="/product/${esc(p.productId)}">${esc(p.name)}</a>
        <div class="mini-foot"><b>${inr(p.price)}</b>${
          p.sizes.length
            ? `<a class="btn btn-small btn-ghost" href="/product/${esc(p.productId)}">Choose size</a>`
            : `<button type="button" class="btn btn-small btn-primary" data-rec-add="${esc(p.productId)}">Add</button>`
        }</div></div></article>`
      )
      .join("")}</div></section>`;
  }

  const ups = (cart.ai.upsell || []).filter((u) => cat[u.suggestedProductId] && cat[u.baseProductId]);
  if (ups.length) {
    html += `<section class="ai-section"><h2>Upgrade options</h2><p class="muted">A step up in quality for a little more.</p>
    <div class="upsell-list">${ups
      .map((u) => {
        const from = cat[u.baseProductId];
        const to = cat[u.suggestedProductId];
        return `<div class="upsell"><img src="${esc(to.imageUrl)}" alt="${esc(to.name)}" loading="lazy">
        <div><div class="muted">Instead of ${esc(from.name)}</div><a href="/product/${esc(to.productId)}"><b>${esc(to.name)}</b></a>
        <div class="good">+${inr(u.priceDelta.amount)} more</div></div>
        <button type="button" class="btn btn-small btn-ghost" data-swap-from="${esc(u.baseProductId)}" data-swap-to="${esc(to.productId)}">Switch</button></div>`;
      })
      .join("")}</div></section>`;
  }

  const s = cart.ai.priceSensitivity;
  if (s) {
    const pct = Math.round(s.buyProbability * 100);
    const msg =
      s.segment === "highSensitivity"
        ? "You look price-conscious. A promo code could help."
        : s.segment === "neutral"
        ? "Your cart is in a good place."
        : "Great picks. You are ready to check out.";
    html += `<section class="ai-section meter"><h2>Purchase likelihood</h2>
      <div class="meter-bar" role="img" aria-label="${pct} percent"><span style="width:${pct}%"></span></div>
      <p><b>${pct}%</b> · ${msg}</p></section>`;
  }
  ai.innerHTML = html;

  $$("[data-rec-add]", ai).forEach((b) =>
    b.addEventListener("click", async () => {
      if (await addToCart(b.dataset.recAdd, 1, null, true)) {
        toast("Added to your cart");
        loadCartPage();
      }
    })
  );
  $$("[data-swap-from]", ai).forEach((b) => b.addEventListener("click", () => swapItem(b.dataset.swapFrom, b.dataset.swapTo, cart)));
}

async function swapItem(fromBase, toId, cart) {
  const cat = await catalog();
  const target = cat[toId];
  const items = cart.items.filter((i) => i.baseProductId === fromBase);
  for (const item of items) {
    let size = item.size;
    if (target.sizes.length && !target.sizes.includes(size)) size = target.sizes[0];
    if (!target.sizes.length) size = null;
    const ok = await addToCart(toId, item.quantity, size, true);
    if (ok) await api(`/cart/items/${encodeURIComponent(item.productId)}?ownerId=${encodeURIComponent(ownerId())}`, { method: "DELETE" });
  }
  toast("Item switched");
  loadCartPage();
}

/* ---------- checkout page ---------- */
async function loadCheckoutPage() {
  const cart = await fetchCart().catch(() => null);
  if (!cart) return;
  refreshCartCount();
  if (!cart.items.length) {
    $("#checkout-root").hidden = true;
    $("#checkout-empty").hidden = false;
    return;
  }
  $("#co-items").innerHTML = cart.items
    .map(
      (i) => `<div class="mini-item"><img src="${esc(i.imageUrl)}" alt=""><div><b>${esc(i.name)}</b>
      <span class="muted">${i.size ? "Size " + esc(i.size) + " · " : ""}Qty ${i.quantity}</span></div><span>${inr(i.lineTotal.amount)}</span></div>`
    )
    .join("");
  $("#pricing").innerHTML = pricingHTML(cart.pricing);
  renderPromo(cart);

  // stock re-check from the checkout endpoint
  try {
    const res = await api(`/api/cart/checkout?ownerId=${encodeURIComponent(ownerId())}`, {
      method: "POST",
      body: JSON.stringify({ discountCodes: getCodes() }),
    });
    const errs = res.itemErrors || [];
    $("#co-errors").innerHTML = errs.length
      ? `<div class="notice bad">${errs.map((e) => `<p>${esc(e.productId.split("::")[0])}: ${esc(e.message)}</p>`).join("")}<a href="/cart">Fix in cart</a></div>`
      : "";
    $("#place-order").disabled = errs.length > 0;
  } catch (_) {
    /* the order endpoint validates again */
  }
}

function initCheckout() {
  wirePromo();
  loadCheckoutPage();
  authReady.then(() => {
    if (currentUser) {
      const f = $("#checkout-form");
      if (f && !f.name.value) f.name.value = currentUser.name;
    }
  });
  const form = $("#checkout-form");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $("#form-error");
    err.hidden = true;
    const data = Object.fromEntries(new FormData(form).entries());
    data.discountCodes = getCodes();
    const btn = $("#place-order");
    btn.disabled = true;
    btn.textContent = "Placing order…";
    try {
      const order = await api(`/api/orders?ownerId=${encodeURIComponent(ownerId())}`, { method: "POST", body: JSON.stringify(data) });
      setCodes([]);
      window.location.href = "/orders?placed=" + encodeURIComponent(order.orderId);
    } catch (ex) {
      err.textContent = ex.message;
      err.hidden = false;
      btn.disabled = false;
      btn.textContent = "Place order";
    }
  });
}

/* ---------- orders page ---------- */
async function initOrders() {
  await authReady;
  const placed = new URLSearchParams(location.search).get("placed");
  if (placed) {
    $("#order-banner").innerHTML = `<div class="notice good"><b>Order placed.</b> Thank you! Your order <b>${esc(placed)}</b> is confirmed.</div>`;
  }
  const data = await api(`/api/orders?ownerId=${encodeURIComponent(ownerId())}`).catch(() => ({ orders: [] }));
  const list = $("#orders-list");
  if (!data.orders.length) {
    $("#orders-empty").hidden = false;
    $("#orders-sub").textContent = "";
    return;
  }
  $("#orders-sub").textContent = `${data.orders.length} order${data.orders.length === 1 ? "" : "s"}`;
  const payName = { cod: "Cash on delivery", upi: "UPI", card: "Card" };
  list.innerHTML = data.orders
    .map(
      (o) => `<article class="order panel">
      <header><div><b>${esc(o.orderId)}</b><span class="muted"> · ${new Date(o.placedAt).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}</span></div>
      <span class="chip ${{ Delivered: "chip-good", Cancelled: "chip-bad" }[o.status] || "chip-info"}">${esc(o.status)}</span></header>
      <div class="order-items">${o.items
        .map((i) => `<div class="mini-item"><img src="${esc(i.imageUrl)}" alt=""><div><b>${esc(i.name)}</b><span class="muted">${i.size ? "Size " + esc(i.size) + " · " : ""}Qty ${i.quantity}</span></div><span>${inr(i.lineTotal)}</span></div>`)
        .join("")}</div>
      <footer><span class="muted">${esc(payName[o.paymentMethod] || o.paymentMethod)} · Deliver to ${esc(o.shipping.name)}, ${esc(o.shipping.city)} ${esc(o.shipping.pincode)}</span>
      <b>Total ${inr(o.pricing.grandTotal)}</b></footer></article>`
    )
    .join("");
}

/* ---------- auth pages ---------- */
function initAuth(kind) {
  const form = $("#auth-form");
  const err = $("#auth-error");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    err.hidden = true;
    const email = $("#email").value.trim();
    const password = $("#password").value;
    const btn = $("#auth-submit");
    try {
      if (kind === "signup") {
        const name = $("#name").value.trim();
        if (!name || !email || !password) throw new Error("Please fill in every field");
        if (password !== $("#confirm").value) throw new Error("Passwords do not match");
        btn.disabled = true;
        await api("/signup", { method: "POST", body: JSON.stringify({ name, email, password }) });
      }
      if (!email || !password) throw new Error("Enter your email and password");
      btn.disabled = true;
      const res = await api("/login", { method: "POST", body: JSON.stringify({ email, password, guestId: localStorage.getItem("guestId") || "" }) });
      window.location.href = res.user && res.user.role === "shopkeeper" ? "/seller" : "/";
    } catch (ex) {
      err.textContent = ex.message;
      err.hidden = false;
      btn.disabled = false;
    }
  });
}

/* ---------- home: filters, sorting, search ---------- */
function initHome() {
  const cards = $$(".product-card");
  const grid = $("#product-grid");
  const params = new URLSearchParams(location.search);
  const state = { cat: params.get("cat") || "", q: (params.get("q") || "").trim().toLowerCase() };
  if (params.get("q")) $("#header-search").value = params.get("q");

  // Normalize punctuation/spacing so searches like "t shirt", "T-shirt",
  // "wireless mouse", brand names, colours and product categories all work.
  const normalizeSearch = (value) => String(value || "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim()
    .replace(/\s+/g, " ");

  const checked = (sel) => $$(sel + ":checked").map((x) => x.value);
  const catLabel = (c) => ($(`.cat-chip[data-cat="${CSS.escape(c)}"] span:last-child`) || {}).textContent || "All products";

  function apply() {
    const brands = checked(".f-brand");
    const fits = checked(".f-fit");
    const sizes = [...checked(".f-csize"), ...checked(".f-fsize")];
    const min = Number($("#min-price").value || 0);
    const maxRaw = $("#max-price").value;
    const max = maxRaw === "" ? Infinity : Number(maxRaw);
    const minRating = Number($("#min-rating").value || 0);
    const stockOnly = $("#in-stock-only").checked;
    let shown = 0;
    cards.forEach((c) => {
      const cs = (c.dataset.sizes || "").split(",").filter(Boolean);
      const hay = normalizeSearch([
        c.dataset.name, c.dataset.brand, c.dataset.category, c.dataset.fit,
        c.dataset.color, c.dataset.description, c.dataset.sizes
      ].join(" "));
      const query = normalizeSearch(state.q);
      const ok =
        (!query || query.split(" ").every((w) => hay.includes(w))) &&
        (!state.cat || c.dataset.category === state.cat) &&
        (!brands.length || brands.includes(c.dataset.brand)) &&
        (!fits.length || fits.includes(c.dataset.fit)) &&
        (!sizes.length || sizes.some((s) => cs.includes(s))) &&
        Number(c.dataset.price) >= min &&
        Number(c.dataset.price) <= max &&
        Number(c.dataset.rating) >= minRating &&
        (!stockOnly || c.dataset.stock === "1");
      c.hidden = !ok;
      if (ok) shown++;
    });
    $("#result-count").textContent = `${shown} product${shown === 1 ? "" : "s"}`;
    $("#results-title").textContent = state.q ? `Results for “${$("#header-search").value.trim()}”` : catLabel(state.cat);
    $("#empty-results").hidden = shown > 0;
    $$("#cat-row .cat-chip").forEach((b) => b.classList.toggle("is-active", b.dataset.cat === state.cat));
    renderChips({ brands, fits, sizes });
  }

  function renderChips({ brands, fits, sizes }) {
    const chips = [
      ...brands.map((v) => ["f-brand", v, v]),
      ...fits.map((v) => ["f-fit", v, v]),
      ...sizes.map((v) => [null, v, "Size " + v]),
    ];
    if (state.q) chips.unshift(["q", "", `“${params.get("q")}”`]);
    $("#active-chips").innerHTML = chips
      .map(([cls, val, label]) => `<span class="chip">${esc(label)}<button type="button" data-chip-cls="${cls || ""}" data-chip-val="${esc(val)}" aria-label="Remove ${esc(label)}">×</button></span>`)
      .join("");
    $$("#active-chips button").forEach((b) =>
      b.addEventListener("click", () => {
        const cls = b.dataset.chipCls;
        if (cls === "q") {
          state.q = "";
          params.delete("q");
          $("#header-search").value = "";
        } else if (cls) {
          $$("." + cls).forEach((x) => x.value === b.dataset.chipVal && (x.checked = false));
        } else {
          $$(".f-csize,.f-fsize").forEach((x) => x.value === b.dataset.chipVal && (x.checked = false));
        }
        apply();
      })
    );
  }

  function sort() {
    const mode = $("#sort-products").value;
    const n = (c, k) => Number(c.dataset[k]);
    const sorted = [...cards].sort((a, b) =>
      mode === "price-low" ? n(a, "price") - n(b, "price")
      : mode === "price-high" ? n(b, "price") - n(a, "price")
      : mode === "rating" ? n(b, "rating") - n(a, "rating")
      : mode === "name" ? a.dataset.name.localeCompare(b.dataset.name)
      : n(a, "order") - n(b, "order")
    );
    sorted.forEach((c) => grid.appendChild(c));
  }

  function clearAll() {
    $$("#filters input[type=checkbox]").forEach((x) => (x.checked = false));
    $("#min-price").value = "";
    $("#max-price").value = "";
    $("#min-rating").value = "0";
    $("#sort-products").value = "recommended";
    state.cat = "";
    state.q = "";
    $("#header-search").value = "";
    params.delete("q");
    sort();
    apply();
  }

  $$("#filters input, #filters select").forEach((x) => x.addEventListener("input", apply));
  $("#sort-products").addEventListener("change", () => { sort(); apply(); });
  $("#clear-filters").addEventListener("click", clearAll);
  $("#empty-clear").addEventListener("click", clearAll);
  $$("[data-cat]").forEach((b) =>
    b.addEventListener("click", (e) => {
      if (b.tagName === "A") e.preventDefault();
      state.cat = b.dataset.cat;
      state.q = "";
      apply();
      $("#shop").scrollIntoView({ behavior: "smooth", block: "start" });
    })
  );
  const jump = $("[data-jump]");
  if (jump) jump.addEventListener("click", (e) => { e.preventDefault(); $("#shop").scrollIntoView({ behavior: "smooth" }); });
  $("#filter-toggle").addEventListener("click", () => {
    const open = $("#filters").classList.toggle("open");
    $("#filter-toggle").setAttribute("aria-expanded", open);
  });

  // live search from the header box while on the shop page
  $("#header-search").addEventListener("input", (e) => {
    state.q = e.target.value.trim().toLowerCase();
    if (e.target.value.trim()) params.set("q", e.target.value.trim());
    else params.delete("q");
    const queryString = params.toString();
    history.replaceState({}, "", queryString ? `/?${queryString}` : "/");
    apply();
  });
  $(".search").addEventListener("submit", (e) => {
    e.preventDefault();
    state.q = normalizeSearch($("#header-search").value);
    if (state.q) params.set("q", $("#header-search").value.trim());
    else params.delete("q");
    const queryString = params.toString();
    history.replaceState({}, "", queryString ? `/?${queryString}` : "/");
    apply();
    $("#shop").scrollIntoView({ behavior: "smooth", block: "start" });
  });

  // add to cart buttons
  $$("[data-add]").forEach((b) =>
    b.addEventListener("click", async () => {
      const id = b.dataset.add;
      const sel = $("#size-" + id);
      if (sel && !sel.value) {
        sel.classList.add("needs");
        sel.focus();
        toast("Choose a size first", "error");
        return;
      }
      if (sel) sel.classList.remove("needs");
      b.disabled = true;
      await addToCart(id, 1, sel ? sel.value : null);
      b.disabled = false;
    })
  );
  apply();
}

/* ---------- product detail ---------- */
function initProduct() {
  const root = $(".detail");
  const id = root.dataset.id;
  const max = Number(root.dataset.stock) || 1;
  const qty = $("#detail-qty");
  $$("[data-step]").forEach((b) =>
    b.addEventListener("click", () => {
      qty.value = Math.min(max, Math.max(1, (parseInt(qty.value, 10) || 1) + Number(b.dataset.step)));
    })
  );
  const size = () => {
    const r = $("input[name=size]:checked");
    return r ? r.value : null;
  };
  const needSize = () => $$("input[name=size]").length > 0 && !size();
  const guard = () => {
    const bad = needSize();
    const e = $("#size-error");
    if (e) e.hidden = !bad;
    return !bad;
  };
  $$("input[name=size]").forEach((r) => r.addEventListener("change", guard));
  $("#detail-add").addEventListener("click", async () => {
    if (!guard()) return;
    await addToCart(id, parseInt(qty.value, 10) || 1, size());
  });
  $("#detail-buy").addEventListener("click", async () => {
    if (!guard()) return;
    if (await addToCart(id, parseInt(qty.value, 10) || 1, size(), true)) window.location.href = "/checkout";
  });
}

/* ---------- boot ---------- */
document.addEventListener("DOMContentLoaded", () => {
  refreshCartCount();
  if (page === "home") initHome();
  if (page === "product") initProduct();
  if (page === "cart") { wirePromo(); loadCartPage(); }
  if (page === "checkout") initCheckout();
  if (page === "orders") initOrders();
  if (page === "login" || page === "signup") initAuth(page);
});
