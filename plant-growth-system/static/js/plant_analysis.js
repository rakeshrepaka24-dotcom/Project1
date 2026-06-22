let selectedFile = null;

document.addEventListener("DOMContentLoaded", () => {
  const zone = document.getElementById("uploadZone");
  const input = document.getElementById("imageInput");

  zone.addEventListener("click", () => input.click());
  zone.addEventListener("dragover", (e) => {
    e.preventDefault();
    zone.classList.add("dragover");
  });
  zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
  zone.addEventListener("drop", (e) => {
    e.preventDefault();
    zone.classList.remove("dragover");
    if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
  });

  input.addEventListener("change", () => {
    if (input.files.length) handleFile(input.files[0]);
  });

  document.getElementById("btnClear").addEventListener("click", clearUpload);
  document.getElementById("btnAnalyze").addEventListener("click", analyzeImage);
  loadHistory();
  loadLatestIfAny();
});

function handleFile(file) {
  const err = document.getElementById("uploadError");
  err.classList.add("hidden");

  if (!file.type.startsWith("image/")) {
    showUploadError("Please select an image file (PNG, JPG, WEBP).");
    return;
  }
  if (file.size > 8 * 1024 * 1024) {
    showUploadError("Image must be under 8 MB.");
    return;
  }

  selectedFile = file;
  const reader = new FileReader();
  reader.onload = (e) => {
    const preview = document.getElementById("imagePreview");
    preview.src = e.target.result;
    preview.classList.remove("hidden");
    document.getElementById("uploadPlaceholder").classList.add("hidden");
    document.getElementById("btnAnalyze").disabled = false;
    document.getElementById("btnClear").disabled = false;
  };
  reader.readAsDataURL(file);
}

function clearUpload() {
  selectedFile = null;
  document.getElementById("imageInput").value = "";
  document.getElementById("imagePreview").classList.add("hidden");
  document.getElementById("uploadPlaceholder").classList.remove("hidden");
  document.getElementById("btnAnalyze").disabled = true;
  document.getElementById("btnClear").disabled = true;
  document.getElementById("resultsPanel").classList.add("hidden");
  document.getElementById("uploadError").classList.add("hidden");
}

function showUploadError(msg) {
  const err = document.getElementById("uploadError");
  err.textContent = msg;
  err.classList.remove("hidden");
}

async function analyzeImage() {
  if (!selectedFile) return;

  setLoading(true);
  document.getElementById("btnAnalyze").disabled = true;
  const err = document.getElementById("uploadError");
  err.classList.add("hidden");

  const formData = new FormData();
  formData.append("image", selectedFile);

  try {
    const res = await fetch("/api/plant/analyze", {
      method: "POST",
      body: formData,
      credentials: "same-origin",
    });
    const data = await res.json();
    if (!res.ok) {
      showUploadError(data.error || "Analysis failed");
      document.getElementById("btnAnalyze").disabled = false;
      setLoading(false);
      return;
    }
    displayResults(data.analysis, data.prediction);
    showToast(
      data.prediction
        ? `Analyzed — predicted yield: ${data.prediction.predicted_yield} q/ha`
        : "Plant image analyzed successfully"
    );
    loadHistory();
    refreshAlertBadge();
  } catch (e) {
    showUploadError("Network error. Please try again.");
    document.getElementById("btnAnalyze").disabled = false;
  }
  setLoading(false);
}

function displayResults(a, prediction) {
  document.getElementById("resultsPanel").classList.remove("hidden");

  const banner = document.getElementById("yieldBanner");
  const yieldVal = prediction?.predicted_yield ?? a.predicted_yield;
  if (banner && yieldVal != null) {
    banner.classList.remove("hidden");
    document.getElementById("analysisPredictedYield").textContent = yieldVal;
  } else if (banner) {
    banner.classList.add("hidden");
  }

  const statusEl = document.getElementById("resultStatus");
  statusEl.textContent = a.growth_status;
  statusEl.className = "growth-badge " + a.growth_status.toLowerCase();

  document.getElementById("healthScore").textContent = a.health_score;
  document.getElementById("metricGreen").textContent = a.green_ratio + "%";
  document.getElementById("metricLeaf").textContent = a.leaf_coverage + "%";
  document.getElementById("metricVitality").textContent = a.vitality_index + "%";
  document.getElementById("metricStress").textContent = a.stress_ratio + "%";

  document.getElementById("barGreen").style.width = Math.min(100, a.green_ratio) + "%";
  document.getElementById("barLeaf").style.width = Math.min(100, a.leaf_coverage) + "%";
  document.getElementById("barVitality").style.width = Math.min(100, a.vitality_index) + "%";
  document.getElementById("barStress").style.width = Math.min(100, a.stress_ratio) + "%";

  document.getElementById("resultOriginal").src = a.image_url;
  document.getElementById("resultSummary").textContent = a.summary;

  const issuesList = document.getElementById("issuesList");
  issuesList.innerHTML = (a.issues_detected || [])
    .map((i) => `<li>${i}</li>`)
    .join("") || "<li>No critical issues detected</li>";

  document.getElementById("recommendationsList").innerHTML = (a.recommendations || [])
    .map((r) => `<li>${r}</li>`)
    .join("");

  const overlayFig = document.getElementById("overlayFigure");
  if (a.overlay_url) {
    overlayFig.classList.remove("hidden");
    document.getElementById("resultOverlay").src = a.overlay_url;
  } else {
    overlayFig.classList.add("hidden");
  }
}

async function loadHistory() {
  try {
    const analyses = await API.get("/api/plant/analyses?limit=8");
    const grid = document.getElementById("historyGrid");
    if (!analyses.length) {
      grid.innerHTML = '<p class="history-empty">No analyses yet. Upload a plant image above.</p>';
      return;
    }
    grid.innerHTML = analyses
      .map(
        (a) => `
      <div class="history-card" data-id="${a.id}">
        <img src="${a.image_url}" alt="Plant">
        <div class="history-card-body">
          <strong>${a.growth_status}</strong>
          <span>Score: ${a.health_score}%</span><br>
          <span>${formatTime(a.created_at)}</span>
        </div>
      </div>`
      )
      .join("");

    grid.querySelectorAll(".history-card").forEach((card) => {
      card.addEventListener("click", () => {
        const a = analyses.find((x) => x.id === parseInt(card.dataset.id, 10));
        if (a) displayResults(a);
      });
    });
  } catch (_) {}
}

async function loadLatestIfAny() {
  try {
    const a = await API.get("/api/plant/analysis/latest");
    if (a && a.id) displayResults(a);
  } catch (_) {}
}
