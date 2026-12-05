#!/usr/bin/env python3
"""Load test both blogs one at a time and record RAM, CPU, storage and failures.

Usage: python3 benchmarks/stress.py [--step-seconds 12] [--only go|rust]

Each app runs alone (the other is stopped) with APP_ENV=production so request
logging is off. For every scenario the server is restarted, warmed up, and hit
with ApacheBench at rising concurrency until it breaks or the ladder ends.
"""

import argparse
import json
import os
import re
import signal
import sqlite3
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "benchmarks" / "results"
RSS_CAP_KB = 8 * 1024 * 1024  # stop a step if the server passes 8 GB
ERROR_STOP = 0.05  # stop the ladder past 5% failed requests

APPS = {
    "go": {
        "cwd": ROOT / "go-blog",
        "cmd": ["./app"],
        "port": 8000,
        "db": ROOT / "go-blog/storage/database.sqlite",
        "binary": ROOT / "go-blog/app",
    },
    "rust": {
        "cwd": ROOT / "rust-blog",
        "cmd": ["./target/release/rust-blog"],
        "port": 8001,
        "db": ROOT / "rust-blog/storage/app/database.sqlite",
        "binary": ROOT / "rust-blog/target/release/rust-blog",
    },
}

SCENARIOS = [
    {"name": "post page (light)", "path": "/posts/created-from-the-inertia-dashboard",
     "ladder": [1, 10, 100, 250, 500, 1000, 2000]},
    {"name": "1,000 posts/page", "path": "/?per_page=1000", "ladder": [1, 10, 50, 100, 200, 400]},
    {"name": "5,000 posts/page", "path": "/?per_page=5000", "ladder": [1, 5, 10, 25, 50, 100, 200]},
    {"name": "10,000 posts/page", "path": "/?per_page=10000", "ladder": [1, 5, 10, 25, 50, 100]},
    {"name": "5,000 posts, last page (offset 945k)", "path": "/?per_page=5000&page=190", "ladder": [1, 5, 10, 25, 50]},
]


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def pid_on_port(port):
    out = run(["lsof", "-ti", f"tcp:{port}", "-sTCP:LISTEN"]).stdout.split()
    return [int(p) for p in out]


def stop_port(port):
    for pid in pid_on_port(port):
        os.kill(pid, signal.SIGTERM)
    for _ in range(100):
        if not pid_on_port(port):
            return
        time.sleep(0.1)
    for pid in pid_on_port(port):
        os.kill(pid, signal.SIGKILL)


def wait_up(port, timeout=30):
    started = time.monotonic()
    while time.monotonic() - started < timeout:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/up", timeout=1)
            return time.monotonic() - started
        except Exception:
            time.sleep(0.02)
    raise RuntimeError(f"server on {port} did not come up")


def start(app):
    cfg = APPS[app]
    stop_port(cfg["port"])
    env = {**os.environ, "APP_ENV": "production", "APP_DEBUG": "false",
           "APP_URL": f"http://127.0.0.1:{cfg['port']}"}
    proc = subprocess.Popen(cfg["cmd"], cwd=cfg["cwd"], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    startup = wait_up(cfg["port"])
    return proc, startup


def cpu_seconds(text):
    # ps -o time= gives [[dd-]hh:]mm:ss.ss
    parts = text.strip().replace("-", ":").split(":")
    total = 0.0
    for part in parts:
        total = total * 60 + float(part)
    return total


def sample(pid):
    out = run(["ps", "-o", "rss=,time=", "-p", str(pid)]).stdout.split()
    if len(out) < 2:
        return None
    threads = len(run(["ps", "-M", "-p", str(pid)]).stdout.splitlines()) - 1
    return int(out[0]), cpu_seconds(out[1]), threads


class Sampler(threading.Thread):
    def __init__(self, pid):
        super().__init__(daemon=True)
        self.pid, self.stop, self.points = pid, threading.Event(), []

    def run(self):
        while not self.stop.is_set():
            point = sample(self.pid)
            if point:
                self.points.append((time.monotonic(), *point))
            time.sleep(0.25)

    def summary(self):
        if len(self.points) < 2:
            return {}
        t0, _, c0, _ = self.points[0]
        t1, _, c1, _ = self.points[-1]
        rates = []
        for (ta, _, ca, _), (tb, _, cb, _) in zip(self.points, self.points[1:]):
            if tb > ta:
                rates.append((cb - ca) / (tb - ta) * 100)
        return {
            "rss_peak_mb": round(max(p[1] for p in self.points) / 1024, 1),
            "rss_end_mb": round(self.points[-1][1] / 1024, 1),
            "cpu_avg_pct": round((c1 - c0) / (t1 - t0) * 100, 1),
            "cpu_peak_pct": round(max(rates), 1) if rates else 0,
            "threads_peak": max(p[3] for p in self.points),
        }


def parse_ab(text):
    def num(pattern, cast=float, default=None):
        match = re.search(pattern, text)
        return cast(match.group(1)) if match else default

    result = {
        "complete": num(r"Complete requests:\s+(\d+)", int, 0),
        "failed": num(r"Failed requests:\s+(\d+)", int, 0),
        "non_2xx": num(r"Non-2xx responses:\s+(\d+)", int, 0),
        "rps": num(r"Requests per second:\s+([\d.]+)"),
        "mean_ms": num(r"Time per request:\s+([\d.]+) \[ms\] \(mean\)"),
        "transfer_kbps": num(r"Transfer rate:\s+([\d.]+)"),
        "doc_bytes": num(r"Document Length:\s+(\d+)", int),
    }
    for pct in (50, 95, 99, 100):
        result[f"p{pct}_ms"] = num(rf"\n\s+{pct}%\s+(\d+)", int)
    socket_errors = re.findall(r"(apr_\w+(?:\(\))?: .+?\(\d+\)|socket: .+?\(\d+\))", text)
    result["socket_errors"] = sorted(set(socket_errors))
    if not result["complete"]:
        result["ab_tail"] = text.strip()[-400:]
    return result


def ab_step(url, concurrency, seconds):
    cmd = ["ab", "-l", "-r", "-s", "30", "-t", str(seconds), "-n", "10000000", "-c", str(concurrency), url]
    try:
        out = run(cmd, timeout=seconds + 90)
        return parse_ab(out.stdout + out.stderr), out.returncode
    except subprocess.TimeoutExpired:
        return {"complete": 0, "failed": 0, "non_2xx": 0, "socket_errors": ["ab timed out"]}, -1


def watch_cap(proc, pid, stop):
    while not stop.is_set():
        point = sample(pid)
        if point and point[0] > RSS_CAP_KB:
            run(["pkill", "-f", "ab -l -r"])
            stop.set()
            return
        time.sleep(0.25)


def db_files(path):
    sizes = {}
    for suffix in ("", "-wal", "-shm"):
        file = Path(str(path) + suffix)
        sizes[file.name] = file.stat().st_size if file.exists() else 0
    return sizes


def sessions(path):
    with sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=30) as conn:
        return conn.execute("select count(*) from sessions").fetchone()[0]


