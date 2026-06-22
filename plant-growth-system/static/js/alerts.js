let allAlerts = [];

document.addEventListener("DOMContentLoaded", () => {
  loadAlerts();
  document.getElementById("btnRefreshAlerts")?.addEventListener("click", loadAlerts);
  document.querySelectorAll(".filter-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".filter-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderAlerts(btn.dataset.filter);
    });
  });
});

async function loadAlerts() {
  allAlerts = await API.get("/api/alerts?limit=50");
  renderAlerts("all");
  refreshAlertBadge();
}

function renderAlerts(filter) {
  const list = document.getElementById("alertsList");
  let filtered = allAlerts;
  if (filter !== "all") {
    filtered = allAlerts.filter((a) => a.severity === filter);
  }

  if (!filtered.length) {
    list.innerHTML = '<li class="alert-empty">No alerts found. Simulate sensor readings to generate alerts.</li>';
    return;
  }

  list.innerHTML = filtered
    .map(
      (a) => `
    <li class="alert-card ${a.severity}">
      <div class="alert-card-header">
        <span class="alert-type">${a.alert_type}</span>
        <span class="alert-severity">${a.severity}</span>
      </div>
      <p class="alert-message">${a.message}</p>
      <p class="alert-time">${formatTime(a.created_at)}</p>
    </li>`
    )
    .join("");
}
