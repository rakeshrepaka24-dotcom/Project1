const API = {
  async fetch(url, options = {}) {
    const res = await fetch(url, {
      ...options,
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
    });
    if (res.status === 401) {
      window.location.href = "/login";
      throw new Error("Unauthorized");
    }
    return res;
  },

  get(url) {
    return this.fetch(url).then((r) => r.json());
  },

  post(url, body) {
    return this.fetch(url, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    }).then((r) => r.json());
  },
};

function formatTime(iso) {
  try {
    return new Date(iso).toLocaleString();
  } catch {
    return iso || "";
  }
}

function showToast(message) {
  const existing = document.querySelector(".toast");
  if (existing) existing.remove();
  const el = document.createElement("div");
  el.className = "toast";
  el.textContent = message;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 3000);
}

function setLoading(on) {
  document.body.classList.toggle("loading", on);
}

function updateGrowthBadge(el, status) {
  if (!el) return;
  el.textContent = `Growth: ${status}`;
  el.className = "growth-badge " + (status || "").toLowerCase();
}

function updateAlertBadge(count) {
  const badge = document.getElementById("alertBadge");
  if (!badge) return;
  if (count > 0) {
    badge.textContent = count > 9 ? "9+" : count;
    badge.hidden = false;
  } else {
    badge.hidden = true;
  }
}

async function refreshAlertBadge() {
  try {
    const alerts = await API.get("/api/alerts?limit=50");
    const critical = alerts.filter(
      (a) => a.severity === "critical" || a.severity === "warning"
    ).length;
    updateAlertBadge(critical);
  } catch (_) {}
}