def bench_app(app, step_seconds):
    cfg = APPS[app]
    report = {"app": app, "scenarios": []}
    report["storage_before"] = db_files(cfg["db"])
    report["sessions_before"] = sessions(cfg["db"])

    # Idle footprint and cold start.
    proc, startup = start(app)
    time.sleep(2)
    rss, _, threads = sample(proc.pid)
    report["startup_s"] = round(startup, 3)
    report["idle_rss_mb"] = round(rss / 1024, 1)
    report["idle_threads"] = threads
    proc.terminate()
    proc.wait()

    for scenario in SCENARIOS:
        url = f"http://127.0.0.1:{cfg['port']}{scenario['path']}"
        proc, _ = start(app)
        for _ in range(3):
            urllib.request.urlopen(url, timeout=120).read()
        steps = []
        for concurrency in scenario["ladder"]:
            stop = threading.Event()
            sampler = Sampler(proc.pid)
            sampler.start()
            capper = threading.Thread(target=watch_cap, args=(proc, proc.pid, stop), daemon=True)
            capper.start()
            ab_result, code = ab_step(url, concurrency, step_seconds)
            stop.set()
            sampler.stop.set()
            sampler.join()
            alive = proc.poll() is None
            step = {"concurrency": concurrency, **ab_result, **sampler.summary(), "server_alive": alive}
            total = max(step["complete"], 1)
            step["error_rate"] = round((step["failed"] + step["non_2xx"]) / total, 4)
            capped = step.get("rss_peak_mb", 0) * 1024 > RSS_CAP_KB
            step["stopped_by"] = (
                "server crashed" if not alive else
                "RAM cap (8 GB)" if capped else
                "errors > 5%" if step["error_rate"] > ERROR_STOP or step["complete"] == 0 else
                None
            )
            steps.append(step)
            print(f"[{app}] {scenario['name']:38} c={concurrency:<5} rps={step.get('rps')} "
                  f"p50={step.get('p50_ms')} p99={step.get('p99_ms')} err={step['error_rate']} "
                  f"rss={step.get('rss_peak_mb')}MB cpu={step.get('cpu_avg_pct')}% {step['stopped_by'] or ''}",
                  flush=True)
            if step["stopped_by"]:
                break
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                proc.kill()
        else:
            report.setdefault("crash_logs", []).append(proc.stderr.read()[-4000:])
        report["scenarios"].append({**scenario, "steps": steps})

    stop_port(cfg["port"])
    report["storage_after"] = db_files(cfg["db"])
    report["sessions_after"] = sessions(cfg["db"])
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--step-seconds", type=int, default=12)
    parser.add_argument("--only", choices=list(APPS))
    args = parser.parse_args()

    RESULTS.mkdir(parents=True, exist_ok=True)
    for port in (8000, 8001):
        stop_port(port)
    for app in [args.only] if args.only else list(APPS):
        report = bench_app(app, args.step_seconds)
        (RESULTS / f"stress-{app}.json").write_text(json.dumps(report, indent=2))
        print(f"wrote {RESULTS / f'stress-{app}.json'}", flush=True)


if __name__ == "__main__":
    main()
