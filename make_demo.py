import numpy as np, pandas as pd

rng = np.random.default_rng(2026)
dates = pd.date_range("2026-09-14", "2026-11-08")          # 56 days = 8 weeks
vals = pd.Series(rng.normal(540, 540 * 0.06, len(dates)), index=dates)   # normal day, 4 members

# Week 7 (Oct 26 - Nov 1): small leak starts -> water creeps up 20%
# Week 8 (Nov 2 - Nov 8): leak gets worse -> big jump
vals[(dates >= "2026-10-26") & (dates <= "2026-11-01")] *= 1.20
vals[dates >= "2026-11-02"] *= 1.65

# One-off spikes (story: guests, garden / car wash)
vals["2026-09-27"] *= 2.1
vals["2026-10-11"] *= 1.9

rows = [(d.strftime("%Y-%m-%d"), "water", round(float(v), 2)) for d, v in vals.items()]
df = pd.DataFrame(rows, columns=["date", "resource", "value"])
# Two deliberately bad rows to show validation
bad = pd.DataFrame([("2026-10-30", "water", -40), ("2026-10-30", "solar", 12)], columns=df.columns)
df = pd.concat([df, bad], ignore_index=True)
df.to_csv("demo_sharma_family_water.csv", index=False)
print(len(df), "rows")
