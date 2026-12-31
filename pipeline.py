import random, time
from datetime import datetime, timezone
from db import connect

LOG = """INSERT ops.pipeline_run(started_at,duration_ms,rows_loaded,
         bad_rows,last_order_id,status,error) VALUES(?,?,?,?,?,?,?)"""

def run_once(con):
    started = datetime.now(timezone.utc).replace(tzinfo=None)
    t0 = time.perf_counter()
    ms = lambda: int((time.perf_counter() - t0) * 1000)
    cur = con.cursor()
    try:
        last = cur.execute("SELECT ISNULL(MAX(last_order_id),0) FROM ops.pipeline_run "
                           "WHERE status='success'").fetchval()
        cur.executemany("INSERT bronze.orders(amount) VALUES(?)",
                        [(round(random.uniform(10, 500), 2),)
                         for _ in range(random.randint(80, 120))])
        new_last = cur.execute("SELECT MAX(order_id) FROM bronze.orders").fetchval()
        rows, bad = cur.execute("""SELECT COUNT(*),
            ISNULL(SUM(CASE WHEN amount IS NULL OR amount <= 0 THEN 1 ELSE 0 END),0)
            FROM bronze.orders WHERE order_id > ? AND order_id <= ?""",
            last, new_last).fetchone()
        cur.execute("""MERGE gold.daily_sales AS t
            USING (SELECT CAST(created_at AS DATE) d, COUNT(*) n, SUM(amount) r
                   FROM bronze.orders WHERE order_id > ? AND order_id <= ?
                   AND amount > 0 GROUP BY CAST(created_at AS DATE)) AS s
            ON t.sale_date = s.d
            WHEN MATCHED THEN UPDATE SET orders += s.n, revenue += s.r
            WHEN NOT MATCHED THEN INSERT VALUES(s.d, s.n, s.r);""", last, new_last)
        cur.execute(LOG, started, ms(), rows, bad, new_last, "success", None)
        con.commit()
        print(f"success: {rows} rows, {bad} bad, {ms()} ms")
    except Exception as e:
        con.rollback()
        cur.execute(LOG, started, ms(), 0, 0, None, "failed", str(e)[:2000])
        con.commit()
        print("failed:", e)

con = connect()
while True:
    run_once(con)
    time.sleep(10)