/**
 * Restaurant Money Engine - Main Application Coordinator
 * Handles secure manual authentication, responsive navigation (desktop tabs + mobile drawer),
 * dynamic tenant links, health monitoring, and legal dialogs.
 */

import { api, showToast } from "./api.js";
import { dashboard } from "./dashboard.js";
import { matrix } from "./matrix.js";
import { menu } from "./menu.js";
import { orders } from "./orders.js";
import { simulation } from "./simulation.js";

document.addEventListener("DOMContentLoaded", async () => {
  setupTabs();
  setupMobileDrawer();
  setupQuickLinks();
  setupHealthCheck();
  setupAuthModal();
  setupDialogLightDismiss();

  // Bind domain module events
  dashboard.bindEvents();
  matrix.bindEvents();
  menu.bindEvents();
  simulation.bindEvents();
  orders.bindEvents();

  // Verify existing authenticated session or prompt manual sign-in
  await initializeSession();
});

const MANAGEMENT_ROLES = new Set(["owner", "admin", "manager"]);

function isManagementRole(role) {
  return MANAGEMENT_ROLES.has(String(role || "").toLowerCase());
}

function setWorkspaceLocked(locked) {
  const mainEl = document.getElementById("workspace-main");
  if (mainEl) {
    mainEl.classList.toggle("workspace-locked", Boolean(locked));
  }
}

function applyRoleNavigationVisibility(role) {
  const canManage = isManagementRole(role);
  const mgmtTabs = new Set(["tab-overview", "tab-matrix", "tab-recipes", "tab-simulation"]);

  document.querySelectorAll(".nav-tab-btn, .drawer-nav-btn[data-tab]").forEach((btn) => {
    const tabId = btn.getAttribute("data-tab");
    if (mgmtTabs.has(tabId)) {
      btn.hidden = !canManage;
    }
  });

  if (!canManage) {
    activateTab("tab-orders");
  }
}

async function initializeSession() {
  updateAuthHeaderUI();

  // Always verify session with the backend (/api/v1/auth/me) so HttpOnly cookie
  // sessions persist across reloads without storing JWTs in localStorage.
  try {
    const me = await api.get("/api/v1/auth/me");
    if (me && me.user && me.restaurant) {
      api.setSession({
        user: me.user,
        restaurant: me.restaurant
      });
      setWorkspaceLocked(false);
      updateAuthHeaderUI();
      applyRoleNavigationVisibility(me.user.role);
      await reloadAllModules(me.user.role);
      return;
    }
  } catch {
    /* unauthenticated or expired cookie */
  }

  api.clearSession();
  setWorkspaceLocked(true);
  updateAuthHeaderUI();
  resetAllViews();
  const authModal = document.getElementById("auth-modal");
  if (authModal && !authModal.open) {
    authModal.showModal();
  }
}

async function reloadAllModules(role = api.getUser()?.role) {
  if (isManagementRole(role)) {
    await Promise.all([
      dashboard.loadFinancials(),
      matrix.loadMatrix(),
      menu.loadMenu(),
      orders.loadOrders(),
      orders.loadPaymentSettings(),
      simulation.runSimulation()
    ]);
  } else {
    // Cashier / operations roles only load permitted operational endpoints
    await Promise.all([
      menu.loadMenu(),
      orders.loadOrders(),
      orders.loadPaymentSettings()
    ]);
  }
}

function resetAllViews() {
  dashboard.reset();
  matrix.reset();
  menu.reset();
  orders.reset();
  simulation.reset();
}

