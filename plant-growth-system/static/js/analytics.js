let chartSoil, chartTemp, chartHumidity;

document.addEventListener("DOMContentLoaded", () => {
  initCharts();
  loadAnalytics();
});

async function loadAnalytics() {
  const readings = await API.get("/api/readings?limit=50");
  if (!readings.length) {
    document.getElementById("historyBody").innerHTML =
      '<tr><td colspan="5">No readings yet</td></tr>';
    return;
  }

  const labels = readings.map((r, i) =>
    r.recorded_at ? formatTime(r.recorded_at).split(",")[0] : `R${i + 1}`
  );

  updateSingleChart(chartSoil, labels, readings.map((r) => r.soil_moisture), "#3b82f6");
  updateSingleChart(chartTemp, labels, readings.map((r) => r.temperature), "#f59e0b");
  updateSingleChart(chartHumidity, labels, readings.map((r) => r.humidity), "#06b6d4");

  const tbody = document.getElementById("historyBody");
  tbody.innerHTML = [...readings]
    .reverse()
    .map(
      (r) => `
    <tr>
      <td>${formatTime(r.recorded_at)}</td>
      <td>${r.soil_moisture}</td>
      <td>${r.temperature}</td>
      <td>${r.humidity}</td>
      <td>${r.light_intensity}</td>
    </tr>`
    )
    .join("");
}

function initCharts() {
  const opts = {
    type: "bar",
    data: { labels: [], datasets: [{ data: [], borderRadius: 6 }] },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: { x: { grid: { display: false } }, y: { grid: { color: "#f0f4f1" } } },
    },
  };
  chartSoil = new Chart(document.getElementById("chartSoil").getContext("2d"), {
    ...opts,
    data: { labels: [], datasets: [{ data: [], backgroundColor: "#3b82f6", borderRadius: 6 }] },
  });
  chartTemp = new Chart(document.getElementById("chartTemp").getContext("2d"), {
    ...opts,
    data: { labels: [], datasets: [{ data: [], backgroundColor: "#f59e0b", borderRadius: 6 }] },
  });
  chartHumidity = new Chart(document.getElementById("chartHumidity").getContext("2d"), {
    ...opts,
    data: { labels: [], datasets: [{ data: [], backgroundColor: "#06b6d4", borderRadius: 6 }] },
  });
}

function updateSingleChart(chart, labels, data) {
  if (!chart) return;
  chart.data.labels = labels;
  chart.data.datasets[0].data = data;
  chart.update();
}
