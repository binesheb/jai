let accessToken = null;
let currentUser = null;
let currentOrganization = null;
let organizations = [];

const $ = (selector) => document.querySelector(selector);
const authView = $("#auth-view");
const appView = $("#app-view");
const authMessage = $("#auth-message");
const appMessage = $("#app-message");

function notify(target, message, isError = false) {
  target.textContent = message || "";
  target.classList.toggle("error", Boolean(isError && message));
  target.classList.toggle("success", Boolean(!isError && message));
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[char]);
}

async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  if (currentOrganization) headers.set("X-Organization-ID", currentOrganization.id);
  if (options.body && !(options.body instanceof FormData) && typeof options.body === "object") {
    headers.set("Content-Type", "application/json");
    options.body = JSON.stringify(options.body);
  }
  const response = await fetch(path, { ...options, headers });
  const body = response.status === 204 ? null : await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body?.detail || `Request failed (${response.status})`);
  return body;
}

function showAuth(tab = "login") {
  authView.hidden = false;
  appView.hidden = true;
  document.querySelectorAll("[data-auth-tab]").forEach((button) => {
    button.classList.toggle("active", button.dataset.authTab === tab);
  });
  $("#login-panel").hidden = tab !== "login";
  $("#setup-panel").hidden = tab !== "setup";
  notify(authMessage, "");
}

document.querySelectorAll("[data-auth-tab]").forEach((button) => {
  button.addEventListener("click", () => showAuth(button.dataset.authTab));
});

$("#setup-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const formElement = event.currentTarget;
  const form = new FormData(formElement);
  const payload = Object.fromEntries(form.entries());
  try {
    notify(authMessage, "Creating your workspace…");
    const result = await api("/api/v1/setup/bootstrap", { method: "POST", body: payload });
    notify(authMessage, `Workspace created. Organization ID: ${result.organization_id}. Sign in with your administrator account.`);
    $("#login-form [name=email]").value = payload.admin_email;
    showAuth("login");
    notify(authMessage, `Workspace created. Sign in with ${payload.admin_email}.`);
    formElement.reset();
  } catch (error) {
    notify(authMessage, error.message, true);
  }
});

$("#login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData(event.currentTarget);
  const body = new URLSearchParams({
    username: data.get("email"),
    password: data.get("password"),
  });
  try {
    notify(authMessage, "Signing in…");
    const response = await fetch("/api/v1/auth/token", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body,
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Sign-in failed");
    accessToken = result.access_token;
    currentUser = await api("/api/v1/auth/me");
    organizations = await api("/api/v1/organizations");
    if (!organizations.length) throw new Error("Your account is not assigned to an active organization.");
    currentOrganization = organizations[0];
    authView.hidden = true;
    appView.hidden = false;
    $("#user-name").textContent = currentUser.display_name;
    $("#user-email").textContent = currentUser.email;
    $("#user-avatar").textContent = (currentUser.display_name || "J").trim().charAt(0).toUpperCase();
    const selector = $("#organization-select");
    selector.innerHTML = organizations.map((org) => `<option value="${escapeHtml(org.id)}">${escapeHtml(org.name)}</option>`).join("");
    await renderPage("dashboard");
  } catch (error) {
    accessToken = null;
    notify(authMessage, error.message, true);
  }
});

$("#organization-select").addEventListener("change", async (event) => {
  currentOrganization = organizations.find((org) => org.id === event.target.value);
  await renderPage("dashboard");
});

$("#logout-button").addEventListener("click", () => {
  accessToken = null;
  currentUser = null;
  currentOrganization = null;
  organizations = [];
  showAuth("login");
});

$("#main-nav").addEventListener("click", async (event) => {
  const button = event.target.closest("[data-page]");
  if (!button) return;
  document.querySelectorAll(".nav-item").forEach((item) => item.classList.toggle("active", item === button));
  await renderPage(button.dataset.page);
});

const pageTitles = {
  dashboard: ["BUSINESS INTELLIGENCE", "Overview"],
  locations: ["BUSINESS LOCATIONS", "Locations"],
  customers: ["CUSTOMER RELATIONSHIPS", "Customers"],
  products: ["CATALOG MANAGEMENT", "Products"],
  sales: ["REVENUE & PERFORMANCE", "Sales"],
  loyalty: ["CUSTOMER RETENTION", "Loyalty programme"],
};

