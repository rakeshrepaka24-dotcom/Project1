document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("btnSimulate")?.addEventListener("click", simulate);
  document.getElementById("manualForm")?.addEventListener("submit", submitManual);
});

async function simulate() {
  setLoading(true);
  const data = await API.post("/api/sensor/simulate");
  const box = document.getElementById("simulateResult");
  if (box && data.reading) {
    const r = data.reading;
    box.classList.remove("hidden");
    box.innerHTML = `<strong>Reading recorded:</strong> Soil ${r.soil_moisture}% · Temp ${r.temperature}°C · Humidity ${r.humidity}% · Light ${r.light_intensity} lux`;
  }
  showToast("IoT reading simulated successfully");
  refreshAlertBadge();
  setLoading(false);
}

async function submitManual(e) {
  e.preventDefault();
  setLoading(true);
  const form = e.target;
  const payload = {
    soil_moisture: parseFloat(form.soil_moisture.value),
    temperature: parseFloat(form.temperature.value),
    humidity: parseFloat(form.humidity.value),
    light_intensity: parseFloat(form.light_intensity.value),
  };
  await API.post("/api/sensor/submit", payload);
  showToast("Sensor data submitted");
  refreshAlertBadge();
  setLoading(false);
}
