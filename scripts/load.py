"""Generate traffic so the Grafana dashboard has data. Standard library only.

Usage:  python scripts/load.py [seconds] [base_url]
"""
import json
import random
import sys
import time
import urllib.error
import urllib.request

DURATION = int(sys.argv[1]) if len(sys.argv) > 1 else 120
BASE = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8080"

# (method, path, body, weight)
TRAFFIC = [
    ("GET", "/health", None, 5),
    ("GET", "/tasks", None, 10),
    ("POST", "/tasks", {"title": "demo task"}, 6),
    ("GET", "/slow", None, 3),
    ("GET", "/error", None, 1),       # ~4% errors: below the alert threshold
]


def call(method, path, body):
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status
    except urllib.error.HTTPError as err:
        return err.code


def main():
    population = [t for t in TRAFFIC for _ in range(t[3])]
    end = time.time() + DURATION
    sent = 0
    print(f"Sending traffic to {BASE} for {DURATION}s (Ctrl+C to stop)")
    while time.time() < end:
        method, path, body, _ = random.choice(population)
        status = call(method, path, body)
        sent += 1
        if sent % 25 == 0:
            print(f"  {sent} requests sent (last: {method} {path} -> {status})")
        time.sleep(random.uniform(0.05, 0.25))
    print(f"Done. {sent} requests sent.")


if __name__ == "__main__":
    main()
