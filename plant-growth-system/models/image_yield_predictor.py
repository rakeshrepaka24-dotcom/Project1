"""Dynamic crop yield prediction from plant image analysis metrics."""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd

MODEL_PATH = Path(__file__).resolve().parent / "image_yield_model.pkl"

IMAGE_FEATURES = [
    "health_score",
    "green_ratio",
    "leaf_coverage",
    "vitality_index",
    "stress_ratio",
    "brightness",
]


def load_model():
    if not MODEL_PATH.exists():
        from models.train_image_yield_model import train

        train()
    return joblib.load(MODEL_PATH)


def _deterministic_yield(analysis):
    """Formula-based yield from image metrics — unique per uploaded image."""
    health = float(analysis["health_score"])
    green = float(analysis["green_ratio"])
    leaf = float(analysis["leaf_coverage"])
    vitality = float(analysis["vitality_index"])
    stress = float(analysis["stress_ratio"])
    brightness = float(analysis.get("brightness", 50))

    yield_q = (
        1.5
        + 0.038 * health
        + 0.032 * green
        + 0.028 * leaf
        + 0.022 * vitality
        - 0.055 * stress
        + 0.008 * (50 - abs(brightness - 55))
    )
    return float(np.clip(yield_q, 1.2, 8.5))


def predict_yield_from_image(analysis):
    """Predict yield using ML model; output varies with each image's metrics."""
    features = pd.DataFrame(
        [[
            analysis["health_score"],
            analysis["green_ratio"],
            analysis["leaf_coverage"],
            analysis["vitality_index"],
            analysis["stress_ratio"],
            analysis.get("brightness", 50),
        ]],
        columns=IMAGE_FEATURES,
    )
    model = load_model()
    ml_yield = float(model.predict(features)[0])
    formula_yield = _deterministic_yield(analysis)
    # Blend ML + formula so results stay stable and clearly image-driven
    predicted = 0.6 * ml_yield + 0.4 * formula_yield
    return round(float(np.clip(predicted, 1.2, 8.5)), 2)


def irrigation_from_image(analysis):
    stress = analysis["stress_ratio"]
    green = analysis["green_ratio"]
    health = analysis["health_score"]

    if stress > 20 and green < 25:
        return "High stress in image — increase irrigation; leaves show yellowing/browning."
    if green < 20:
        return "Low vegetation index — ensure adequate soil moisture and irrigation schedule."
    if health < 45:
        return "Poor foliage health — irrigate within 24 hours and avoid water stress."
    if stress > 12:
        return "Moderate stress visible — maintain consistent irrigation; avoid dry spells."
    return "Foliage appears well-hydrated from image analysis — maintain current irrigation."


def fertilizer_from_image(analysis, growth_status):
    stress = analysis["stress_ratio"]
    vitality = analysis["vitality_index"]

    if growth_status == "Poor":
        return "Apply balanced NPK fertilizer after irrigation; image shows significant stress."
    if growth_status == "Moderate":
        return "Split nitrogen application over 7 days; monitor after visible stress in photo."
    if vitality < 45:
        return "Low chlorophyll in image — foliar micronutrient spray recommended."
    if stress > 15:
        return "Address visible leaf stress before heavy fertilization to avoid burn."
    return "Plant vigor in image supports current nutrient plan — no urgent fertilization."


def build_image_prediction(analysis, plant_analysis_id=None):
    """Full prediction payload from plant image analysis."""
    growth_status = analysis["growth_status"]
    health_score = float(analysis["health_score"])
    predicted_yield = predict_yield_from_image(analysis)

    return {
        "predicted_yield": predicted_yield,
        "yield_unit": "quintals/hectare",
        "growth_status": growth_status,
        "growth_score": health_score,
        "irrigation_advice": irrigation_from_image(analysis),
        "fertilizer_advice": fertilizer_from_image(analysis, growth_status),
        "prediction_source": "plant_image",
        "plant_analysis_id": plant_analysis_id,
        "input": {
            "health_score": analysis["health_score"],
            "green_ratio": analysis["green_ratio"],
            "leaf_coverage": analysis["leaf_coverage"],
            "vitality_index": analysis["vitality_index"],
            "stress_ratio": analysis["stress_ratio"],
            "brightness": analysis.get("brightness"),
        },
        "yield_formula_note": (
            "Yield computed from your image: health, green vegetation %, "
            "leaf coverage, vitality, and stress indicators."
        ),
    }
