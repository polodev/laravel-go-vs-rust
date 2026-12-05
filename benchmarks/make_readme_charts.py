#!/usr/bin/env python3
"""Draw the README's SVG charts from benchmarks/results/*.json (no dependencies).

Usage: python3 benchmarks/make_readme_charts.py  ->  docs/charts/*.svg
"""

import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "benchmarks/results"
OUT = ROOT / "docs/charts"
COLORS = {"go": "#00A7D0", "rust": "#CE422B"}
NAMES = {"go": "Laravel for Go", "rust": "Laravel for Rust"}
FONT = "font-family='-apple-system,Segoe UI,Helvetica,Arial,sans-serif'"
PANELS = ["post page (light)", "1,000 posts/page", "5,000 posts/page", "10,000 posts/page"]


def nice_max(value):
    if value <= 0:
        return 1
    magnitude = 10 ** (len(str(int(value))) - 1)
    for step in (1, 2, 2.5, 5, 10):
        if value <= step * magnitude:
            return step * magnitude
    return 10 * magnitude


def fmt(value):
    if value >= 10000:
        return f"{value / 1000:.0f}k"
    if value >= 1000:
        return f"{value / 1000:.1f}k".replace(".0k", "k")
    if value == int(value) or value >= 100:
        return f"{value:.0f}"
    return f"{value:.1f}"


def panel(x0, y0, w, h, title, series, unit):
    """One line chart: x = concurrency (evenly spaced), y = metric."""
    xs = sorted({c for points in series.values() for c, _ in points})
    top = nice_max(max((v for points in series.values() for _, v in points), default=1))
    left, bottom, right, head = 46, 34, 12, 30
    pw, ph = w - left - right, h - bottom - head
    px = lambda c: x0 + left + (xs.index(c) / max(len(xs) - 1, 1)) * pw  # noqa: E731
    py = lambda v: y0 + head + ph - (v / top) * ph  # noqa: E731
    out = [f"<text x='{x0 + left}' y='{y0 + 18}' font-size='13' font-weight='600' fill='#1c1917' {FONT}>"
           f"{escape(title)}</text>"]
    for i in range(5):
        v = top * i / 4
        y = py(v)
        out.append(f"<line x1='{x0 + left}' x2='{x0 + left + pw}' y1='{y:.1f}' y2='{y:.1f}' stroke='#e7e5e4'/>")
        out.append(f"<text x='{x0 + left - 6}' y='{y + 4:.1f}' font-size='10' fill='#78716c' text-anchor='end' "
                   f"{FONT}>{fmt(v)}</text>")
    for c in xs:
        out.append(f"<text x='{px(c):.1f}' y='{y0 + head + ph + 16}' font-size='10' fill='#78716c' "
                   f"text-anchor='middle' {FONT}>{c}</text>")
    out.append(f"<text x='{x0 + left + pw / 2:.1f}' y='{y0 + h - 2}' font-size='10' fill='#a8a29e' "
               f"text-anchor='middle' {FONT}>users at once</text>")
    out.append(f"<text x='{x0 + 10}' y='{y0 + head + ph / 2:.1f}' font-size='10' fill='#a8a29e' "
               f"text-anchor='middle' transform='rotate(-90 {x0 + 10} {y0 + head + ph / 2:.1f})' {FONT}>"
               f"{escape(unit)}</text>")
    for app, points in series.items():
        if not points:
            continue
        path = " ".join(f"{'M' if i == 0 else 'L'}{px(c):.1f},{py(v):.1f}" for i, (c, v) in enumerate(points))
        out.append(f"<path d='{path}' fill='none' stroke='{COLORS[app]}' stroke-width='2.2'/>")
        for c, v in points:
            out.append(f"<circle cx='{px(c):.1f}' cy='{py(v):.1f}' r='3' fill='{COLORS[app]}'/>")
    return out


def legend(x, y):
    out = []
    for i, app in enumerate(("go", "rust")):
        cx = x + i * 150
        out.append(f"<rect x='{cx}' y='{y - 9}' width='14' height='4' rx='2' fill='{COLORS[app]}'/>")
        out.append(f"<text x='{cx + 20}' y='{y - 3}' font-size='12' fill='#44403c' {FONT}>{NAMES[app]}</text>")
    return out


