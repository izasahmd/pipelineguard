import os, pyodbc
from dotenv import load_dotenv
load_dotenv()

def connect(database="PipelineGuard", autocommit=False):
    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost,14333;"
        f"DATABASE={database};UID=sa;PWD={{{os.environ['SA_PASSWORD']}}};"
        "TrustServerCertificate=yes", autocommit=autocommit)