function updateAuthHeaderUI() {
  const restLabel = document.getElementById("active-restaurant-label");
  const drawerRestLabel = document.getElementById("drawer-restaurant-label");
  const clearBtn = document.getElementById("btn-clear-token");
  const drawerSignoutBtn = document.getElementById("drawer-signout-btn");
  const openBtn = document.getElementById("btn-open-auth-modal");
  const sessionBanner = document.getElementById("auth-session-banner");
  const footerCurrency = document.getElementById("footer-currency-label");

  const isAuth = api.isAuthenticated();
  const user = api.getUser();
  const restaurant = api.getRestaurant();

  const workspaceText = isAuth && restaurant
    ? `${restaurant.name} (${restaurant.currency || "PKR"})`
    : "Sign in required";

  if (restLabel) restLabel.textContent = workspaceText;
  if (drawerRestLabel) drawerRestLabel.textContent = workspaceText;

  if (clearBtn) clearBtn.style.display = isAuth ? "inline-flex" : "none";
  if (drawerSignoutBtn) drawerSignoutBtn.hidden = !isAuth;

  if (openBtn) {
    openBtn.textContent = isAuth ? "Account" : "Sign In";
  }

  if (sessionBanner) {
    if (isAuth && user && restaurant) {
      sessionBanner.textContent = `Signed in as ${user.email || "user"} (${user.role || "member"}) · ${restaurant.name}`;
      sessionBanner.hidden = false;
    } else {
      sessionBanner.textContent = "";
      sessionBanner.hidden = true;
    }
  }

  if (footerCurrency) {
    const cur = (restaurant?.currency || "PKR").toUpperCase();
    footerCurrency.textContent = cur === "PKR" ? "Pakistani Rupee (PKR)" : cur;
  }

  // Update dynamic tenant-scoped links (never include JWT tokens in URLs)
  const rid = isAuth && restaurant?.id ? encodeURIComponent(restaurant.id) : "";
  const ledHref = rid ? `led.html?r=${rid}` : "#";
  const orderHref = rid ? `order.html?r=${rid}` : "#";

  for (const id of ["nav-led-link", "drawer-led-link", "footer-kds-link"]) {
    const el = document.getElementById(id);
    if (el) {
      el.setAttribute("href", ledHref);
      el.dataset.tenantReady = rid ? "1" : "0";
    }
  }
  for (const id of ["nav-guest-menu-link", "drawer-guest-menu-link"]) {
    const el = document.getElementById(id);
    if (el) {
      el.setAttribute("href", orderHref);
      el.dataset.tenantReady = rid ? "1" : "0";
    }
  }
}

export function activateTab(targetId, { scrollTop = false } = {}) {
  const tabButtons = document.querySelectorAll(".nav-tab-btn");
  const drawerButtons = document.querySelectorAll(".drawer-nav-btn[data-tab]");
  const tabPanels = document.querySelectorAll(".tab-panel");

  tabButtons.forEach((b) => {
    const isMatch = b.getAttribute("data-tab") === targetId;
    b.classList.toggle("active", isMatch);
    if (isMatch) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  });

  drawerButtons.forEach((b) => {
    const isMatch = b.getAttribute("data-tab") === targetId;
    b.classList.toggle("active", isMatch);
    if (isMatch) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  });

  tabPanels.forEach((p) => p.classList.toggle("active", p.id === targetId));

  if (scrollTop) {
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
}

function setupTabs() {
  document.querySelectorAll(".nav-tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-tab");
      if (targetId) activateTab(targetId);
    });
  });

  // Clickable brand logo/title jumps to Financial Health overview
  document.getElementById("btn-brand-home")?.addEventListener("click", (e) => {
    e.preventDefault();
    activateTab("tab-overview", { scrollTop: true });
  });

  // Footer navigation links
  document.querySelectorAll(".footer-tab-link[data-go-tab]").forEach((link) => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      const targetTab = link.getAttribute("data-go-tab");
      if (targetTab) activateTab(targetTab, { scrollTop: true });
    });
  });

  // Legal Modals (Privacy Policy & Terms of Service)
  const privacyModal = document.getElementById("modal-privacy-policy");
  const termsModal = document.getElementById("modal-terms-of-service");

  document.getElementById("link-privacy-policy")?.addEventListener("click", (e) => {
    e.preventDefault();
    privacyModal?.showModal();
  });
  document.getElementById("btn-close-privacy")?.addEventListener("click", () => privacyModal?.close());
  document.getElementById("btn-ack-privacy")?.addEventListener("click", () => privacyModal?.close());

  document.getElementById("link-terms-of-service")?.addEventListener("click", (e) => {
    e.preventDefault();
    termsModal?.showModal();
  });
  document.getElementById("btn-close-terms")?.addEventListener("click", () => termsModal?.close());
  document.getElementById("btn-ack-terms")?.addEventListener("click", () => termsModal?.close());
}

function setupMobileDrawer() {
  const openBtn = document.getElementById("btn-mobile-menu");
  const drawer = document.getElementById("mobile-nav-drawer");
  const closeBtn = document.getElementById("btn-close-mobile-drawer");
  if (!openBtn || !drawer) return;

  const openDrawer = () => {
    if (!drawer.open) {
      drawer.showModal();
      openBtn.setAttribute("aria-expanded", "true");
    }
  };

  const closeDrawer = () => {
    if (drawer.open) {
      drawer.close();
    }
  };

  openBtn.addEventListener("click", openDrawer);
  closeBtn?.addEventListener("click", closeDrawer);

  drawer.addEventListener("close", () => {
    openBtn.setAttribute("aria-expanded", "false");
  });

  // Light-dismiss when clicking backdrop outside the drawer sheet
  drawer.addEventListener("click", (e) => {
    const sheet = drawer.querySelector(".mobile-drawer-sheet");
    if (sheet && !sheet.contains(e.target)) {
      closeDrawer();
    }
  });

  // Drawer tab buttons switch view and close drawer
  drawer.querySelectorAll(".drawer-nav-btn[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-tab");
      closeDrawer();
      if (targetId) activateTab(targetId, { scrollTop: true });
    });
  });

  // Drawer Account button
  document.getElementById("drawer-account-btn")?.addEventListener("click", () => {
    closeDrawer();
    document.getElementById("auth-modal")?.showModal();
  });

  // Drawer Sign Out button
  document.getElementById("drawer-signout-btn")?.addEventListener("click", () => {
    closeDrawer();
    performSignOut();
  });
}

