"""Measure GET /orders latency and SQL query count against the local orders.db.

Usage: python scripts/bench.py [--status paid] [--page 1] [--runs 10]
"""
import argparse
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import event  # noqa: E402

from app.db import engine  # noqa: E402
from app.main import app  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--status", default="paid")
parser.add_argument("--page", type=int, default=1)
parser.add_argument("--runs", type=int, default=10)
args = parser.parse_args()

counter = {"queries": 0, "rows": 0}


@event.listens_for(engine, "after_cursor_execute")
def _count(conn, cursor, statement, parameters, context, executemany):
    counter["queries"] += 1
    if cursor.rowcount and cursor.rowcount > 0:
        counter["rows"] += cursor.rowcount


client = TestClient(app)
url = f"/orders?status={args.status}&page={args.page}"
client.get(url)  # warm-up

timings, queries = [], []
for _ in range(args.runs):
    counter["queries"] = 0
    t0 = time.perf_counter()
    resp = client.get(url)
    timings.append((time.perf_counter() - t0) * 1000)
    queries.append(counter["queries"])
    resp.raise_for_status()

timings.sort()
p95 = timings[max(0, int(round(0.95 * len(timings))) - 1)]
print(f"GET {url}  runs={args.runs}")
print(f"  p50 = {statistics.median(timings):7.0f} ms")
print(f"  p95 = {p95:7.0f} ms   (target < 300 ms)")
print(f"  SQL queries per request = {queries[-1]}")
print(f"  orders returned = {len(resp.json()['orders'])}, total = {resp.json()['total']}")
