/**
 * Customer QR ordering page: scan QR -> menu -> add to cart -> place order -> live status.
 * Prices shown here are for display only; the server re-prices every order from the database.
 */

const params = new URLSearchParams(window.location.search);
const restaurantId = (params.get("r") || "").trim();
const tableFromQr = (params.get("t") || "").trim().slice(0, 30);

const staticDevPorts = new Set(["3000", "4173", "5173", "5500", "5501", "8080"]);
const isLocalDev =
  (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") &&
  staticDevPorts.has(window.location.port);
const API_BASE = isLocalDev ? "http://127.0.0.1:5000" : "";

const CART_KEY = `rme_cart_${restaurantId}`;
const LAST_ORDER_KEY = `rme_last_order_${restaurantId}`;
const NAME_KEY = "rme_customer_name";
const FINAL_STATUSES = ["completed", "cancelled"];

const state = {
  restaurant: null,
  items: [],
  cart: {},
  category: "ALL",
  search: "",
  trackTimer: null,
  clockTimer: null,
  lastStatus: null,
  orderCreatedAt: null,
  orderUpdatedAt: null,
};

const $ = (id) => document.getElementById(id);

async function call(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", Accept: "application/json" },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const err = new Error(data.error || `Request failed (${response.status})`);
    err.status = response.status;
    err.code = data.code;
    throw err;
  }
  return data;
}

function money(value) {
  const amount = Number(value || 0);
  const currency = (state.restaurant?.currency || "USD").toUpperCase();
  if (currency === "PKR" || currency === "RS") {
    return `Rs. ${amount.toLocaleString("en-PK", { maximumFractionDigits: 2 })}`;
  }
  try {
    return new Intl.NumberFormat("en-US", { style: "currency", currency }).format(amount);
  } catch {
    return `${currency} ${amount.toFixed(2)}`;
  }
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

// ---------------------------------------------------------------- cart state
function loadCart() {
  try {
    const saved = JSON.parse(localStorage.getItem(CART_KEY) || "{}");
    const valid = new Set(state.items.map((i) => i.id));
    state.cart = {};
    Object.entries(saved).forEach(([id, qty]) => {
      if (valid.has(id) && Number.isInteger(qty) && qty > 0) state.cart[id] = Math.min(qty, 50);
    });
  } catch {
    state.cart = {};
  }
}

function saveCart() {
  localStorage.setItem(CART_KEY, JSON.stringify(state.cart));
}

function cartTotals() {
  let count = 0;
  let total = 0;
  state.items.forEach((item) => {
    const qty = state.cart[item.id] || 0;
    count += qty;
    total += qty * item.price;
  });
  return { count, total };
}

function setQty(itemId, qty) {
  const next = Math.max(0, Math.min(50, qty));
  if (next === 0) delete state.cart[itemId];
  else state.cart[itemId] = next;
  saveCart();
  renderMenu();
  renderCartBar();
  if ($("co-cart-modal").open) renderCartModal();
}

// ------------------------------------------------------------------ menu UI
function renderCategories() {
  const nav = $("co-categories");
  nav.replaceChildren();
  const categories = ["ALL", ...Array.from(new Set(state.items.map((i) => i.category)))];
  categories.forEach((cat) => {
    const chip = el("button", `co-chip${state.category === cat ? " active" : ""}`, cat === "ALL" ? "All" : cat);
    chip.type = "button";
    chip.addEventListener("click", () => {
      state.category = cat;
      renderCategories();
      renderMenu();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
    nav.appendChild(chip);
  });
}

function stepper(item) {
  const qty = state.cart[item.id] || 0;
  const wrap = el("div", "co-stepper");
  if (qty === 0) {
    const add = el("button", "btn btn-primary btn-xs co-add-btn", "+ Add");
    add.type = "button";
    add.addEventListener("click", () => setQty(item.id, 1));
    wrap.appendChild(add);
    return wrap;
  }
  const minus = el("button", "", "−");
  minus.type = "button";
  minus.setAttribute("aria-label", `Remove one ${item.name}`);
  minus.addEventListener("click", () => setQty(item.id, qty - 1));
  const plus = el("button", "add", "+");
  plus.type = "button";
  plus.setAttribute("aria-label", `Add one ${item.name}`);
  plus.addEventListener("click", () => setQty(item.id, qty + 1));
  wrap.append(minus, el("span", "qty", String(qty)), plus);
  return wrap;
}

function renderMenu() {
  const container = $("co-menu");
  container.replaceChildren();
  const query = state.search.toLowerCase().trim();
  const terms = query ? query.split(/\s+/) : [];
  const visible = state.items.filter((item) => {
    const catOk = state.category === "ALL" || item.category === state.category;
    if (!catOk) return false;
    if (!terms.length) return true;
    const haystack = `${item.name} ${item.description} ${item.category}`.toLowerCase();
    return terms.every((t) => haystack.includes(t));
  });

  const status = $("co-status");
  if (visible.length === 0) {
    status.textContent = state.items.length ? "No dishes match your search." : "This menu is empty right now.";
    status.className = "co-status";
    status.hidden = false;
    return;
  }
  status.hidden = true;

  const grouped = new Map();
  visible.forEach((item) => {
    if (!grouped.has(item.category)) grouped.set(item.category, []);
    grouped.get(item.category).push(item);
  });

  grouped.forEach((items, category) => {
    items.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: "base" }));
    const section = el("section", "co-section");
    section.appendChild(el("h2", "", category));
    const grid = el("div", "co-grid");
    items.forEach((item) => {
      const row = el("div", "co-item");
      const info = el("div", "co-item-info");
      info.appendChild(el("div", "co-item-name", item.name));
      if (item.description) info.appendChild(el("div", "co-item-desc", item.description));
      info.appendChild(el("div", "co-item-price", money(item.price)));
      row.append(info, stepper(item));
      grid.appendChild(row);
    });
    section.appendChild(grid);
    container.appendChild(section);
  });
}

