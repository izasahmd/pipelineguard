import sys, time
from db import connect

fault = sys.argv[1] if len(sys.argv) > 1 else ""
if fault not in ("blocking", "volume", "bad_data"):
    sys.exit("Use: python inject.py blocking | volume | bad_data")

log = connect(autocommit=True)
fault_id = log.execute("""INSERT ops.fault_event(fault_type,started_at)
    OUTPUT inserted.fault_id VALUES(?,SYSUTCDATETIME())""", fault).fetchval()
print(fault, "started")
try:
    if fault == "blocking":
        con = connect()
        con.execute("SELECT COUNT(*) FROM gold.daily_sales "
                    "WITH (TABLOCKX, HOLDLOCK)").fetchone()
        time.sleep(60)
        con.rollback()
    else:
        count, amount = (100000, 50) if fault == "volume" else (50, -1)
        con = connect(autocommit=True)
        for _ in range(6):
            con.execute(f"""INSERT bronze.orders(amount)
                SELECT TOP ({count}) {amount}
                FROM sys.all_objects a CROSS JOIN sys.all_objects b""")
            time.sleep(10)
finally:
    log.execute("UPDATE ops.fault_event SET ended_at=SYSUTCDATETIME() "
                "WHERE fault_id=?", fault_id)
    print(fault, "ended")