function setupQuickLinks() {
  const guardIds = [
    "nav-led-link",
    "drawer-led-link",
    "footer-kds-link",
    "nav-guest-menu-link",
    "drawer-guest-menu-link"
  ];
  guardIds.forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener("click", (e) => {
      if (el.dataset.tenantReady !== "1") {
        e.preventDefault();
        showToast("Please sign in first to open your restaurant's live screen.", "info");
        document.getElementById("auth-modal")?.showModal();
      } else {
        const drawer = document.getElementById("mobile-nav-drawer");
        if (drawer?.open) drawer.close();
      }
    });
  });
}

function setupDialogLightDismiss() {
  // Progressive light-dismiss on backdrop click for standard app modals
  document.querySelectorAll("dialog.app-modal").forEach((dialog) => {
    let pressedOutside = false;
    const isOutside = (e) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    dialog.addEventListener("pointerdown", (e) => {
      pressedOutside = isOutside(e);
    });
    dialog.addEventListener("pointerup", (e) => {
      if (pressedOutside && isOutside(e) && dialog.open) {
        dialog.close();
      }
      pressedOutside = false;
    });
  });
}

// Background health check polling
async function setupHealthCheck() {
  const dot = document.getElementById("header-health-dot");
  const label = document.getElementById("header-health-text");
  const drawerDot = document.getElementById("drawer-health-dot");
  const drawerLabel = document.getElementById("drawer-health-text");
  const footerStatus = document.getElementById("footer-api-status");

  async function check() {
    try {
      const res = await api.get("/health");
      if (res && res.status === "healthy") {
        if (dot) dot.className = "indicator-dot online";
        if (label) label.textContent = "API Online";
        if (drawerDot) drawerDot.className = "indicator-dot online";
        if (drawerLabel) drawerLabel.textContent = `API Online (${res.environment || "live"})`;
        if (footerStatus) {
          footerStatus.textContent = "Operational";
          footerStatus.style.color = "var(--emerald)";
        }
        return true;
      }
      if (dot) dot.className = "indicator-dot offline";
      if (label) label.textContent = "API Degraded";
      if (drawerDot) drawerDot.className = "indicator-dot offline";
      if (drawerLabel) drawerLabel.textContent = "API Degraded";
      if (footerStatus) {
        footerStatus.textContent = "Degraded";
        footerStatus.style.color = "var(--brand-gold)";
      }
      return false;
    } catch {
      if (dot) dot.className = "indicator-dot offline";
      if (label) label.textContent = "API Offline";
      if (drawerDot) drawerDot.className = "indicator-dot offline";
      if (drawerLabel) drawerLabel.textContent = "Backend Offline";
      if (footerStatus) {
        footerStatus.textContent = "Offline";
        footerStatus.style.color = "var(--rose)";
      }
      return false;
    }
  }

  check();
  setInterval(check, 30000);

  const handleManualPing = async () => {
    if (label) label.textContent = "Checking...";
    const healthy = await check();
    showToast(
      healthy ? "API connection verified!" : "Backend API is unreachable.",
      healthy ? "success" : "error"
    );
  };

  document.getElementById("btn-refresh-health")?.addEventListener("click", handleManualPing);
  document.getElementById("drawer-refresh-health")?.addEventListener("click", handleManualPing);
}

async function performSignOut() {
  try {
    await api.post("/api/v1/auth/logout", {});
  } catch {
    /* best-effort server revocation & cookie clearing */
  }
  api.clearSession();
  setWorkspaceLocked(true);
  updateAuthHeaderUI();
  resetAllViews();
  const authModal = document.getElementById("auth-modal");
  if (authModal?.open) authModal.close();
  showToast("Signed out of restaurant workspace.", "info");
}

