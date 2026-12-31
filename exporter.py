import time
from prometheus_client import Gauge, start_http_server
from db import connect

names = ["duration_ms", "rows", "bad_rows", "failed",
         "seconds_since_run", "fault_active"]
gauges = {n: Gauge(f"pipeline_{n}", n) for n in names}

QUERY = """SELECT TOP 1 duration_ms, rows_loaded, ISNULL(bad_rows,0),
  CASE WHEN status='failed' THEN 1 ELSE 0 END,
  DATEDIFF(SECOND, started_at, SYSUTCDATETIME()),
  (SELECT COUNT(*) FROM ops.fault_event WHERE ended_at IS NULL)
  FROM ops.pipeline_run ORDER BY run_id DESC"""

start_http_server(8000)
con = connect(autocommit=True)
print("Exporter running on port 8000")
while True:
    row = con.execute(QUERY).fetchone()
    for name, value in zip(names, row):
        gauges[name].set(value)
    time.sleep(5)