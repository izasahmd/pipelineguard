from db import connect
con = connect(autocommit=True)
con.execute("""IF OBJECT_ID('ops.fault_event') IS NULL
CREATE TABLE ops.fault_event(fault_id INT IDENTITY PRIMARY KEY,
  fault_type VARCHAR(20), started_at DATETIME2, ended_at DATETIME2)""")
con.execute("""IF COL_LENGTH('ops.pipeline_run','bad_rows') IS NULL
ALTER TABLE ops.pipeline_run ADD bad_rows INT""")
print("Fault tables ready")