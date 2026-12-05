#!/usr/bin/env python3
"""Time clean, incremental and cross builds, package a deploy bundle, and
simulate a production deploy (unpack, migrate --force, start, health check).

Usage: python3 benchmarks/build_deploy.py
Writes benchmarks/results/build-deploy.json. Module and crate downloads are
already cached on this machine, so clean builds measure compiling, not downloading.
"""

import json
import os
import shutil
import subprocess
import tarfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "benchmarks" / "results"
WORK = Path(os.environ.get("BENCH_WORK", ROOT / "benchmarks" / ".work"))
GO = ROOT / "go-blog"
RUST = ROOT / "rust-blog"


def timed(cmd, cwd, env=None, timeout=1800):
    started = time.monotonic()
    proc = subprocess.run(cmd, cwd=cwd, env={**os.environ, **(env or {})},
                          capture_output=True, text=True, timeout=timeout)
    seconds = round(time.monotonic() - started, 2)
    ok = proc.returncode == 0
    print(f"{'ok ' if ok else 'ERR'} {seconds:8.2f}s  {' '.join(cmd)}  ({cwd.name})", flush=True)
    return {"seconds": seconds, "ok": ok, "tail": "" if ok else (proc.stdout + proc.stderr)[-1500:]}


def size_mb(path):
    path = Path(path)
    if path.is_file():
        return round(path.stat().st_size / 1e6, 2)
    return round(sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / 1e6, 2)


def bundle(name, files):
    out = WORK / f"{name}.tar.gz"
    with tarfile.open(out, "w:gz") as tar:
        for src, arc in files:
            tar.add(src, arcname=arc)
    return out


def file_kind(path):
    return subprocess.run(["file", "-b", str(path)], capture_output=True, text=True).stdout.strip()[:90]


def deploy_sim(name, tarball, binary_name, env_lines, port):
    """Unpack the bundle somewhere new, migrate a fresh database and start it."""
    target = WORK / f"deploy-{name}"
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    started = time.monotonic()
    with tarfile.open(tarball) as tar:
        tar.extractall(target, filter="tar")
    (target / "storage/app").mkdir(parents=True, exist_ok=True)
    (target / ".env").write_text("\n".join(env_lines) + "\n")
    unpacked = time.monotonic()
    migrate = timed([f"./{binary_name}", "migrate", "--force"], target)
    migrated = time.monotonic()
    proc = subprocess.Popen([f"./{binary_name}"], cwd=target, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    up = None
    while time.monotonic() - migrated < 30:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/up", timeout=1)
            up = time.monotonic()
            break
        except Exception:
            time.sleep(0.02)
    home = None
    if up:
        try:
            home = urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=10).status
        except Exception as error:  # noqa: BLE001
            home = str(error)
    proc.terminate()
    proc.wait()
    return {
        "unpack_s": round(unpacked - started, 3),
        "migrate_s": migrate["seconds"],
        "migrate_ok": migrate["ok"],
        "migrate_error": migrate["tail"],
        "start_to_healthy_s": round(up - migrated, 3) if up else None,
        "total_s": round((up or time.monotonic()) - started, 3),
        "home_status": home,
    }


def go_results():
    r = {}
    gocache = WORK / "gocache-native"
    shutil.rmtree(gocache, ignore_errors=True)
    r["frontend_build"] = timed(["npm", "run", "build"], GO)
    r["clean_build_native"] = timed(["go", "build", "-o", str(WORK / "go-app-darwin"), "."], GO, {"GOCACHE": str(gocache)})
    (GO / "handlers/posts/posts.go").touch()
    r["incremental_build"] = timed(["go", "build", "-o", str(WORK / "go-app-darwin"), "."], GO, {"GOCACHE": str(gocache)})
    linux_cache = WORK / "gocache-linux"
    shutil.rmtree(linux_cache, ignore_errors=True)
    r["clean_build_linux_amd64"] = timed(
        ["go", "build", "-trimpath", "-ldflags=-s -w", "-o", str(WORK / "go-app-linux"), "."], GO,
        {"GOCACHE": str(linux_cache), "GOOS": "linux", "GOARCH": "amd64", "CGO_ENABLED": "0"})
    r["tests"] = timed(["go", "test", "./...", "-count=1"], GO)
    r["binary_native_mb"] = size_mb(WORK / "go-app-darwin")
    r["binary_linux_mb"] = size_mb(WORK / "go-app-linux")
    r["binary_linux_kind"] = file_kind(WORK / "go-app-linux")
    r["public_build_mb"] = size_mb(GO / "public/build")
    linux = bundle("go-linux", [(WORK / "go-app-linux", "app"), (GO / "public", "public")])
    native = bundle("go-darwin", [(WORK / "go-app-darwin", "app"), (GO / "public", "public")])
    r["bundle_linux_gz_mb"] = size_mb(linux)
    r["bundle_contents"] = "app binary (views, migrations embedded) + public/"
    r["deploy_sim"] = deploy_sim("go", native, "app", [
        'APP_NAME="Go Blog"', "APP_ENV=production", "APP_DEBUG=false",
        f"APP_KEY={env_value(GO / '.env', 'APP_KEY')}", "APP_URL=http://127.0.0.1:9100", "SERVER_PORT=9100",
        "DATABASE_URL=sqlite:storage/database.sqlite", "SESSION_DRIVER=database", "CACHE_STORE=database",
        "QUEUE_CONNECTION=database", "LOG_CHANNEL=stderr",
    ], 9100)
    return r


