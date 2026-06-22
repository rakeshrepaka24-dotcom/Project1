"""Train yield model from plant image analysis features (not random sensor data)."""

import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "image_yield_training_data.csv"
MODEL_PATH = Path(__file__).resolve().parent / "image_yield_model.pkl"

IMAGE_FEATURES = [
    "health_score",
    "green_ratio",
    "leaf_coverage",
    "vitality_index",
    "stress_ratio",
    "brightness",
]


def generate_training_data(n_samples=800, seed=42):
    """Synthetic data where yield is a deterministic function of image metrics."""
    rng = np.random.default_rng(seed)

    health = rng.uniform(25, 98, n_samples)
    green = rng.uniform(10, 70, n_samples)
    leaf = rng.uniform(15, 95, n_samples)
    vitality = rng.uniform(30, 95, n_samples)
    stress = rng.uniform(0, 35, n_samples)
    brightness = rng.uniform(25, 85, n_samples)

    # Physically motivated yield (quintals/hectare) — mirrors real plant vigor
    yield_q = (
        1.5
        + 0.038 * health
        + 0.032 * green
        + 0.028 * leaf
        + 0.022 * vitality
        - 0.055 * stress
        + 0.008 * (50 - np.abs(brightness - 55))
    )
    yield_q += rng.normal(0, 0.15, n_samples)
    yield_q = np.clip(yield_q, 1.2, 8.5)

    df = pd.DataFrame(
        {
            "health_score": health,
            "green_ratio": green,
            "leaf_coverage": leaf,
            "vitality_index": vitality,
            "stress_ratio": stress,
            "brightness": brightness,
            "crop_yield_quintals": yield_q,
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

    X = df[IMAGE_FEATURES]
    y = df["crop_yield_quintals"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    model = RandomForestRegressor(n_estimators=120, random_state=42)
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    print(f"Image yield model MAE: {mean_absolute_error(y_test, preds):.3f}")
    print(f"Image yield model R2:  {r2_score(y_test, preds):.3f}")

    joblib.dump(model, MODEL_PATH)
    print(f"Saved to {MODEL_PATH}")


if __name__ == "__main__":
    train()
