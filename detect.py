import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from db import connect

FEATURES = ["duration_ms", "rows_loaded", "bad_rows"]
con = connect()

def table(query, columns):
    rows = con.execute(query).fetchall()
    return pd.DataFrame.from_records([tuple(r) for r in rows], columns=columns)

runs = table("""SELECT started_at, duration_ms, rows_loaded, bad_rows
    FROM ops.pipeline_run WHERE status='success' AND bad_rows IS NOT NULL
    ORDER BY started_at""", ["started_at"] + FEATURES)
faults = table("""SELECT fault_type, started_at, ended_at FROM ops.fault_event
    WHERE ended_at IS NOT NULL ORDER BY started_at""", ["type", "start", "end"])

runs["finished_at"] = runs.started_at + pd.to_timedelta(runs.duration_ms, unit="ms")
runs["faulty"] = False
for f in faults.itertuples():
    runs.loc[(runs.started_at <= f.end) & (runs.finished_at >= f.start), "faulty"] = True

with open("experiment_start.txt") as file:
    cutoff = pd.Timestamp(file.read().strip())
train = runs[(runs.started_at < cutoff) & ~runs.faulty]
test = runs[runs.started_at >= cutoff].copy()
faults = faults[faults.start >= cutoff]

# Detector 1: fixed rules
test["rules"] = ((test.duration_ms > 5000) | (test.rows_loaded > 130)
                 | (test.bad_rows > 0))

# Detectors 2 and 3: machine learning, trained on normal runs only
models = {
    "forest": IsolationForest(n_estimators=200, random_state=42),
    "lof": make_pipeline(StandardScaler(), LocalOutlierFactor(n_neighbors=20, novelty=True)),
}
for name, model in models.items():
    model.fit(train[FEATURES])
    limit = pd.Series(model.score_samples(train[FEATURES])).quantile(0.01)
    test[name] = model.score_samples(test[FEATURES]) < limit

results = []
for name in ["rules", "forest", "lof"]:
    alerts = test[test[name]]
    delays = {}
    for i, f in faults.iterrows():
        hit = alerts[(alerts.started_at <= f.end) & (alerts.finished_at >= f.start)]
        if len(hit):
            delays[i] = (hit.finished_at.min() - f.start).total_seconds()
    results.append({
        "detector": name,
        "faults_caught": f"{len(delays)}/{len(faults)}",
        "precision": round(alerts.faulty.mean(), 2) if len(alerts) else 0,
        "avg_delay_sec": round(sum(delays.values()) / len(delays), 1) if delays else None,
    })
    print(name, "caught by type:", faults.loc[list(delays), "type"].value_counts().to_dict())

print(f"\nTrained on {len(train)} runs, tested on {len(test)}")
print(pd.DataFrame(results).to_string(index=False))
test.to_csv("scored_runs.csv", index=False)