async function renderPage(page) {
  const [eyebrow, title] = pageTitles[page] || pageTitles.dashboard;
  $("#page-eyebrow").textContent = eyebrow;
  $("#page-title").textContent = title;
  notify(appMessage, "");
  try {
    if (page === "dashboard") await renderDashboard();
    if (page === "locations") await renderLocations();
    if (page === "customers") await renderCustomers();
    if (page === "products") await renderProducts();
    if (page === "sales") await renderSales();
    if (page === "loyalty") await renderLoyalty();
  } catch (error) {
    notify(appMessage, error.message, true);
  }
}

function metric(label, value, hint) {
  return `<div class="metric"><div class="label">${escapeHtml(label)}</div><div class="value">${escapeHtml(value)}</div><div class="hint">${escapeHtml(hint)}</div></div>`;
}

function formatMoney(value, currency = "INR") {
  const amount = Number(value);
  try {
    return new Intl.NumberFormat("en-IN", { style: "currency", currency }).format(amount);
  } catch {
    return `${currency} ${amount.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
  }
}

async function renderDashboard() {
  const data = await api("/api/v1/analytics/overview");
  const sales = await api("/api/v1/sales?limit=8");
  const netSales = data.sales_by_currency?.length
    ? data.sales_by_currency.map((item) => formatMoney(item.net_sales, item.currency)).join(" · ")
    : formatMoney(0, "INR");
  $("#page-content").innerHTML = `
    <div class="page-head"><div><h2>Business snapshot</h2><div class="subtle">Lifetime totals for ${escapeHtml(currentOrganization.name)}</div></div><span class="pill">PRIVATE WORKSPACE</span></div>
    <div class="metric-grid">
      ${metric("Net sales", netSales, "Recorded transactions · grouped by currency")}
      ${metric("Transactions", Number(data.sales_count).toLocaleString("en-IN"), "Sales recorded")}
      ${metric("Customers", Number(data.customer_count).toLocaleString("en-IN"), "Customer profiles")}
      ${metric("Active locations", Number(data.active_location_count).toLocaleString("en-IN"), "Operating locations")}
    </div>
    <div class="panel"><h3>Recent sales</h3>${sales.items.length ? salesTable(sales.items) : '<div class="empty">No sales recorded yet. Add products and record your first sale.</div>'}</div>
    <div class="settings-note">JAI is currently showing transactional data from your selected organization. Local AI insights and date-based reporting are being added in the next development stage.</div>`;
}

function salesTable(items) {
  return `<div class="table-wrap"><table><thead><tr><th>Reference</th><th>Date</th><th>Gross</th><th>Discount</th><th>Net amount</th></tr></thead><tbody>${items.map((item) => {
    const currency = item.currency || "INR";
    return `<tr><td>${escapeHtml(item.external_sale_id)}</td><td>${escapeHtml(new Date(item.sale_at).toLocaleString())}</td><td>${escapeHtml(formatMoney(item.gross_amount, currency))}</td><td>${escapeHtml(formatMoney(item.discount_amount, currency))}</td><td><strong>${escapeHtml(formatMoney(item.net_amount, currency))}</strong></td></tr>`;
  }).join("")}</tbody></table></div>`;
}

async function renderLocations() {
  const data = await api("/api/v1/locations");
  $("#page-content").innerHTML = `
    <div class="page-head"><div><h2>Business locations</h2><div class="subtle">Manage showrooms, branches and operating sites for this workspace.</div></div></div>
    <div class="panel inline-form"><h3>Add location</h3>
      <form id="location-form" class="form-grid">
        <label>Location name<input name="name" placeholder="e.g. Central showroom" required></label>
        <label>Location code<input name="code" placeholder="e.g. MAIN" required></label>
        <button class="primary" type="submit">Add location</button>
      </form>
    </div>
    <div class="panel"><h3>Locations</h3>${data.length ? `<div class="table-wrap"><table><thead><tr><th>Location code</th><th>Location</th><th>Status</th></tr></thead><tbody>${data.map((x) => `<tr><td>${escapeHtml(x.code)}</td><td><strong>${escapeHtml(x.name)}</strong></td><td><span class="pill">${escapeHtml(x.status)}</span></td></tr>`).join("")}</tbody></table></div>` : '<div class="empty">No locations configured.</div>'}</div>`;
  $("#location-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget).entries());
    try { await api("/api/v1/locations", {method:"POST",body:values}); await renderLocations(); notify(appMessage,"Location added."); }
    catch (error) { notify(appMessage,error.message,true); }
  });
}

async function renderCustomers() {
  const data = await api("/api/v1/customers?limit=100");
  $("#page-content").innerHTML = `
    <div class="page-head"><div><h2>Customer directory</h2><div class="subtle">${data.total} customer profiles</div></div></div>
    <div class="panel inline-form"><h3>Add customer</h3>
      <form id="customer-form" class="form-grid">
        <label>Customer code<input name="customer_code" required></label>
        <label>Full name<input name="full_name" required></label>
        <label>Mobile number<input name="mobile" inputmode="tel"></label>
        <label>Email address<input name="email" type="email"></label>
        <label>City<input name="city"></label>
        <label class="full"><span><input name="marketing_consent" type="checkbox" class="checkbox-input">Customer has consented to marketing communication</span></label>
        <button class="primary" type="submit">Add customer</button>
      </form>
    </div>
    <div class="toolbar"><strong>All customers</strong><input id="customer-search" placeholder="Search loaded customers…"></div>
    <div id="customer-table"></div>`;
  const renderRows = (items) => {
    $("#customer-table").innerHTML = items.length ? `<div class="table-wrap"><table><thead><tr><th>Customer code</th><th>Name</th><th>Mobile</th><th>Email</th><th>City</th></tr></thead><tbody>${items.map((x) => `<tr><td>${escapeHtml(x.customer_code)}</td><td><strong>${escapeHtml(x.full_name)}</strong></td><td>${escapeHtml(x.mobile || "—")}</td><td>${escapeHtml(x.email || "—")}</td><td>${escapeHtml(x.city || "—")}</td></tr>`).join("")}</tbody></table></div>` : '<div class="empty">No matching customers.</div>';
  };
  renderRows(data.items);
  $("#customer-search").addEventListener("input", (event) => {
    const term = event.target.value.toLowerCase();
    renderRows(data.items.filter((x) => [x.customer_code,x.full_name,x.mobile,x.email,x.city].some((v) => String(v || "").toLowerCase().includes(term))));
  });
  $("#customer-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget).entries());
    values.marketing_consent = event.currentTarget.elements.marketing_consent.checked;
    Object.keys(values).forEach((key) => { if (values[key] === "") values[key] = null; });
    try { await api("/api/v1/customers", {method:"POST",body:values}); await renderCustomers(); notify(appMessage,"Customer added."); }
    catch (error) { notify(appMessage,error.message,true); }
  });
}

async function renderProducts() {
  const data = await api("/api/v1/products?limit=100&active_only=false");
  $("#page-content").innerHTML = `
    <div class="page-head"><div><h2>Product catalogue</h2><div class="subtle">${data.total} products</div></div></div>
    <div class="panel inline-form"><h3>Add product</h3>
      <form id="product-form" class="form-grid">
        <label>SKU / Product code<input name="sku" required></label>
        <label>Product name<input name="name" required></label>
        <label class="full">Category<input name="category"></label>
        <button class="primary" type="submit">Add product</button>
      </form>
    </div>
    <div class="panel"><h3>Products</h3>${data.items.length ? `<div class="table-wrap"><table><thead><tr><th>SKU</th><th>Product</th><th>Category</th><th>Status</th></tr></thead><tbody>${data.items.map((x) => `<tr><td>${escapeHtml(x.sku)}</td><td><strong>${escapeHtml(x.name)}</strong></td><td>${escapeHtml(x.category || "—")}</td><td><span class="pill">${x.active ? "Active" : "Inactive"}</span></td></tr>`).join("")}</tbody></table></div>` : '<div class="empty">No products yet.</div>'}</div>`;
  $("#product-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget).entries());
    if (!values.category) values.category = null;
    try { await api("/api/v1/products",{method:"POST",body:values}); await renderProducts(); notify(appMessage,"Product added."); }
    catch (error) { notify(appMessage,error.message,true); }
  });
}

async function renderSales() {
  const [data, products, locations] = await Promise.all([
    api("/api/v1/sales?limit=100"),
    api("/api/v1/products?limit=100"),
    api("/api/v1/locations"),
  ]);
  const activeLocations = locations.filter((location) => location.status === "active");
  $("#page-content").innerHTML = `
    <div class="page-head"><div><h2>Sales register</h2><div class="subtle">${data.total} recorded transactions</div></div></div>
    <div class="panel inline-form"><h3>Record a sale</h3>
      ${products.items.length && activeLocations.length ? `<form id="sale-form" class="form-grid">
        <label>Sale reference<input name="external_sale_id" placeholder="POS receipt / invoice ID" required></label>
        <label>Sale date and time<input name="sale_at" type="datetime-local" required></label>
        <label>Location<select name="location_id" required>${activeLocations.map((x) => `<option value="${escapeHtml(x.id)}">${escapeHtml(x.name)}</option>`).join("")}</select></label>
        <label>Customer ID (optional)<input name="customer_id" placeholder="Customer UUID"></label>
        <label>Product<select name="product_id" required>${products.items.map((x) => `<option value="${escapeHtml(x.id)}">${escapeHtml(x.sku)} — ${escapeHtml(x.name)}</option>`).join("")}</select></label>
        <label>Quantity<input name="quantity" type="number" min="0.001" step="0.001" value="1" required></label>
        <label>Unit price (₹)<input name="unit_price" type="number" min="0" step="0.01" required></label>
        <label>Discount (₹)<input name="discount_amount" type="number" min="0" step="0.01" value="0"></label>
        <button class="primary" type="submit">Record sale</button>
      </form>` : '<div class="empty">Add at least one active location and product before recording sales.</div>'}
    </div>
    <div class="panel"><h3>Recent transactions</h3>${data.items.length ? salesTable(data.items) : '<div class="empty">No sales recorded yet.</div>'}</div>`;
  const form = $("#sale-form");
  if (form) form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(form).entries());
    const localDate = values.sale_at;
    const saleAt = new Date(localDate);
    const payload = {
      external_sale_id: values.external_sale_id,
      location_id: values.location_id,
      customer_id: values.customer_id || null,
      sale_at: saleAt.toISOString(),
      currency: "INR",
      items: [{
        product_id: values.product_id,
        quantity: Number(values.quantity),
        unit_price: Number(values.unit_price),
        discount_amount: Number(values.discount_amount || 0),
      }],
    };
    try { await api("/api/v1/sales",{method:"POST",body:payload}); await renderSales(); notify(appMessage,"Sale recorded successfully."); }
    catch (error) { notify(appMessage,error.message,true); }
  });
}

async function renderLoyalty() {
  const data = await api("/api/v1/loyalty/settings");
  $("#page-content").innerHTML = `
    <div class="page-head"><div><h2>Loyalty configuration</h2><div class="subtle">Configure how customers earn rewards.</div></div></div>
    <div class="panel inline-form"><div class="settings-note">Points are calculated on each recorded sale. Changes apply to future transactions; historical points are not recalculated.</div>
      <form id="loyalty-form" class="form-grid">
        <label class="full">Programme name<input name="program_name" value="${escapeHtml(data.program_name)}" required></label>
        <label>Points per ₹100<input name="points_per_100_currency" type="number" min="0" step="0.0001" value="${escapeHtml(data.points_per_100_currency)}" required></label>
        <label>Minimum redemption points<input name="minimum_redemption_points" type="number" min="0" step="1" value="${data.minimum_redemption_points}" required></label>
        <label class="full"><span><input name="is_active" type="checkbox" class="checkbox-input" ${data.is_active ? "checked" : ""}>Enable loyalty programme</span></label>
        <button class="primary" type="submit">Save programme</button>
      </form>
    </div>`;
  $("#loyalty-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form).entries());
    values.is_active = form.elements.is_active.checked;
    values.minimum_redemption_points = Number(values.minimum_redemption_points);
    try { await api("/api/v1/loyalty/settings",{method:"PUT",body:values}); notify(appMessage,"Loyalty settings saved."); }
    catch (error) { notify(appMessage,error.message,true); }
  });
}

showAuth("login");
