import json, time, urllib.request
from db import connect

db = connect(autocommit=True)
db.execute("""IF OBJECT_ID('ops.incident_action') IS NULL
CREATE TABLE ops.incident_action(id INT IDENTITY PRIMARY KEY,
  at DATETIME2 DEFAULT SYSUTCDATETIME(), cause VARCHAR(20),
  evidence NVARCHAR(500), approved BIT, result NVARCHAR(500))""")
db.execute("""IF OBJECT_ID('ops.quarantine_orders') IS NULL
CREATE TABLE ops.quarantine_orders(order_id BIGINT, amount DECIMAL(10,2),
  created_at DATETIME2)""")

def find_blocker():
    row = db.execute("""SELECT TOP 1 blocking_session_id, wait_time
        FROM sys.dm_exec_requests WHERE blocking_session_id > 0
        AND wait_time > 5000 AND database_id = DB_ID()""").fetchone()
    return (row[0], row[1]) if row else None

def latest_run():
    return db.execute("""SELECT TOP 1 run_id, rows_loaded, ISNULL(bad_rows,0)
        FROM ops.pipeline_run ORDER BY run_id DESC""").fetchone()

def kill_blocker():
    blocker = find_blocker()          # check again: it may have cleared
    if not blocker:
        return "Blocking had already cleared"
    db.execute(f"KILL {int(blocker[0])}")
    return f"Killed session {blocker[0]}"

def quarantine():
    count = db.execute("""SET NOCOUNT ON;
        DELETE bronze.orders
        OUTPUT deleted.order_id, deleted.amount, deleted.created_at
        INTO ops.quarantine_orders
        WHERE amount <= 0;
        SELECT @@ROWCOUNT;""").fetchval()
    return f"Quarantined {count} rows"

def summarise(cause, evidence, result):
    prompt = (f"Write a 3 sentence incident report. Cause: {cause}. "
              f"Evidence: {evidence}. Outcome: {result}. Use only these facts.")
    body = json.dumps({"model": "llama3.2", "prompt": prompt, "stream": False})
    try:
        request = urllib.request.Request(
            "http://localhost:11434/api/generate", body.encode(),
            {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=120) as reply:
            return json.load(reply)["response"].strip()
    except Exception:
        return f"Cause: {cause}. Evidence: {evidence}. Outcome: {result}."

def handle(cause, evidence, action):
    print(f"\nINCIDENT: {cause}\nEvidence: {evidence}")
    approved, result = False, "No safe automatic fix; check the source system"
    if action:
        approved = input(f"Apply fix '{action.__name__}'? (y/n): ").lower() == "y"
        result = action() if approved else "Fix rejected by operator"
    print("Outcome:", result)
    db.execute("""INSERT ops.incident_action(cause,evidence,approved,result)
        VALUES(?,?,?,?)""", cause, evidence, approved, result)
    report = summarise(cause, evidence, result)
    print(report)
    with open("incident_reports.md", "a", encoding="utf-8") as file:
        file.write(f"## {cause} ({time.ctime()})\n\n{report}\n\n")

seen = latest_run()[0]
quiet_until = {}
print("Watching for incidents. Press Ctrl+C to stop.")
while True:
    found = None
    blocker = find_blocker()
    run = latest_run()
    if blocker:
        found = ("blocking",
                 f"session {blocker[0]} blocked a query for {blocker[1]} ms",
                 kill_blocker)
    elif run[0] > seen and run[2] > 0:
        found = ("bad_data", f"run {run[0]} had {run[2]} bad rows", quarantine)
    elif run[0] > seen and run[1] > 1000:
        found = ("volume", f"run {run[0]} loaded {run[1]} rows", None)
    seen = run[0]
    # one prompt per cause every 2 minutes, to avoid alert noise
    if found and time.time() > quiet_until.get(found[0], 0):
        handle(*found)
        quiet_until[found[0]] = time.time() + 120
    time.sleep(3)
