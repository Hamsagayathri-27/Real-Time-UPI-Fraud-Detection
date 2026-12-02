"""Backfill demo history:  python seed.py --n 4000 --days 14"""
import argparse
import time

from app import db, seed

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=4000)
    ap.add_argument("--days", type=int, default=14)
    a = ap.parse_args()
    db.init()
    t0 = time.time()
    seed.run(a.n, a.days)
    print(f"seeded {seed.progress['done']} transactions in {time.time() - t0:.0f}s")
