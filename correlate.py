import pandas as pd
from db import connect
from rootcause import root_cause

runs = pd.read_csv("scored_runs.csv", parse_dates=["started_at", "finished_at"])
normal = runs[~runs.lof]
usual_rows = normal.rows_loaded.median()
usual_ms = normal.duration_ms.median()

# Correlation: alerts less than 30 seconds apart belong to one incident
alerts = runs[runs.lof].sort_values("started_at").copy()
gap = alerts.started_at - alerts.finished_at.shift()
alerts["incident"] = (gap > pd.Timedelta("30s")).cumsum() + 1


rows = connect().execute("""SELECT fault_type, started_at, ended_at
    FROM ops.fault_event WHERE ended_at IS NOT NULL""").fetchall()

incidents = []
for number, group in alerts.groupby("incident"):
    start, end = group.started_at.min(), group.finished_at.max()
    actual = [r[0] for r in rows if start <= r[2] and end >= r[1]]
    incidents.append({
        "incident": number, "start": start, "end": end, "alerts": len(group),
        "predicted": root_cause(group.bad_rows.max(), group.rows_loaded.max(),group.duration_ms.max(), usual_rows, usual_ms),
        "actual": actual[0] if actual else "false_alarm",
        "max_ms": group.duration_ms.max(), "max_rows": group.rows_loaded.max(),
        "bad_rows": group.bad_rows.sum(),
    })

result = pd.DataFrame(incidents)
result.to_csv("incidents.csv", index=False)
print(result[["incident", "alerts", "predicted", "actual"]].to_string(index=False))
real = result[result.actual != "false_alarm"]
print(f"\n{len(alerts)} alerts grouped into {len(result)} incidents")
print(f"Root cause correct: {(real.predicted == real.actual).sum()}/{len(real)}")
print(f"False alarm incidents: {len(result) - len(real)}")
