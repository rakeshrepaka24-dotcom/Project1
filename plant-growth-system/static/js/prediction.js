let yieldSelectedFile = null;

document.addEventListener("DOMContentLoaded", () => {
  setupYieldUpload();
  loadPrediction();
});

function setupYieldUpload() {
  const zone = document.getElementById("yieldUploadZone");
  const input = document.getElementById("yieldImageInput");
  if (!zone || !input) return;

  zone.addEventListener("click", () => input.click());
  zone.addEventListener("dragover", (e) => {
    e.preventDefault();
    zone.classList.add("dragover");
  });
  zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
  zone.addEventListener("drop", (e) => {
    e.preventDefault();
    zone.classList.remove("dragover");
    if (e.dataTransfer.files.length) setYieldFile(e.dataTransfer.files[0]);
  });
  input.addEventListener("change", () => {
    if (input.files.length) setYieldFile(input.files[0]);
  });

  document.getElementById("btnYieldClear")?.addEventListener("click", clearYieldUpload);
  document.getElementById("btnYieldPredict")?.addEventListener("click", predictFromImage);
}

function setYieldFile(file) {
  const err = document.getElementById("yieldUploadError");
  err?.classList.add("hidden");

  if (!file.type.startsWith("image/")) {
    showYieldError("Please select an image file.");
    return;
  }
  if (file.size > 8 * 1024 * 1024) {
    showYieldError("Image must be under 8 MB.");
    return;
  }

  yieldSelectedFile = file;
  const reader = new FileReader();
  reader.onload = (e) => {
    const preview = document.getElementById("yieldImagePreview");
    preview.src = e.target.result;
    preview.classList.remove("hidden");
    document.getElementById("yieldUploadPlaceholder").classList.add("hidden");
    document.getElementById("btnYieldPredict").disabled = false;
    document.getElementById("btnYieldClear").disabled = false;
  };
  reader.readAsDataURL(file);
}

function clearYieldUpload() {
  yieldSelectedFile = null;
  document.getElementById("yieldImageInput").value = "";
  document.getElementById("yieldImagePreview")?.classList.add("hidden");
  document.getElementById("yieldUploadPlaceholder")?.classList.remove("hidden");
  document.getElementById("btnYieldPredict").disabled = true;
  document.getElementById("btnYieldClear").disabled = true;
}

function showYieldError(msg) {
  const err = document.getElementById("yieldUploadError");
  if (err) {
    err.textContent = msg;
    err.classList.remove("hidden");
  }
}

async function predictFromImage() {
  if (!yieldSelectedFile) return;

  setLoading(true);
  document.getElementById("btnYieldPredict").disabled = true;

  const formData = new FormData();
  formData.append("image", yieldSelectedFile);

  try {
    const res = await fetch("/api/predict/from-image", {
      method: "POST",
      body: formData,
      credentials: "same-origin",
    });
    const data = await res.json();
    if (!res.ok) {
      showYieldError(data.error || "Prediction failed");
      document.getElementById("btnYieldPredict").disabled = false;
      setLoading(false);
      return;
    }
    updatePredictionUI(data.prediction, data.analysis);
    showToast(`Yield predicted: ${data.prediction.predicted_yield} q/ha`);
    refreshAlertBadge();
  } catch (e) {
    showYieldError("Network error. Please try again.");
    document.getElementById("btnYieldPredict").disabled = false;
  }
  setLoading(false);
}

async function loadPrediction() {
  try {
    const data = await API.get("/api/predict/latest");
    updatePredictionUI(data);
  } catch (_) {
    /* no prior image prediction */
  }
}

function updatePredictionUI(data, analysis) {
  document.getElementById("predictedYield").textContent = data.predicted_yield ?? "--";

  const source = data.prediction_source || "plant_image";
  const sourceEl = document.getElementById("predictionSource");
  if (sourceEl) {
    sourceEl.textContent = source === "plant_image" ? "From plant image" : "From sensors";
    sourceEl.className = "source-badge " + source;
  }

  const note = document.getElementById("yieldNote");
  if (note) {
    note.textContent =
      data.yield_formula_note ||
      "Yield calculated from image foliage metrics.";
  }

  const score = data.growth_score ?? data.input?.health_score ?? "--";
  document.getElementById("growthScore").textContent =
    typeof score === "number" ? score + "%" : score;
  document.getElementById("irrigationAdvice").textContent = data.irrigation_advice || "—";
  document.getElementById("fertilizerAdvice").textContent = data.fertilizer_advice || "—";
  updateGrowthBadge(document.getElementById("growthStatus"), data.growth_status);

  const fill = document.getElementById("growthMeterFill");
  if (fill && typeof score === "number") fill.style.width = Math.min(100, score) + "%";

  const inp = data.input || {};
  document.getElementById("paramHealth").textContent =
    inp.health_score != null ? inp.health_score + "%" : "--";
  document.getElementById("paramGreen").textContent =
    inp.green_ratio != null ? inp.green_ratio + "%" : "--";
  document.getElementById("paramLeaf").textContent =
    inp.leaf_coverage != null ? inp.leaf_coverage + "%" : "--";
  document.getElementById("paramVitality").textContent =
    inp.vitality_index != null ? inp.vitality_index + "%" : "--";
  document.getElementById("paramStress").textContent =
    inp.stress_ratio != null ? inp.stress_ratio + "%" : "--";

  const imgUrl = data.image_url || analysis?.image_url;
  const wrap = document.getElementById("predImageWrap");
  const img = document.getElementById("predImagePreview");
  if (imgUrl && wrap && img) {
    img.src = imgUrl;
    wrap.classList.remove("hidden");
  }
}
