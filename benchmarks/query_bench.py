#!/usr/bin/env python3
"""Time the SQL each listing page runs, straight against SQLite, and measure
how the database file splits between tables and indexes.

Usage: python3 benchmarks/query_bench.py  ->  benchmarks/results/queries.json
"""

import json
import sqlite3
import statistics
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DBS = {
    "go": ROOT / "go-blog/storage/database.sqlite",
    "rust": ROOT / "rust-blog/storage/app/database.sqlite",
}
LISTING = ("select * from posts where published_at is not null "
           "order by published_at desc, id desc limit ? offset ?")
ADMIN = "select * from posts order by created_at desc, id desc limit ? offset ?"
COUNT_PUBLIC = "select count(*) from posts where published_at is not null"
COUNT_ALL = "select count(*) from posts"
USERS = "select * from users where id in (select distinct user_id from posts limit 1)"


def median_ms(conn, sql, args=(), runs=5):
    times = []
    for _ in range(runs):
        started = time.perf_counter()
        conn.execute(sql, args).fetchall()
        times.append((time.perf_counter() - started) * 1000)
    return round(statistics.median(times), 2)


def plan(conn, sql, args=()):
    return " | ".join(row[-1] for row in conn.execute("explain query plan " + sql, args))


def bench(path):
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    published = conn.execute(COUNT_PUBLIC).fetchone()[0]
    total = conn.execute(COUNT_ALL).fetchone()[0]
    rows = []
    for per_page in (1000, 5000, 10000):
        last_page = -(-published // per_page)
        for label, page in (("first", 1), ("middle", last_page // 2), ("last", last_page)):
            offset = (page - 1) * per_page
            rows.append({
                "query": "public listing", "per_page": per_page, "page": page, "position": label,
                "offset": offset, "ms": median_ms(conn, LISTING, (per_page, offset)),
            })
        rows.append({
            "query": "admin listing", "per_page": per_page, "page": 1, "position": "first",
            "offset": 0, "ms": median_ms(conn, ADMIN, (per_page, 0)),
        })
    counts = {
        "count_public_ms": median_ms(conn, COUNT_PUBLIC),
        "count_all_ms": median_ms(conn, COUNT_ALL),
        "slug_lookup_ms": median_ms(conn, "select * from posts where slug = ? and published_at is not null",
                                    ("created-from-the-inertia-dashboard",)),
    }
    plans = {
        "public listing": plan(conn, LISTING, (1000, 0)),
        "admin listing": plan(conn, ADMIN, (1000, 0)),
        "count public": plan(conn, COUNT_PUBLIC),
    }
    try:
        objects = [{"name": name, "mb": round(size / 1e6, 1)} for name, size in conn.execute(
            "select name, sum(pgsize) from dbstat group by name order by 2 desc")]
    except sqlite3.OperationalError:
        objects = []
    sessions = conn.execute("select count(*) from sessions").fetchone()[0]
    file_mb = {p.name: round(p.stat().st_size / 1e6, 1) for p in path.parent.glob(path.name + "*")}
    conn.close()
    return {"posts_total": total, "posts_published": published, "listing": rows, **counts,
            "plans": plans, "objects": objects, "sessions_rows": sessions, "files_mb": file_mb}


def main():
    report = {"sqlite_version": sqlite3.sqlite_version, **{app: bench(path) for app, path in DBS.items()}}
    out = ROOT / "benchmarks/results/queries.json"
    out.write_text(json.dumps(report, indent=2))
    print("wrote", out)


if __name__ == "__main__":
    main()
