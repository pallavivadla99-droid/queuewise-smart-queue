const $ = id => document.getElementById(id);
let tokens = [], locations = [], allLocations = [], selectedLocation = null, refreshTimer = null;

async function api(url, opts = {}) {
  const response = await fetch(url, {headers: {"Content-Type": "application/json"}, ...opts});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}
function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function statusBadge(status) {
  return `<span class="badge badge-${esc(status.toLowerCase())}">${esc(status)}</span>`;
}
function mapsSearch(address) {
  return "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(address);
}
function renderLocations() {
  const list = $("locations");
  $("directoryCount").textContent = `${locations.length} listing${locations.length === 1 ? "" : "s"}`;
  if (!locations.length) {
    list.innerHTML = '<div class="empty-state">No matching locations. Try another name, area, or category.</div>';
    return;
  }
  list.innerHTML = locations.map(loc => `
    <article class="location-card ${selectedLocation && selectedLocation.id === loc.id ? "chosen" : ""}">
      <div class="card-top"><span class="category-pill">${esc(loc.category)}</span><span class="area-label">${esc(loc.area)}</span></div>
      <h3>${esc(loc.name)}</h3><p class="address">${esc(loc.address)}</p>
      ${loc.phone ? `<p class="phone">☎ ${esc(loc.phone)}</p>` : ""}
      <p class="note">${esc(loc.notes || "")}</p>
      <div class="card-actions">
        <button class="select-location" data-location="${loc.id}">${selectedLocation && selectedLocation.id === loc.id ? "Selected ✓" : "Select location"}</button>
        <a class="map-link" href="${esc(loc.maps_url || mapsSearch(loc.address))}" target="_blank" rel="noopener noreferrer">Directions ↗</a>
        <a class="source-link" href="${esc(loc.source_url || mapsSearch(loc.address))}" target="_blank" rel="noopener noreferrer">Listing source</a>
      </div>
    </article>`).join("");
}
async function loadLocations() {
  const params = new URLSearchParams();
  if ($("search").value.trim()) params.set("q", $("search").value.trim());
  if ($("categoryFilter").value) params.set("category", $("categoryFilter").value);
  try {
    locations = await api("/api/locations?" + params.toString());
    renderLocations();
    allLocations = await api("/api/locations");
    fillAdminLocations();
  } catch (e) {
    $("locations").innerHTML = `<div class="empty-state">Could not load the directory: ${esc(e.message)}</div>`;
  }
}
function fillAdminLocations() {
  const select = $("adminLocation");
  const previous = select.value;
  const all = [...allLocations].sort((a,b) => a.name.localeCompare(b.name));
  select.innerHTML = all.map(l => `<option value="${l.id}">${esc(l.name)} — ${esc(l.area)}</option>`).join("");
  if (all.some(l => String(l.id) === previous)) select.value = previous;
}
function chooseLocation(id) {
  selectedLocation = locations.find(loc => loc.id === Number(id)) || null;
  if (selectedLocation) {
    $("selectedLocation").innerHTML = `<strong>${esc(selectedLocation.name)}</strong><span>${esc(selectedLocation.address)}</span><small>Category: ${esc(selectedLocation.category)}</small>`;
    $("service").value = selectedLocation.category;
    $("service").disabled = true;
    $("getToken").disabled = false;
  } else {
    $("selectedLocation").textContent = "No location selected yet.";
    $("getToken").disabled = true;
    $("service").disabled = false;
  }
  renderLocations();
}
function renderTokens() {
  const waiting = tokens.filter(t => t.status === "Waiting");
  const serving = tokens.find(t => t.status === "Serving");
  const completed = tokens.filter(t => t.status === "Completed");
  $("waiting").textContent = waiting.length;
  $("serving").textContent = serving ? serving.token : "—";
  $("completed").textContent = completed.length;
  const visible = tokens.filter(t => t.status !== "Cancelled").slice(0, 40);
  $("publicRows").innerHTML = visible.map(t => `<tr><td><b>${esc(t.token)}</b></td><td>${esc(t.name)}</td><td>${esc(t.display_location || t.location_name || "Previous / general queue")}</td><td>${esc(t.service)}</td><td>${statusBadge(t.status)}</td></tr>`).join("") || '<tr><td colspan="5">No tokens yet. Select a location to begin.</td></tr>';
  $("adminRows").innerHTML = tokens.map(t => `<tr><td><b>${esc(t.token)}</b></td><td>${esc(t.name)}</td><td>${esc(t.display_location || t.location_name || "Previous / general queue")}</td><td>${esc(t.service)}</td><td>${statusBadge(t.status)}</td><td><button class="action" data-id="${t.id}" data-status="Serving">Call</button><button class="action" data-id="${t.id}" data-status="Completed">Complete</button><button class="action" data-id="${t.id}" data-status="Cancelled">Cancel</button></td></tr>`).join("") || '<tr><td colspan="6">No tokens yet.</td></tr>';
}
async function refreshTokens() {
  try { tokens = await api("/api/tokens"); renderTokens(); }
  catch (e) { console.error("Could not refresh tokens", e); }
}