def rust_results():
    r = {}
    target = WORK / "rust-target"
    shutil.rmtree(target, ignore_errors=True)
    r["frontend_build"] = timed(["npm", "run", "build"], RUST)
    # The starter's .cargo/config.toml shares compiled dependencies between every
    # Laravel Rust project on the machine, so a truly clean build needs its own build-dir too.
    r["release_build_shared_cache"] = timed(["cargo", "build", "--release"], RUST, {"CARGO_TARGET_DIR": str(target)})
    clean_dir = WORK / "rust-build-dir"
    shutil.rmtree(clean_dir, ignore_errors=True)
    r["clean_build_release"] = timed(["cargo", "build", "--release"], RUST,
                                     {"CARGO_TARGET_DIR": str(WORK / "rust-target-clean"),
                                      "CARGO_BUILD_BUILD_DIR": str(clean_dir)})
    (RUST / "src/http/handlers/posts.rs").touch()
    r["incremental_build_release"] = timed(["cargo", "build", "--release"], RUST, {"CARGO_TARGET_DIR": str(target)})
    (RUST / "src/http/handlers/posts.rs").touch()
    r["incremental_build_debug"] = timed(["cargo", "build"], RUST)
    linux_target = WORK / "rust-target-linux"
    shutil.rmtree(linux_target, ignore_errors=True)
    r["clean_build_linux_amd64"] = timed(
        ["cargo", "zigbuild", "--release", "--target", "x86_64-unknown-linux-gnu"], RUST,
        {"CARGO_TARGET_DIR": str(linux_target), "CARGO_BUILD_BUILD_DIR": str(WORK / "rust-build-dir-linux")})
    r["tests"] = timed(["cargo", "test"], RUST)
    native_bin = target / "release/rust-blog"
    linux_bin = linux_target / "x86_64-unknown-linux-gnu/release/rust-blog"
    r["binary_native_mb"] = size_mb(native_bin)
    r["binary_linux_mb"] = size_mb(linux_bin) if linux_bin.exists() else None
    r["binary_linux_kind"] = file_kind(linux_bin) if linux_bin.exists() else None
    r["public_build_mb"] = size_mb(RUST / "public/build")
    views = RUST / "resources/views"
    if linux_bin.exists():
        linux = bundle("rust-linux", [(linux_bin, "rust-blog"), (RUST / "public", "public"), (views, "resources/views")])
        r["bundle_linux_gz_mb"] = size_mb(linux)
    native = bundle("rust-darwin", [(native_bin, "rust-blog"), (RUST / "public", "public"), (views, "resources/views")])
    r["bundle_contents"] = "rust-blog binary (migrations embedded) + public/ + resources/views/"
    r["deploy_sim"] = deploy_sim("rust", native, "rust-blog", [
        'APP_NAME="Rust Blog"', "APP_ENV=production", "APP_DEBUG=false",
        f"APP_KEY={env_value(RUST / '.env', 'APP_KEY')}", "APP_URL=http://127.0.0.1:9101", "SERVER_PORT=9101",
        "DB_CONNECTION=sqlite", "DATABASE_URL=sqlite://storage/app/database.sqlite?mode=rwc&journal_mode=wal",
        "SESSION_DRIVER=database", "CACHE_STORE=database", "QUEUE_CONNECTION=database", "LOG_CHANNEL=stderr",
    ], 9101)
    return r


def env_value(path, key):
    for line in path.read_text().splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1]
    return ""


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    report = {
        "machine": subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip(),
        "go_version": subprocess.run(["go", "version"], capture_output=True, text=True).stdout.strip(),
        "rust_version": subprocess.run(["rustc", "--version"], capture_output=True, text=True).stdout.strip(),
        "go": go_results(),
        "rust": rust_results(),
    }
    (RESULTS / "build-deploy.json").write_text(json.dumps(report, indent=2))
    print("wrote", RESULTS / "build-deploy.json")


if __name__ == "__main__":
    main()