function renderCartBar() {
  const { count, total } = cartTotals();
  const bar = $("co-cart-bar");
  bar.hidden = count === 0;
  $("co-cart-count").textContent = String(count);
  $("co-cart-total").textContent = money(total);
}

// ------------------------------------------------------------------ checkout
function renderCartModal() {
  const lines = $("co-cart-lines");
  lines.replaceChildren();
  state.items.forEach((item) => {
    const qty = state.cart[item.id];
    if (!qty) return;
    const line = el("div", "co-cart-line");
    const info = el("div");
    info.appendChild(el("div", "name", item.name));
    info.appendChild(el("div", "sub", `${money(item.price)} × ${qty} = ${money(item.price * qty)}`));
    line.append(info, stepper(item));
    lines.appendChild(line);
  });
  $("co-cart-modal-total").textContent = money(cartTotals().total);
}

function showFormError(message) {
  const box = $("co-form-error");
  box.textContent = message || "";
  box.hidden = !message;
}

function addCopyRow(container, label, value) {
  const row = el("div", "co-payment-row");
  row.appendChild(el("span", "", label));
  const right = el("div");
  right.style.display = "flex";
  right.style.alignItems = "center";
  right.style.gap = "0.4rem";
  right.appendChild(el("strong", "", value));
  const btn = el("button", "co-copy-btn", "Copy");
  btn.type = "button";
  btn.addEventListener("click", () => {
    if (navigator.clipboard) navigator.clipboard.writeText(value).catch(() => {});
    btn.textContent = "Copied!";
    setTimeout(() => { btn.textContent = "Copy"; }, 1500);
  });
  right.appendChild(btn);
  row.appendChild(right);
  container.appendChild(row);
}

function renderPaymentInfo() {
  const box = $("co-payment-info");
  const detailsEl = $("co-payment-details");
  if (!box || !detailsEl) return;
  const method = $("co-payment")?.value || "cash";
  if (method !== "bank_transfer" && method !== "easypaisa_jazzcash") {
    box.hidden = true;
    return;
  }
  box.hidden = false;
  detailsEl.replaceChildren();
  const pd = state.restaurant?.payment_details || {};
  const { total } = cartTotals();

  detailsEl.appendChild(el("div", "co-payment-info-title",
    method === "bank_transfer"
      ? `Transfer ${money(total)} to Bank Account:`
      : `Send ${money(total)} via Mobile Wallet:`
  ));

  let hasDetails = false;
  if (method === "bank_transfer") {
    if (pd.bank_name) { addCopyRow(detailsEl, "Bank", pd.bank_name); hasDetails = true; }
    if (pd.account_title) { addCopyRow(detailsEl, "Title", pd.account_title); hasDetails = true; }
    if (pd.account_number) { addCopyRow(detailsEl, "Account #", pd.account_number); hasDetails = true; }
    if (pd.iban) { addCopyRow(detailsEl, "IBAN", pd.iban); hasDetails = true; }
  } else {
    if (pd.wallet_provider) { addCopyRow(detailsEl, "Wallet", pd.wallet_provider); hasDetails = true; }
    if (pd.wallet_title) { addCopyRow(detailsEl, "Title", pd.wallet_title); hasDetails = true; }
    if (pd.wallet_number) { addCopyRow(detailsEl, "Number", pd.wallet_number); hasDetails = true; }
  }

  if (!hasDetails) {
    detailsEl.appendChild(el("p", "co-payment-note",
      "Account details are not configured yet — please ask the cashier/waiter for the account number before transferring."
    ));
  }
  if (pd.instructions) {
    detailsEl.appendChild(el("p", "co-payment-note", pd.instructions));
  }
}

