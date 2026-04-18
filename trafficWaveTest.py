import requests
import socket
import time
import csv
import threading
import subprocess
import urllib3
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

HTTP_T = "http://example.com"
HTTPS_T = "https://example.com"
PORT = 80
HTTPS_PORT = 443

# config per wave
WAVES = {
    "low":    {"threads": 5,  "requests": 20},
    "medium": {"threads": 20, "requests": 100},
    "high":   {"threads": 50, "requests": 200},
}

# metrics container
class Metrics:
    def __init__(self):
        self.lock = threading.Lock()
        self.success = 0
        self.fail = 0
        self.total_time = 0
        self.bytes = 0

    def log(self, success, duration, byte_count):
        with self.lock:
            if success:
                self.success += 1
            else:
                self.fail += 1
            self.total_time += duration
            self.bytes += byte_count

# HTTP test
def http_test(metrics):
    start = time.time()
    try:
        r = requests.get(f"{HTTP_T}", timeout=1)
        metrics.log(True, time.time() - start, len(r.content))
        # print("HTTP success")
    except:
        metrics.log(False, time.time() - start, 0)

# HTTPS test
def https_test(metrics):
    start = time.time()
    try:
        r = requests.get(f"{HTTPS_T}", verify=False, timeout=1)
        metrics.log(True, time.time() - start, len(r.content))
        # print("HTTPS success")
    except:
        metrics.log(False, time.time() - start, 0)

# worker
def worker(test_func, metrics, count):
    for _ in range(count):
        test_func(metrics)

# run wave
def run_wave(name, config):
    print(f"\n=== Running {name.upper()} wave ===")

    metrics = Metrics()
    threads = []

    tests = [http_test, https_test]

    start_time = time.time()

    for test in tests:
        for _ in range(config["threads"]):
            t = threading.Thread(
                target=worker,
                args=(test, metrics, config["requests"])
            )
            t.start()
            threads.append(t)

    for t in threads:
        t.join()

    total_duration = time.time() - start_time

    # write csv
    filename = f"{name}_wave.csv"

    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)

        writer.writerow([
            "timestamp",
            "total_requests",
            "success",
            "fail",
            "avg_latency",
            "total_bytes",
            "requests_per_sec"
        ])

        total_requests = metrics.success + metrics.fail
        avg_latency = (
            metrics.total_time / total_requests if total_requests else 0
        )
        rps = total_requests / total_duration if total_duration else 0

        writer.writerow([
            datetime.now(),
            total_requests,
            metrics.success,
            metrics.fail,
            round(avg_latency, 4),
            metrics.bytes,
            round(rps, 2)
        ])

    print(f"{name} wave complete → {filename}")

# main
if __name__ == "__main__":
    for name, config in WAVES.items():
        run_wave(name, config)
