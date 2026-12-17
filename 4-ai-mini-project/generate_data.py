"""Creates data/weather_daily.csv with synthetic Tamil Nadu daily weather (fixed seed)."""
import math
import os
import random
from datetime import date, timedelta

import pandas as pd

random.seed(42)

START = date(2025, 5, 1)
DAYS = 75  # May to mid-July: hot start, monsoon-ish later

# base max temp, base min temp, base humidity, base daily rain probability
LOCATIONS = {
    "Chennai":    {"tmax": 36.5, "tmin": 27.5, "hum": 62, "p": 0.10},
    "Coimbatore": {"tmax": 33.5, "tmin": 23.0, "hum": 60, "p": 0.18},
    "Madurai":    {"tmax": 37.0, "tmin": 26.0, "hum": 55, "p": 0.12},
    "Thanjavur":  {"tmax": 36.5, "tmin": 26.5, "hum": 63, "p": 0.14},
}

# Missing dates (day index) -> gaps; kept near the ends so a 60+ day run stays consecutive
GAPS = {
    "Chennai": [4, 9, 73],
    "Coimbatore": [2, 7, 74],
    "Madurai": [5, 8, 72],
    "Thanjavur": [3, 6, 73],
}

# Forced special days: heat (>40 C), heavy rain (>64.5 mm) and one extreme value
OVERRIDES = {
    ("Madurai", 12): {"temp_max_c": 41.2},
    ("Madurai", 13): {"temp_max_c": 42.0},
    ("Madurai", 14): {"temp_max_c": 40.6},
    ("Thanjavur", 15): {"temp_max_c": 40.8},
    ("Thanjavur", 16): {"temp_max_c": 41.5},
    ("Chennai", 18): {"temp_max_c": 40.4},
    ("Chennai", 45): {"rain_mm": 88.4, "humidity_pct": 94.0},
    ("Coimbatore", 52): {"rain_mm": 71.2, "humidity_pct": 93.0},
    ("Madurai", 58): {"rain_mm": 102.6, "humidity_pct": 96.0},
    ("Thanjavur", 40): {"rain_mm": 66.0, "humidity_pct": 92.0},
    ("Thanjavur", 60): {"rain_mm": 300.0, "humidity_pct": 97.0},  # extreme value
}

rows = []
for loc, p in LOCATIONS.items():
    for i in range(DAYS):
        if i in GAPS[loc]:
            continue
        d = START + timedelta(days=i)
        frac = i / DAYS
        tmax = p["tmax"] - 3.5 * frac + 1.5 * math.sin(i / 6) + random.gauss(0, 1.0)
        tmin = p["tmin"] - 1.0 * frac + random.gauss(0, 0.7)
        rain = 0.0
        if random.random() < p["p"] + 0.30 * frac:
            rain = round(min(random.expovariate(1 / (8 + 10 * frac)), 60), 1)
        hum = p["hum"] + 18 * frac + (8 if rain > 0 else 0) + random.gauss(0, 4)
        hum = max(30, min(98, hum))
        wind = random.uniform(8, 30) + 6 * math.sin(i / 10)
        row = {
            "date": d.strftime("%Y-%m-%d"),
            "location": loc,
            "temp_max_c": round(tmax, 1),
            "temp_min_c": round(min(tmin, tmax - 4), 1),
            "rain_mm": rain,
            "humidity_pct": round(hum, 1),
            "wind_kmph": round(max(3, wind), 1),
        }
        row.update(OVERRIDES.get((loc, i), {}))
        rows.append(row)

df = pd.DataFrame(rows)
os.makedirs("data", exist_ok=True)
df.to_csv("data/weather_daily.csv", index=False)

print(f"Wrote data/weather_daily.csv with {len(df)} rows")
print(df.groupby("location").size())
print("Heavy-rain rows:", int((df["rain_mm"] > 64.5).sum()), "| Heat rows:", int((df["temp_max_c"] > 40).sum()))