$("locations").addEventListener("click", event => {
  const button = event.target.closest("button[data-location]");
  if (button) chooseLocation(button.dataset.location);
});
$("search").addEventListener("input", () => {
  clearTimeout(refreshTimer);
  refreshTimer = setTimeout(loadLocations, 250);
});
$("categoryFilter").addEventListener("change", loadLocations);

$("tokenForm").addEventListener("submit", async event => {
  event.preventDefault();
  $("msg").textContent = "";
  if (!selectedLocation) { $("msg").textContent = "Please select a location first."; return; }
  try {
    const token = await api("/api/tokens", {
      method: "POST",
      body: JSON.stringify({name: $("name").value.trim(), service: selectedLocation.category, location_id: selectedLocation.id})
    });
    $("latest").innerHTML = `<span class="muted">YOUR TOKEN NUMBER</span><strong>${esc(token.token)}</strong><b>${esc(token.name)}</b><p>${esc(token.display_location || token.location_name)} · ${esc(token.service)} · Waiting</p><a class="map-link" href="${esc(selectedLocation.maps_url)}" target="_blank" rel="noopener noreferrer">Directions to location ↗</a>`;
    $("name").value = "";
    $("msg").textContent = "Token created and saved to your local SQLite database.";
    await refreshTokens();
  } catch (err) { $("msg").textContent = err.message; }
});

$("callNext").addEventListener("click", async () => {
  const locationId = Number($("adminLocation").value);
  const service = $("adminService").value;
  const next = tokens.filter(t => Number(t.location_id) === locationId && t.service === service && t.status === "Waiting").sort((a,b) => a.id-b.id)[0];
  if (!locationId) { $("adminMsg").textContent = "Choose a location first."; return; }
  if (!next) { $("adminMsg").textContent = "No waiting token for this location and category."; return; }
  try {
    await api(`/api/tokens/${next.id}`, {method:"PATCH", body:JSON.stringify({status:"Serving"})});
    $("adminMsg").textContent = `Now serving ${next.token}.`;
    await refreshTokens();
  } catch (e) { $("adminMsg").textContent = e.message; }
});
$("adminRows").addEventListener("click", async event => {
  const button = event.target.closest("button[data-id]");
  if (!button) return;
  try {
    await api(`/api/tokens/${button.dataset.id}`, {method:"PATCH", body:JSON.stringify({status:button.dataset.status})});
    await refreshTokens();
  } catch (err) { alert(err.message); }
});
document.querySelectorAll(".tab").forEach(button => button.addEventListener("click", () => {
  document.querySelectorAll(".tab").forEach(b => b.classList.toggle("active", b === button));
  document.querySelectorAll(".view").forEach(view => view.classList.toggle("hidden", view.id !== button.dataset.tab));
}));
$("refresh").addEventListener("click", refreshTokens);
$("export").addEventListener("click", () => {
  const rows = [["Token","Name","Location","Category","Status","Created At"], ...tokens.map(t => [t.token,t.name,t.display_location || t.location_name || "Previous / general queue",t.service,t.status,t.created_at])];
  const csv = rows.map(row => row.map(v => `"${String(v ?? "").replace(/"/g,'""')}"`).join(",")).join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([csv], {type:"text/csv"}));
  a.download = "queuewise-tokens.csv";
  a.click();
  URL.revokeObjectURL(a.href);
});

loadLocations();
refreshTokens();
setInterval(refreshTokens, 5000);