function openCart() {
  if (cartTotals().count === 0) return;
  showFormError("");
  $("co-table").value = $("co-table").value || tableFromQr;
  $("co-name").value = $("co-name").value || localStorage.getItem(NAME_KEY) || "";
  renderCartModal();
  renderPaymentInfo();
  $("co-cart-modal").showModal();
}

async function placeOrder(event) {
  event.preventDefault();
  showFormError("");

  const name = $("co-name").value.trim();
  const table = $("co-table").value.trim();
  const phone = $("co-phone").value.trim();
  const payment = $("co-payment")?.value || "cash";
  const paymentRef = $("co-payment-ref")?.value.trim() || "";
  const notes = $("co-notes").value.trim();
  const items = Object.entries(state.cart).map(([menu_item_id, quantity]) => ({ menu_item_id, quantity }));

  if (items.length === 0) return showFormError("Your cart is empty.");
  if (!name) return showFormError("Please enter your name.");
  if (!table && !phone) return showFormError("Enter your table number, or a phone number if you are not at a table.");

  const button = $("co-place-order");
  button.disabled = true;
  button.textContent = "Placing order…";
  try {
    const res = await call(`/api/v1/public/restaurants/${encodeURIComponent(restaurantId)}/orders`, {
      method: "POST",
      body: JSON.stringify({
        customer_name: name,
        table_number: table || null,
        customer_phone: phone || null,
        payment_method: payment,
        payment_ref: paymentRef || null,
        notes: notes || null,
        items,
      }),
    });
    localStorage.setItem(NAME_KEY, name);
    localStorage.setItem(LAST_ORDER_KEY, res.order.id);
    state.cart = {};
    saveCart();
    $("co-cart-modal").close();
    $("co-notes").value = "";
    if ($("co-payment-ref")) $("co-payment-ref").value = "";
    renderMenu();
    renderCartBar();
    showSuccess(res.order);
  } catch (err) {
    if (err.code === "ITEMS_UNAVAILABLE") {
      showFormError(err.message);
      await loadMenu(false);
      renderCartModal();
    } else {
      showFormError(err.message || "Could not place your order. Please try again.");
    }
  } finally {
    button.disabled = false;
    button.textContent = "Place Order";
  }
}

