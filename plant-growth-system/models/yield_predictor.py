from pathlib import Path
import joblib
import numpy as np

MODEL_PATH = Path(__file__).resolve().parent / "yield_model.pkl"

# Ideal ranges for recommendations
IDEAL = {
    "soil_moisture": (45, 65),
    "temperature": (24, 32),
    "humidity": (55, 75),
    "light_intensity": (500, 900),
}


def load_model():
    if not MODEL_PATH.exists():
        from models.train_model import train

        train()
    return joblib.load(MODEL_PATH)


def predict_yield(soil_moisture, temperature, humidity, light_intensity):
    import pandas as pd

    model = load_model()
    features = pd.DataFrame(
        [[soil_moisture, temperature, humidity, light_intensity]],
        columns=["soil_moisture", "temperature", "humidity", "light_intensity"],
    )
    return float(model.predict(features)[0])


def assess_growth(soil_moisture, temperature, humidity, light_intensity):
    scores = []
    checks = [
        ("soil_moisture", soil_moisture),
        ("temperature", temperature),
        ("humidity", humidity),
        ("light_intensity", light_intensity),
    ]
    for name, value in checks:
        low, high = IDEAL[name]
        if low <= value <= high:
            scores.append(1.0)
        elif value < low:
            scores.append(max(0.3, value / low))
        else:
            scores.append(max(0.3, high / value))

    avg = sum(scores) / len(scores)
    if soil_moisture < 35 or temperature > 36 or temperature < 12:
        return "Poor", min(avg, 0.4)
    if avg >= 0.85:
        return "Excellent", avg
    if avg >= 0.65:
        return "Good", avg
    if avg >= 0.45:
        return "Moderate", avg
    return "Poor", avg


def irrigation_recommendation(soil_moisture, temperature, humidity):
    if soil_moisture < 40:
        return "Irrigate immediately — soil moisture is critically low."
    if soil_moisture < 50:
        return "Schedule irrigation within 12 hours to maintain optimal moisture."
    if soil_moisture > 70 and humidity > 80:
        return "Reduce irrigation — excess moisture may cause root rot."
    if temperature > 34 and soil_moisture < 55:
        return "Increase irrigation frequency due to high temperature stress."
    return "Soil moisture is optimal — maintain current irrigation schedule."


def fertilizer_recommendation(growth_status, soil_moisture, light_intensity):
    if growth_status == "Poor":
        return "Apply balanced NPK fertilizer (10-10-10) at recommended dose; consider soil test."
    if growth_status == "Moderate":
        return "Apply nitrogen-rich fertilizer in split doses over the next week."
    if light_intensity < 400:
        return "Growth is light-limited — ensure adequate sunlight; micronutrient spray optional."
    if soil_moisture < 45:
        return "Delay fertilization until soil moisture improves to avoid nutrient burn."
    return "No immediate fertilization needed — plant conditions are favorable."


def evaluate_and_alert(soil_moisture, temperature, humidity, light_intensity):
    alerts = []
    if soil_moisture < 30:
        alerts.append(
            ("Soil Moisture", "Critical: Very low soil moisture detected.", "critical")
        )
    elif soil_moisture < 40:
        alerts.append(
            ("Soil Moisture", "Warning: Soil moisture below optimal range.", "warning")
        )
    if temperature > 36:
        alerts.append(
            ("Temperature", "High temperature may stress crops — increase shading/irrigation.", "warning")
        )
    elif temperature < 15:
        alerts.append(
            ("Temperature", "Low temperature may slow plant growth.", "warning")
        )
    if humidity > 85:
        alerts.append(
            ("Humidity", "Excess humidity — risk of fungal diseases.", "warning")
        )
    elif humidity < 35:
        alerts.append(
            ("Humidity", "Low humidity — monitor for water stress.", "info")
        )
    if light_intensity < 300:
        alerts.append(
            ("Light", "Insufficient light for healthy photosynthesis.", "warning")
        )
    return alerts
