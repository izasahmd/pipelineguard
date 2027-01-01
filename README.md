# PipelineGuard

An AIOps project that monitors a data pipeline, injects real faults into it and visualises their impact. Automated detection and recovery are the next goals.

## Architecture

```mermaid
flowchart LR
  P[Python pipeline] --> S[(SQL Server)]
  I[Fault injector] --> S
  S --> E[Python exporter]
  E --> R[Prometheus]
  R --> G[Grafana]
```

## Tech stack

Python, SQL Server 2022, Docker Compose, Prometheus, Grafana

## Features

- Loads orders into a `bronze` table and summarises them into a `gold` table, using a watermark for incremental processing
- Logs duration, row count, bad rows and status for every run
- Injects faults and records their start and end times
- Shows pipeline health on a Grafana dashboard

| Fault | What it does | Where it shows |
|---|---|---|
| `blocking` | Locks the gold table for 60 seconds | Time since last run |
| `volume` | Inserts large batches of rows | Rows per run |
| `bad_data` | Inserts negative amounts | Bad rows |

## Dashboard

![PipelineGuard dashboard](docs/dashboard.png)

## Getting started

**Prerequisites:** Docker Desktop, Python 3, Git and ODBC Driver 18 for SQL Server.

1. Create a `.env` file with a strong password:

   ```
   SA_PASSWORD=<your-password>
   ```

2. Install dependencies and start the services:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install pyodbc python-dotenv prometheus-client
   docker compose up -d
   ```

3. Wait about a minute for SQL Server, then create the tables:

   ```powershell
   python setup_db.py
   python setup_faults.py
   ```

4. Run these in separate terminals:

   ```powershell
   python pipeline.py
   python exporter.py
   ```

5. Inject a fault from another terminal:

   ```powershell
   python inject.py blocking   # or volume, bad_data
   ```

6. Open Grafana at http://localhost:3000 and add Prometheus (`http://prometheus:9090`) as a data source. Then create panels for `pipeline_duration_ms`, `pipeline_rows`, `pipeline_bad_rows`, `pipeline_seconds_since_run` and `pipeline_fault_active`.

## Roadmap

- [x] Pipeline with run logging
- [x] Fault injection
- [x] Metrics and dashboard
- [ ] Anomaly detection (rules compared with machine learning)
- [ ] Alert correlation and root cause analysis
- [ ] Incident summaries and approval-gated fixes
- [ ] Tests, CI/CD and Azure deployment

## Results

| Detector | Faults caught | Precision | Avg delay (s) |
|---|---|---|---|
| Rules | 9/9 | 1.00 | 22.2 |
| Isolation Forest | 6/9 | 0.88 | 30.9 |
| Local Outlier Factor | 9/9 | 0.91 | 22.2 |

Root cause was correct for 9/9 faults, with 3 false-alarm incidents.
Faults were simulated on a local setup.