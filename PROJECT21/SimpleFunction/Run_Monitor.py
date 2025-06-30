import subprocess
import time
from datetime import datetime, timedelta

start_time = datetime.now()
end_time = start_time + timedelta(hours=8)

print(f"Starting monitoring at: {start_time}")
print(f"Will run until: {end_time}")

while datetime.now() < end_time:
    try:
        subprocess.run(["python3", "Stock_Monitor.py"])
    except Exception as e:
        print(f"Error occurred: {e}")
        time.sleep(5)  # Wait 5 seconds before retrying

print("8-hour monitoring period completed")