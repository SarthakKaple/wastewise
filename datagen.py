import numpy as np
import pandas as pd

PER_PERSON = {"water": 135}
NOISE = {"water": 0.10}


def generate_usage(days=60, members=4, n_anomalies=6, seed=42):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2026-09-01", periods=days)
    rows = []
    for resource, per_person in PER_PERSON.items():
        base = per_person * members
        values = rng.normal(base, base * NOISE[resource], size=days)
        values = np.clip(values, 0, None)
        spike_days = rng.choice(np.arange(7, days), size=n_anomalies, replace=False)
        labels = np.zeros(days, dtype=int)
        for d in spike_days:
            values[d] = values[d] * rng.uniform(1.6, 2.5)
            labels[d] = 1
        for i in range(days):
            rows.append({"date": dates[i].strftime("%Y-%m-%d"), "resource": resource,
                         "value": round(float(values[i]), 2), "is_anomaly": int(labels[i])})
    return pd.DataFrame(rows)


def generate_night_flow(days=30, leak_days=(10, 11, 12, 20, 21), seed=7):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2026-09-01", periods=days)
    rows = []
    for i in range(days):
        leak = i in leak_days
        for hour in (1, 2, 3, 4):
            flow = rng.uniform(1.5, 4.0) if leak else 0.0
            rows.append({"date": dates[i].strftime("%Y-%m-%d"), "hour": hour,
                         "flow": round(float(flow), 2), "is_leak": int(leak)})
    return pd.DataFrame(rows)
