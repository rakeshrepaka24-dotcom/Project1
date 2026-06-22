"""Train yield prediction model from sample crop sensor dataset."""

import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "crop_training_data.csv"
MODEL_PATH = Path(__file__).resolve().parent / "yield_model.pkl"

FEATURES = ["soil_moisture", "temperature", "humidity", "light_intensity"]


def generate_training_data(n_samples=500, seed=42):
    rng = np.random.default_rng(seed)
    soil = rng.uniform(20, 80, n_samples)
    temp = rng.uniform(18, 38, n_samples)
    humidity = rng.uniform(40, 90, n_samples)
    light = rng.uniform(200, 1200, n_samples)

    # Synthetic yield (quintals/hectare) based on ideal ranges
    yield_score = (
        3.5
        + 0.04 * soil
        + 0.08 * (30 - np.abs(temp - 28))
        + 0.03 * humidity
        + 0.0015 * light
        - 0.02 * np.abs(soil - 55)
        - 0.05 * np.abs(humidity - 65)
    )
    yield_score += rng.normal(0, 0.3, n_samples)
    yield_score = np.clip(yield_score, 1.5, 8.0)

    df = pd.DataFrame(
        {
            "soil_moisture": soil,
            "temperature": temp,
            "humidity": humidity,
            "light_intensity": light,
            "crop_yield_quintals": yield_score,
        }
    )
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(DATA_PATH, index=False)
    return df


def train():
    if not DATA_PATH.exists():
        df = generate_training_data()
    else:
        df = pd.read_csv(DATA_PATH)

    X = df[FEATURES]
    y = df["crop_yield_quintals"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    print(f"MAE: {mean_absolute_error(y_test, preds):.3f}")
    print(f"R2:  {r2_score(y_test, preds):.3f}")

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")


if __name__ == "__main__":
    train()
