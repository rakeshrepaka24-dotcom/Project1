document.addEventListener("DOMContentLoaded", () => {
  loadOverview();
  document.getElementById("btnQuickSimulate")?.addEventListener("click", quickSimulate);
});

async function loadOverview() {
  try {
    const stats = await API.get("/api/stats");
    document.getElementById("metricReadings").textContent = stats.total_readings;
    document.getElementById("metricAnalyses").textContent = stats.total_plant_analyses || 0;
    document.getElementById("metricAlerts").textContent = stats.total_alerts;
    document.getElementById("metricPredictions").textContent = stats.total_predictions;

    const pa = stats.latest_plant_analysis;
    if (pa) {
      document.getElementById("ovGrowth").textContent = pa.growth_status;
      if (pa.predicted_yield) {
        document.getElementById("ovYield").textContent = pa.predicted_yield;
      }
    }

    const r = stats.latest_reading;
    if (r) {
      document.getElementById("ovSoil").textContent = r.soil_moisture;
      document.getElementById("ovTemp").textContent = r.temperature;
    }

    const p = stats.latest_prediction;
    if (p) {
      document.getElementById("ovYield").textContent = p.predicted_yield;
      document.getElementById("ovGrowth").textContent = p.growth_status;
      document.getElementById("ovIrrigation").textContent = p.irrigation_advice;
      document.getElementById("ovFertilizer").textContent = p.fertilizer_advice;
    }

    try {
      const pred = await API.get("/api/predict/latest");
      if (pred.predicted_yield) {
        document.getElementById("ovYield").textContent = pred.predicted_yield;
        document.getElementById("ovGrowth").textContent = pred.growth_status;
        document.getElementById("ovIrrigation").textContent = pred.irrigation_advice;
        document.getElementById("ovFertilizer").textContent = pred.fertilizer_advice;
      }
    } catch (_) {}

    refreshAlertBadge();
  } catch (e) {
    console.error(e);
  }
}

async function quickSimulate() {
  setLoading(true);
  try {
    await API.post("/api/sensor/simulate");
    showToast("Sensor reading recorded successfully");
    await loadOverview();
    refreshAlertBadge();
  } catch (e) {
    console.error(e);
  }
  setLoading(false);
}