// ------------------------------------------------------- confirmation/tracking
function formatClock(isoStr) {
  if (!isoStr) return "";
  const d = new Date(isoStr);
  if (isNaN(d.getTime())) return "";
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function formatElapsed(isoStr) {
  if (!isoStr) return "";
  const ms = Date.now() - new Date(isoStr).getTime();
  if (isNaN(ms) || ms < 0) return "";
  const secs = Math.floor(ms / 1000);
  const mins = Math.floor(secs / 60);
  const rem = secs % 60;
  return mins > 0 ? `${mins}m ${rem}s` : `${rem}s`;
}

function renderTimeInfo(status) {
  const elInfo = $("co-time-info");
  if (!elInfo) return;
  const placed = formatClock(state.orderCreatedAt);
  const updated = formatClock(state.orderUpdatedAt);
  const elapsed = formatElapsed(state.orderCreatedAt);

  const parts = [];
  if (placed) parts.push(`Placed: ${placed}`);
  if (status !== "pending" && updated) {
    const label = status === "accepted" ? "Accepted"
      : status === "preparing" ? "Preparing since"
      : status === "ready" ? "Ready at"
      : status === "completed" ? "Completed at"
      : status === "cancelled" ? "Cancelled at"
      : "Updated";
    parts.push(`${label}: ${updated}`);
  }
  if (elapsed && !FINAL_STATUSES.includes(status)) {
    parts.push(`Elapsed: ${elapsed}`);
  }
  elInfo.textContent = parts.join("  ·  ");
}

function notifyCustomerChime(status = "accepted") {
  try {
    if (navigator.vibrate) {
      if (status === "ready") {
        navigator.vibrate([250, 100, 250, 100, 350]);
      } else {
        navigator.vibrate([150, 80, 150]);
      }
    }

    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    if (!state.audioCtx) state.audioCtx = new AudioCtx();
    const ctx = state.audioCtx;
    if (ctx.state === "suspended") ctx.resume().catch(() => {});

    const now = ctx.currentTime;
    const playTone = (freq, offset, duration, gainLevel = 0.3) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(freq, now + offset);
      gain.gain.setValueAtTime(gainLevel, now + offset);
      gain.gain.exponentialRampToValueAtTime(0.001, now + offset + duration);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now + offset);
      osc.stop(now + offset + duration);
    };

    if (status === "accepted") {
      // 🔔 Order Confirmed Ding-Ding (E5 -> A5)
      playTone(659.25, 0.0, 0.22);
      playTone(880.00, 0.18, 0.38);
    } else if (status === "preparing") {
      // 👨‍🍳 Kitchen Cooking Ding-Dong (C5 -> G5)
      playTone(523.25, 0.0, 0.22);
      playTone(783.99, 0.18, 0.38);
    } else if (status === "ready") {
      // 🎉 Celebratory Ready Chime (C5 -> E5 -> G5 -> C6)
      playTone(523.25, 0.0, 0.14);
      playTone(659.25, 0.12, 0.14);
      playTone(783.99, 0.24, 0.18);
      playTone(1046.50, 0.40, 0.55);
    } else if (status === "completed") {
      // ✨ Order Completed Chime (G5 -> C5)
      playTone(783.99, 0.0, 0.22);
      playTone(523.25, 0.18, 0.38);
    } else if (status === "cancelled") {
      // ⚠️ Cancelled low tone alert
      playTone(440.0, 0.0, 0.22);
      playTone(329.6, 0.18, 0.38);
    } else {
      playTone(880, 0.0, 0.3);
    }
  } catch (_) {
    /* audio/vibration not available */
  }
}

const PAYMENT_LABELS = {
  cash: "💵 Cash",
  card: "💳 Card",
  easypaisa_jazzcash: "📱 JazzCash / Easypaisa",
  bank_transfer: "🏦 Bank Transfer",
};

function updateActiveOrderBar(order) {
  const bar = $("co-active-order-bar");
  if (!bar) return;
  if (!order || FINAL_STATUSES.includes(order.status)) {
    bar.hidden = true;
    return;
  }
  const codeEl = $("co-active-order-code");
  const statusEl = $("co-active-order-status");
  if (codeEl) codeEl.textContent = `#${order.code || "---"}`;
  if (statusEl) {
    statusEl.textContent = order.status;
    statusEl.className = `co-status-pill ${order.status}`;
  }
  bar.hidden = false;
}

function showSuccess(order) {
  state.lastStatus = order.status;
  state.orderCreatedAt = order.created_at || new Date().toISOString();
  state.orderUpdatedAt = order.updated_at || state.orderCreatedAt;

  $("co-success-code").textContent = order.code;
  $("co-success-total").textContent = money(order.total);
  const tableBadge = $("co-success-table");
  if (tableBadge) {
    if (order.table_number) {
      tableBadge.textContent = `Table ${order.table_number}`;
      tableBadge.hidden = false;
    } else {
      tableBadge.textContent = "Takeaway";
      tableBadge.hidden = false;
    }
  }
  const payBadge = $("co-success-payment");
  if (payBadge) {
    const label = PAYMENT_LABELS[order.payment_method] || PAYMENT_LABELS.cash;
    payBadge.textContent = order.payment_ref ? `${label} (Ref: ${order.payment_ref})` : label;
    payBadge.hidden = false;
  }
  const lines = $("co-success-lines");
  lines.replaceChildren();
  (order.items || []).forEach((item) => {
    const row = el("div");
    row.append(el("span", "", `${item.quantity} × ${item.name}`), el("span", "", money(item.line_total)));
    lines.appendChild(row);
  });
  setStatus(order.status, order);
  updateActiveOrderBar(order);
  const modal = $("co-success-modal");
  if (!modal.open) modal.showModal();
  startTracking(order.id);
}