def svg(width, height, body, title):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {width} {height}' width='{width}' "
            f"height='{height}' role='img' aria-label='{escape(title)}'>"
            f"<rect width='{width}' height='{height}' rx='12' fill='#fafaf9' stroke='#e7e5e4'/>"
            f"<text x='20' y='30' font-size='16' font-weight='700' fill='#1c1917' {FONT}>{escape(title)}</text>"
            + "".join(legend(width - 320, 30)) + "".join(body) + "</svg>")


def stress_grid(stress, metric, title, unit, file):
    width, height = 880, 560
    body = []
    for i, name in enumerate(PANELS):
        series = {}
        for app, report in stress.items():
            scenario = next((s for s in report["scenarios"] if s["name"] == name), None)
            steps = scenario["steps"] if scenario else []
            series[app] = [(s["concurrency"], s[metric]) for s in steps
                           if not s.get("stopped_by") and s.get(metric) is not None]
        col, row = i % 2, i // 2
        body += panel(20 + col * 430, 50 + row * 250, 420, 240, name, series, unit)
    (OUT / file).write_text(svg(width, height, body, title))


def bar_chart(rows, title, unit, file):
    """rows: [(label, {app: value})], horizontal grouped bars."""
    width = 880
    height = 70 + len(rows) * 54
    top = nice_max(max(v for _, vals in rows for v in vals.values() if v is not None))
    left, pw = 250, 560
    body = []
    for i, (label, vals) in enumerate(rows):
        y = 60 + i * 54
        body.append(f"<text x='{left - 12}' y='{y + 20}' font-size='12' fill='#44403c' text-anchor='end' "
                    f"{FONT}>{escape(label)}</text>")
        for j, app in enumerate(("go", "rust")):
            value = vals.get(app)
            by = y + 4 + j * 20
            if value is None:
                body.append(f"<text x='{left + 4}' y='{by + 13}' font-size='11' fill='#a8a29e' {FONT}>n/a</text>")
                continue
            bw = max(2, value / top * pw)
            body.append(f"<rect x='{left}' y='{by}' width='{bw:.1f}' height='16' rx='3' fill='{COLORS[app]}'/>")
            body.append(f"<text x='{left + bw + 6:.1f}' y='{by + 12}' font-size='11' fill='#44403c' {FONT}>"
                        f"{fmt(value)} {escape(unit)}</text>")
    (OUT / file).write_text(svg(width, height, body, title))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    stress = {app: json.loads((RESULTS / f"stress-{app}.json").read_text()) for app in ("go", "rust")}
    stress_grid(stress, "rps", "Throughput: requests per second (higher is better)", "requests/s", "throughput.svg")
    stress_grid(stress, "p50_ms", "Median response time (lower is better)", "ms", "latency.svg")
    stress_grid(stress, "rss_peak_mb", "Peak RAM of the server (lower is better)", "MB", "memory.svg")
    stress_grid(stress, "cpu_avg_pct", "Average CPU use, 100% = one core (8 cores = 800%)", "% CPU", "cpu.svg")

    build_file = RESULTS / "build-deploy.json"
    if build_file.exists():
        build = json.loads(build_file.read_text())
        g, r = build["go"], build["rust"]
        bar_chart([
            ("Clean build, native (release)", {"go": g["clean_build_native"]["seconds"],
                                                "rust": r["clean_build_release"]["seconds"]}),
            ("Clean build, Linux x86-64", {"go": g["clean_build_linux_amd64"]["seconds"],
                                           "rust": r["clean_build_linux_amd64"]["seconds"]}),
            ("Rebuild after a 1-file change", {"go": g["incremental_build"]["seconds"],
                                                "rust": r["incremental_build_release"]["seconds"]}),
            ("Test suite", {"go": g["tests"]["seconds"], "rust": r["tests"]["seconds"]}),
            ("Frontend build (Vite)", {"go": g["frontend_build"]["seconds"], "rust": r["frontend_build"]["seconds"]}),
        ], "Build time in seconds (lower is better)", "s", "build.svg")
    print("charts written to", OUT)


if __name__ == "__main__":
    main()
