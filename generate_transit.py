
from pathlib import Path
import pandas as pd
import random

random.seed(42)
root = Path(__file__).parent

areas = pd.read_csv(
    root / "CityMotion_Final_Area_Data.csv"
)

records = []

for area in areas["Area_ID"].unique():
    for day in pd.date_range("2026-11-01", periods=30):
        for route in range(1, 4):
            for hour in [8, 13, 18]:

                scheduled = day + pd.Timedelta(hours=hour)
                delay = random.randint(-1, 20)
                actual = scheduled + pd.Timedelta(minutes=delay)

                records.append({
                    "Area_ID": area,
                    "route_id": f"{area}-R{route}",
                    "segment": f"Demo Segment {route}",
                    "scheduled_time": scheduled,
                    "actual_time": actual,
                    "passengers": random.randint(20, 95),
                    "capacity": 60,
                    "scheduled_trips": 1,
                    "operated_trips": 1,
                    "source": "SIMULATED_DEMO"
                })

df = pd.DataFrame(records)

df.to_csv(
    root / "transit_observations.csv",
    index=False
)

print("Transit dataset created successfully!")
print("Total records:", len(df))