function setStatus(status, orderData = null) {
  if (orderData?.created_at) state.orderCreatedAt = orderData.created_at;
  if (orderData?.updated_at) state.orderUpdatedAt = orderData.updated_at;

  const prev = state.lastStatus;
  if (prev && prev !== status) {
    notifyCustomerChime(status);
  }
  state.lastStatus = status;

  const pill = $("co-success-status");
  pill.textContent = status;
  pill.className = `co-status-pill ${status}`;
  const titles = {
    pending: "Order placed!",
    accepted: "Order Confirmed!",
    preparing: "Being prepared",
    ready: "Your order is ready!",
    completed: "Order completed",
    cancelled: "Order cancelled",
  };
  $("co-success-title").textContent = titles[status] || "Order update";

  const banner = $("co-confirm-banner");
  if (banner) {
    const updatedStr = formatClock(state.orderUpdatedAt);
    const timeSuffix = updatedStr ? ` at ${updatedStr}` : "";
    if (status === "accepted") {
      banner.textContent = `✓ Confirmed by restaurant${timeSuffix}! Your order is in the queue.`;
      banner.className = "co-confirm-banner";
      banner.hidden = false;
    } else if (status === "preparing") {
      banner.textContent = `👨‍🍳 Kitchen is preparing your order${timeSuffix}.`;
      banner.className = "co-confirm-banner";
      banner.hidden = false;
    } else if (status === "ready") {
      banner.textContent = `🍽️ Your order is READY${timeSuffix}!`;
      banner.className = "co-confirm-banner";
      banner.hidden = false;
    } else if (status === "completed") {
      banner.textContent = `✓ Order served / completed${timeSuffix}. Thank you!`;
      banner.className = "co-confirm-banner";
      banner.hidden = false;
    } else if (status === "cancelled") {
      banner.textContent = `✕ Order was cancelled${timeSuffix}. Please ask the staff.`;
      banner.className = "co-confirm-banner cancelled";
      banner.hidden = false;
    } else {
      banner.hidden = true;
    }
  }

  const stepOrder = ["pending", "accepted", "preparing", "ready"];
  const activeIdx = status === "completed" ? 3 : stepOrder.indexOf(status);
  document.querySelectorAll("#co-progress .co-step").forEach((stepEl, idx) => {
    stepEl.classList.toggle("done", status !== "cancelled" && idx <= activeIdx);
  });

  renderTimeInfo(status);

  const currentCode = orderData?.code || $("co-success-code")?.textContent || "";
  updateActiveOrderBar({ code: currentCode, status });
}

function startTracking(orderId) {
  clearInterval(state.trackTimer);
  clearInterval(state.clockTimer);
  const poll = async () => {
    try {
      const res = await call(`/api/v1/public/orders/${encodeURIComponent(orderId)}`);
      setStatus(res.order.status, res.order);
      if (FINAL_STATUSES.includes(res.order.status)) {
        clearInterval(state.trackTimer);
        clearInterval(state.clockTimer);
        localStorage.removeItem(LAST_ORDER_KEY);
        updateActiveOrderBar(null);
      }
    } catch {
      /* transient network error: keep polling */
    }
  };
  state.trackTimer = setInterval(poll, 2500);
  state.clockTimer = setInterval(() => {
    if ($("co-success-modal")?.open) renderTimeInfo(state.lastStatus || "pending");
  }, 1000);
}

async function resumeTrackedOrder() {
  const orderId = localStorage.getItem(LAST_ORDER_KEY);
  if (!orderId) return;
  try {
    const res = await call(`/api/v1/public/orders/${encodeURIComponent(orderId)}`);
    if (FINAL_STATUSES.includes(res.order.status)) {
      localStorage.removeItem(LAST_ORDER_KEY);
      return;
    }
    showSuccess(res.order);
  } catch {
    localStorage.removeItem(LAST_ORDER_KEY);
  }
}

// -------------------------------------------------------------------- startup
async function loadMenu(showLoading = true) {
  const status = $("co-status");
  if (showLoading) {
    status.textContent = "Loading menu…";
    status.className = "co-status";
    status.hidden = false;
  }
  const res = await call(`/api/v1/public/restaurants/${encodeURIComponent(restaurantId)}/menu`);
  state.restaurant = res.restaurant;
  state.items = res.items;
  document.title = `${res.restaurant.name} | Order Online`;
  $("co-restaurant-name").textContent = res.restaurant.name;
  $("co-search").hidden = false;
  loadCart();
  renderCategories();
  renderMenu();
  renderCartBar();
}

