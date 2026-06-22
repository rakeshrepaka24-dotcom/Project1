"""Simulate IoT sensor readings when physical hardware is unavailable."""

import random
from datetime import datetime


def simulate_reading(base=None):
    """Generate realistic sensor values with slight random drift."""
    if base:
        soil = _drift(base["soil_moisture"], 2, 20, 80)
        temp = _drift(base["temperature"], 0.8, 18, 38)
        humidity = _drift(base["humidity"], 2, 35, 95)
        light = _drift(base["light_intensity"], 40, 150, 1200)
    else:
        soil = round(random.uniform(35, 70), 1)
        temp = round(random.uniform(22, 34), 1)
        humidity = round(random.uniform(50, 80), 1)
        light = round(random.uniform(400, 900), 0)

    return {
        "soil_moisture": soil,
        "temperature": temp,
        "humidity": humidity,
        "light_intensity": light,
        "recorded_at": datetime.now().isoformat(),
    }


def _drift(value, delta, low, high):
    new_val = value + random.uniform(-delta, delta)
    return round(max(low, min(high, new_val)), 1)