// Secure manual Supabase Auth modal (Login, Signup & Password Reset)
function setupAuthModal() {
  const authBtn = document.getElementById("btn-open-auth-modal");
  const lockAuthBtn = document.getElementById("btn-lock-open-auth");
  const authModal = document.getElementById("auth-modal");
  const closeBtn = document.getElementById("btn-close-auth-modal");
  const form = document.getElementById("auth-form");
  const clearBtn = document.getElementById("btn-clear-token");

  const modeLoginBtn = document.getElementById("btn-mode-login");
  const modeSignupBtn = document.getElementById("btn-mode-signup");
  const modeResetBtn = document.getElementById("btn-mode-reset");
  const headingEl = document.getElementById("auth-modal-heading");
  const restGroupEl = document.getElementById("auth-restaurant-group");
  const restInputEl = document.getElementById("auth-restaurant-name");
  const currencyGroupEl = document.getElementById("auth-currency-group");
  const currencyInputEl = document.getElementById("auth-currency-select");
  const emailInputEl = document.getElementById("auth-email-input");
  const passwordGroupEl = document.getElementById("auth-password-group");
  const passwordInputEl = document.getElementById("auth-password-input");
  const forgotRowEl = document.getElementById("auth-forgot-row");
  const submitBtnEl = document.getElementById("btn-submit-auth");

  let mode = "login"; // "login" | "signup" | "reset"

  const setMode = (nextMode) => {
    mode = nextMode;
    const isSignup = mode === "signup";
    const isReset = mode === "reset";

    if (headingEl) {
      headingEl.textContent = isReset
        ? "Reset Account Password"
        : isSignup
          ? "Create Restaurant Account"
          : "Restaurant Account Sign In";
    }
    if (restGroupEl) restGroupEl.style.display = isSignup ? "block" : "none";
    if (currencyGroupEl) currencyGroupEl.style.display = isSignup ? "block" : "none";
    if (restInputEl) restInputEl.required = isSignup;

    if (passwordGroupEl) passwordGroupEl.style.display = isReset ? "none" : "block";
    if (passwordInputEl) {
      passwordInputEl.required = !isReset;
      passwordInputEl.minLength = isSignup ? 8 : 6;
      passwordInputEl.setAttribute("autocomplete", isSignup ? "new-password" : "current-password");
    }
    if (forgotRowEl) forgotRowEl.style.display = mode === "login" ? "block" : "none";

    if (submitBtnEl) {
      submitBtnEl.textContent = isReset
        ? "Send Reset Link"
        : isSignup
          ? "Create Account & Sign In"
          : "Sign In";
    }
    if (modeLoginBtn) {
      modeLoginBtn.className = `btn ${mode === "login" ? "btn-primary" : "btn-secondary"} btn-xs`;
    }
    if (modeSignupBtn) {
      modeSignupBtn.className = `btn ${isSignup ? "btn-primary" : "btn-secondary"} btn-xs`;
    }
  };

  modeLoginBtn?.addEventListener("click", () => setMode("login"));
  modeSignupBtn?.addEventListener("click", () => setMode("signup"));
  modeResetBtn?.addEventListener("click", () => setMode("reset"));

  updateAuthHeaderUI();

  const openModalHandler = () => {
    updateAuthHeaderUI();
    authModal?.showModal();
  };
  authBtn?.addEventListener("click", openModalHandler);
  lockAuthBtn?.addEventListener("click", openModalHandler);
  closeBtn?.addEventListener("click", () => authModal?.close());

  window.addEventListener("rme:unauthorized", () => {
    api.clearSession();
    setWorkspaceLocked(true);
    updateAuthHeaderUI();
    resetAllViews();
    if (authModal && !authModal.open) {
      authModal.showModal();
    }
  });

  if (form) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const email = (emailInputEl?.value || "").trim();
      const password = passwordInputEl?.value || "";
      const restaurantName = (restInputEl?.value || "").trim();
      const currency = (currencyInputEl?.value || "PKR").trim().toUpperCase();

      if (submitBtnEl) submitBtnEl.disabled = true;

      try {
        if (mode === "reset") {
          const res = await api.post("/api/v1/auth/forgot-password", { email });
          showToast(
            res.message || "If an account exists for that email, a password reset link has been sent.",
            "info"
          );
          setMode("login");
          return;
        }

        const endpoint = mode === "signup" ? "/api/v1/auth/signup" : "/api/v1/auth/login";
        const payload = mode === "signup"
          ? { email, password, restaurant_name: restaurantName, currency }
          : { email, password };

        const res = await api.post(endpoint, payload);
        api.setSession({
          access_token: res.access_token,
          user: res.user,
          restaurant: res.restaurant
        });

        setWorkspaceLocked(false);
        updateAuthHeaderUI();
        applyRoleNavigationVisibility(res.user?.role);
        form.reset();
        setMode("login");
        authModal?.close();

        showToast(
          mode === "signup"
            ? `Workspace '${res.restaurant?.name}' created!`
            : `Signed in to '${res.restaurant?.name}'!`,
          "success"
        );

        await reloadAllModules(res.user?.role);
      } catch (err) {
        showToast(err.message || "Authentication failed", "error");
      } finally {
        if (submitBtnEl) submitBtnEl.disabled = false;
      }
    });
  }

  clearBtn?.addEventListener("click", performSignOut);
}