function bindEvents() {
  $("co-cart-bar").addEventListener("click", openCart);
  $("co-cart-close").addEventListener("click", () => $("co-cart-modal").close());
  $("co-payment")?.addEventListener("change", renderPaymentInfo);
  $("co-checkout-form").addEventListener("submit", placeOrder);
  $("co-search").addEventListener("input", (e) => {
    state.search = e.target.value || "";
    if (state.search.trim() && state.category !== "ALL") {
      state.category = "ALL";
      renderCategories();
    }
    renderMenu();
  });
  $("co-close-success")?.addEventListener("click", () => {
    $("co-success-modal").close();
  });
  $("co-view-active-order")?.addEventListener("click", async () => {
    const id = localStorage.getItem(LAST_ORDER_KEY);
    if (!id) return;
    try {
      const res = await call(`/api/v1/public/orders/${encodeURIComponent(id)}`);
      showSuccess(res.order);
    } catch {
      /* ignore */
    }
  });
  $("co-refresh-status")?.addEventListener("click", async () => {
    const id = localStorage.getItem(LAST_ORDER_KEY);
    if (!id) return;
    const btn = $("co-refresh-status");
    if (btn) { btn.disabled = true; btn.textContent = "Checking…"; }
    try {
      const res = await call(`/api/v1/public/orders/${encodeURIComponent(id)}`);
      setStatus(res.order.status, res.order);
    } catch {
      /* ignore transient errors */
    } finally {
      if (btn) { btn.disabled = false; btn.textContent = "↻ Refresh Status"; }
    }
  });
  $("co-new-order").addEventListener("click", () => {
    clearInterval(state.trackTimer);
    clearInterval(state.clockTimer);
    localStorage.removeItem(LAST_ORDER_KEY);
    updateActiveOrderBar(null);
    $("co-success-modal").close();
  });
  $("co-success-modal").addEventListener("close", () => {
    // Pause per-second elapsed clock when modal is hidden, but keep status polling alive
    // so the persistent #co-active-order-bar continues updating and playing status chimes!
    if (!$("co-success-modal").open) {
      clearInterval(state.clockTimer);
    }
  });

  $("co-brand-home")?.addEventListener("click", (e) => {
    e.preventDefault();
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  $("co-footer-top")?.addEventListener("click", (e) => {
    e.preventDefault();
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  $("co-footer-cart")?.addEventListener("click", (e) => {
    e.preventDefault();
    if (cartTotals().count > 0) {
      openCart();
    } else {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  });

  $("co-footer-track")?.addEventListener("click", async (e) => {
    e.preventDefault();
    const id = localStorage.getItem(LAST_ORDER_KEY);
    if (!id) {
      window.scrollTo({ top: 0, behavior: "smooth" });
      return;
    }
    try {
      const res = await call(`/api/v1/public/orders/${encodeURIComponent(id)}`);
      showSuccess(res.order);
    } catch {
      /* ignore */
    }
  });

  // Unlock audio context on any screen interaction so browser allows instant chime alerts
  ["click", "touchstart"].forEach((evt) => {
    document.addEventListener(evt, () => {
      try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!state.audioCtx && AudioCtx) state.audioCtx = new AudioCtx();
        if (state.audioCtx && state.audioCtx.state === "suspended") {
          state.audioCtx.resume().catch(() => {});
        }
      } catch (_) {}
    }, { passive: true });
  });
}

async function init() {
  bindEvents();
  if (tableFromQr) {
    const badge = $("co-table-badge");
    badge.textContent = `Table ${tableFromQr}`;
    badge.hidden = false;
    $("co-table").value = tableFromQr;
  }

  if (!/^[0-9a-f-]{36}$/i.test(restaurantId)) {
    const status = $("co-status");
    status.textContent = "This QR code is invalid. Please ask the staff for help.";
    status.className = "co-status error";
    $("co-restaurant-name").textContent = "Menu unavailable";
    return;
  }

  try {
    await loadMenu();
    await resumeTrackedOrder();
  } catch (err) {
    const status = $("co-status");
    status.textContent = err.status === 404
      ? "Restaurant not found. Please ask the staff for help."
      : "Could not load the menu. Check your connection and refresh.";
    status.className = "co-status error";
    $("co-restaurant-name").textContent = "Menu unavailable";
  }
}

init();

