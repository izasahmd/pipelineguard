import subprocess, sys, time
from db import connect

print("Collecting 10 minutes of normal runs for training...")
time.sleep(600)

# everything before this time is training data, everything after is test data
start = connect(autocommit=True).execute("SELECT SYSUTCDATETIME()").fetchval()
with open("experiment_start.txt", "w") as file:
    file.write(start.strftime("%Y-%m-%d %H:%M:%S.%f"))

for round_no in range(1, 4):
    for fault in ["blocking", "volume", "bad_data"]:
        print(f"Round {round_no}: {fault}")
        subprocess.run([sys.executable, "inject.py", fault], check=True)
        time.sleep(120)
print("Experiment finished. Now run: python detect.py")
