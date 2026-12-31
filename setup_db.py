from db import connect

connect("master", autocommit=True).execute(
    "IF DB_ID('PipelineGuard') IS NULL CREATE DATABASE PipelineGuard")

con = connect(autocommit=True)
for schema in ("bronze", "gold", "ops"):
    con.execute(f"IF SCHEMA_ID('{schema}') IS NULL EXEC('CREATE SCHEMA {schema}')")

con.execute("""IF OBJECT_ID('bronze.orders') IS NULL
CREATE TABLE bronze.orders(order_id BIGINT IDENTITY PRIMARY KEY,
  amount DECIMAL(10,2), created_at DATETIME2 DEFAULT SYSUTCDATETIME())""")
con.execute("""IF OBJECT_ID('gold.daily_sales') IS NULL
CREATE TABLE gold.daily_sales(sale_date DATE PRIMARY KEY,
  orders INT, revenue DECIMAL(18,2))""")
con.execute("""IF OBJECT_ID('ops.pipeline_run') IS NULL
CREATE TABLE ops.pipeline_run(run_id INT IDENTITY PRIMARY KEY,
  started_at DATETIME2, duration_ms INT, rows_loaded INT,
  last_order_id BIGINT, status VARCHAR(10), error NVARCHAR(2000))""")
print("Database ready")