let trendsChart = null;

document.addEventListener("DOMContentLoaded", () => {
  initChart();
  loadMonitoring();
  document.getElementById("btnSimulate")?.addEventListener("click", simulateAndReload);
  document.getElementById("btnRefresh")?.addEventListener("click", loadMonitoring);
});

async function loadMonitoring() {
  const readings = await API.get("/api/readings?limit=30");
  if (readings.length) {
    const latest = readings[readings.length - 1];
    document.getElementById("valSoil").textContent = latest.soil_moisture;
    document.getElementById("valTemp").textContent = latest.temperature;
    document.getElementById("valHumidity").textContent = latest.humidity;
    document.getElementById("valLight").textContent = latest.light_intensity;
    updateChart(readings);
  }
}

async function simulateAndReload() {
  setLoading(true);
  await API.post("/api/sensor/simulate");
  showToast("New reading simulated");
  await loadMonitoring();
  refreshAlertBadge();
  setLoading(false);
}

function initChart() {
  const ctx = document.getElementById("trendsChart");
  if (!ctx) return;
  trendsChart = new Chart(ctx.getContext("2d"), {
    type: "line",
    data: {
      labels: [],
      datasets: [
        { label: "Soil %", data: [], borderColor: "#3b82f6", backgroundColor: "rgba(59,130,246,0.08)", fill: true, tension: 0.35 },
        { label: "Temp °C", data: [], borderColor: "#f59e0b", tension: 0.35 },
        { label: "Humidity %", data: [], borderColor: "#06b6d4", tension: 0.35 },
      ],
    },
    options: {
      responsive: true,
      plugins: { legend: { position: "bottom" } },
      scales: {
        x: { grid: { display: false } },
        y: { grid: { color: "#f0f4f1" } },
      },
    },
  });
}

function updateChart(readings) {
  if (!trendsChart) return;
  trendsChart.data.labels = readings.map((r, i) =>
    r.recorded_at ? formatTime(r.recorded_at).split(",")[1]?.trim() || `#${i + 1}` : `#${i + 1}`
  );
  trendsChart.data.datasets[0].data = readings.map((r) => r.soil_moisture);
  trendsChart.data.datasets[1].data = readings.map((r) => r.temperature);
  trendsChart.data.datasets[2].data = readings.map((r) => r.humidity);
  trendsChart.update();
}
