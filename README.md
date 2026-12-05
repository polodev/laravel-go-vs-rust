<h1 align="center">Laravel for Go vs Laravel for Rust</h1>

<p align="center">
The same blog built twice, once with <b>Laravel for Go</b> and once with <b>Laravel for Rust</b>,<br>
then seeded with <b>1,000,000 posts</b> and load-tested until it broke.
</p>

<p align="center">
<a href="SETUP.md"><b>Run it on your computer →</b></a> ·
<a href="#results-at-a-glance">Results</a> ·
<a href="#load-test">Load test</a> ·
<a href="#build-and-deploy">Build and deploy</a> ·
<a href="#which-one-should-you-pick">Verdict</a>
</p>

<table>
<tr>
<td width="50%"><img src="docs/screenshots/go-home.jpg" alt="Go blog home page"><p align="center"><sub><b>go-blog</b>: Laravel for Go, port 8000</sub></p></td>
<td width="50%"><img src="docs/screenshots/rust-home.jpg" alt="Rust blog home page"><p align="center"><sub><b>rust-blog</b>: Laravel for Rust, port 8001</sub></p></td>
</tr>
</table>

## What was built

Both apps are the same product with the same UI, routes and database:

| | |
|---|---|
| **Public blog** | Server-rendered HTML for SEO, no JavaScript framework. Go uses `html/template`, Rust uses Jinja (MiniJinja). 1,000 posts per page, Newer/Older buttons above the list. |
| **Admin** | React + Inertia v3 at `/admin`: posts table with stats, create, edit, publish/draft, delete. Same `.tsx` files in both apps. |
| **Auth** | Email and password sign-in with rate limiting; only users with `role = admin` may enter `/admin`. |
| **Database** | SQLite. `users` table with a new `role` column, `posts` table (title, slug, excerpt, body, `published_at`). |
| **Data** | 1 admin, 4 sample posts and 1,000,000 generated posts (5% drafts). |
| **Tests** | 11 feature tests in each app (sign-in, admin access, create post, drafts hidden, pagination, page size). |

<table>
<tr>
<td width="50%"><img src="docs/screenshots/admin-posts.jpg" alt="Admin posts table"><p align="center"><sub>Admin: 1,000,006 posts, 1,000 per page, Previous/Next on top</sub></p></td>
<td width="50%"><img src="docs/screenshots/admin-new-post.jpg" alt="New post form"><p align="center"><sub>Admin: new post form (React + Inertia)</sub></p></td>
</tr>
<tr>
<td width="50%"><img src="docs/screenshots/post-page.jpg" alt="Post page"><p align="center"><sub>Public post page, server-rendered</sub></p></td>
<td width="50%"><img src="docs/screenshots/login.jpg" alt="Sign in page"><p align="center"><sub>Sign in to the admin</sub></p></td>
</tr>
</table>

## Results at a glance

| | Laravel for Go | Laravel for Rust | Better |
|---|---:|---:|:---:|
| 1,000-post page, 1 user | 23 req/s (42 ms) | 39 req/s (25 ms) | Rust |
| 1,000-post page, 10 users | 51 req/s | 89 req/s | Rust |
| 5,000-post page, best throughput | 28 req/s | 31 req/s | about even |
| 10,000-post page, 100 users: peak RAM | 2,328 MB | 4,414 MB | Go |
| Light page, 100 users: CPU used | 290% for 4,934 req/s | 174% for 4,360 req/s | Rust |
| 500 to 2,000 users at once (light page) | connections refused in 5 of 8 attempts | 0 errors in 10 of 10 | Rust |
| Idle RAM / start-up | 24.1 MB / 33 ms | 22.2 MB / 74 ms | even |
| Clean production build | 22.3 s | 220.7 s | **Go, 10×** |
| Rebuild after a one-file change | 0.25 s | 3.6 s debug / 9.3 s release | Go |
| Cross-build for a Linux server | 21.3 s, static binary | 178.1 s, needs glibc | Go |
| Deploy (unpack, migrate, start) | 1.0 s | 1.1 s | even |
| Lines of code written | 1,333 | 1,335 | even |

**In one line:** Rust serves pages with less CPU and kept accepting connections at 2,000 users at once; Go builds about 10 times faster, uses less RAM on huge pages, and is simpler to ship.

## Test machine

| | |
|---|---|
| Computer | Apple M1, 8 cores, 16 GB RAM, macOS |
| Go | go1.27.3 darwin/arm64, `go.laravel.com` v0.2.0 |
| Rust | rustc 1.99.1 (58cf8f9c3 2026-10-13), `laravel-rust` v0.2.0 |
| Database | SQLite 3.50.4 in WAL mode, 1,000,006 posts |
| Load tool | ApacheBench (`ab`), on the same machine |
| Mode | Release builds, `APP_ENV=production`, `APP_DEBUG=false` (request logging off) |

## Load test

[`benchmarks/stress.py`](benchmarks/stress.py) runs one app at a time. For each page it restarts the server, warms it up, then raises the number of users hitting it at once, for 12 seconds per step. Every 0.25 s it samples the server's RAM (RSS) and CPU time. A step stops the ladder when the server crashes, more than 5% of requests fail, or RAM passes 8 GB. Raw data: [`stress-go.json`](benchmarks/results/stress-go.json), [`stress-rust.json`](benchmarks/results/stress-rust.json), [`stress-log.txt`](benchmarks/results/stress-log.txt).

CPU is shown as a share of one core: 100% = one core busy, 800% = all eight.

![Throughput](docs/charts/throughput.svg)

![Median response time](docs/charts/latency.svg)

![Peak RAM](docs/charts/memory.svg)

![CPU](docs/charts/cpu.svg)

### Light page: one post (`/posts/{slug}`, ~3.9 KB of HTML)

| Users at once | Req/s Go | Req/s Rust | Median ms Go | Median ms Rust | p99 ms Go | p99 ms Rust | Peak RAM Go | Peak RAM Rust | Avg CPU Go | Avg CPU Rust | Errors Go | Errors Rust |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2,258.5 | 2,644.0 | 0 | 0 | 1 | 0 | 43 MB | 32 MB | 99% | 62% | 0 | 0 |
| 10 | 4,189.0 | 5,058.9 | 1 | 0 | 34 | 23 | 49 MB | 43 MB | 286% | 144% | 0 | 0 |
| 100 | 4,933.5 | 4,359.9 | 17 | 20 | 67 | 80 | 59 MB | 73 MB | 290% | 174% | 0 | 0 |
| 250 | 3,207.6 | 4,585.2 | 63 | 50 | 271 | 120 | 77 MB | 99 MB | 230% | 179% | 0 | 0 |
| 500 | **failed** | 4,915.2 | **failed** | 99 | **failed** | 139 | – | 117 MB | – | 184% | **errors > 5%** | 0 |
| 1000 | not run | 4,986.3 | not run | 196 | not run | 266 | – | 176 MB | – | 194% | not run | 0 |
| 2000 | not run | 4,902.1 | not run | 399 | not run | 520 | – | 250 MB | – | 193% | not run | 0 |

About 5,000 requests per second is the most a single ApacheBench process can send on this machine, so both apps hit the load tool's limit, not their own. The useful difference is CPU: per 1,000 requests per second, Rust used about a third less CPU at 100 users and nearly half less at 250.

**What failed:** at 500 users and above, Go's connections were refused before reaching the app (`apr_socket_connect(): Operation already in progress`). The Go server never crashed and its RAM stayed low. The most likely cause is macOS's queue for waiting connections (`kern.ipc.somaxconn` = 128) overflowing because Go accepted the burst of new connections more slowly; Rust never hit it on the same machine. To check that it wasn't a fluke, the 500 / 1,000 / 2,000 steps were run twice more for each app ([`stress-rerun-light.json`](benchmarks/results/stress-rerun-light.json)):

| Users at once | Go run 1 | Go run 2 | Rust run 1 | Rust run 2 |
|---:|---|---|---|---|
| 500 | **connections refused** (`apr_socket_connect`) | **connections refused** (`apr_socket_connect`) | 3,957 req/s, median 101 ms, 0 failed | 4,898 req/s, median 99 ms, 0 failed |
| 1000 | 4,770 req/s, median 184 ms, 372 failed | **connections refused** (`apr_socket_connect`) | 5,007 req/s, median 196 ms, 0 failed | 4,910 req/s, median 199 ms, 0 failed |
| 2000 | 4,704 req/s, median 371 ms, 0 failed | **connections refused** (`apr_socket_connect`) | 4,791 req/s, median 407 ms, 0 failed | 4,933 req/s, median 396 ms, 0 failed |

On a Linux server with a larger connection queue this gap may shrink; it was not tested there.

### 1,000 posts on one page (`/?per_page=1000`, ~1.5 MB of HTML)

| Users at once | Req/s Go | Req/s Rust | Median ms Go | Median ms Rust | p99 ms Go | p99 ms Rust | Peak RAM Go | Peak RAM Rust | Avg CPU Go | Avg CPU Rust | Errors Go | Errors Rust |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 23.3 | 39.4 | 42 | 25 | 60 | 29 | 51 MB | 82 MB | 110% | 101% | 0 | 0 |
| 10 | 51.3 | 88.6 | 184 | 106 | 369 | 250 | 151 MB | 245 MB | 512% | 656% | 0 | 0 |
| 50 | 49.1 | 83.3 | 904 | 567 | 2,292 | 778 | 233 MB | 450 MB | 504% | 673% | 0 | 0 |
| 100 | 57.5 | 73.9 | 1,471 | 1,242 | 3,742 | 1,747 | 372 MB | 657 MB | 598% | 630% | 0 | 0 |
| 200 | 51.7 | 64.6 | 2,986 | 2,906 | 7,002 | 3,184 | 656 MB | 1,146 MB | 596% | 622% | 0 | 0 |
| 400 | 39.4 | 42.5 | 6,207 | 6,122 | 11,648 | 7,256 | 1,107 MB | 2,052 MB | 576% | 593% | 0 | 0 |

### 5,000 posts on one page (`/?per_page=5000`, ~7.3 MB of HTML)

| Users at once | Req/s Go | Req/s Rust | Median ms Go | Median ms Rust | p99 ms Go | p99 ms Rust | Peak RAM Go | Peak RAM Rust | Avg CPU Go | Avg CPU Rust | Errors Go | Errors Rust |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 9.0 | 15.3 | 111 | 65 | 116 | 74 | 85 MB | 177 MB | 111% | 105% | 0 | 0 |
| 5 | 26.4 | 31.5 | 185 | 159 | 279 | 285 | 231 MB | 401 MB | 490% | 458% | 0 | 0 |
| 10 | 22.1 | 24.8 | 416 | 392 | 871 | 634 | 425 MB | 545 MB | 527% | 568% | 0 | 0 |
| 25 | 27.8 | 23.3 | 838 | 985 | 1,455 | 1,458 | 518 MB | 862 MB | 659% | 617% | 0 | 0 |
| 50 | 26.1 | 16.3 | 1,566 | 2,568 | 3,678 | 5,388 | 758 MB | 1,527 MB | 648% | 373% | 0 | 0 |
| 100 | 20.9 | 19.4 | 3,246 | 3,885 | 8,335 | 4,872 | 1,388 MB | 2,522 MB | 567% | 565% | 0 | 0 |
| 200 | 9.3 | 4.7 | 6,691 | 10,880 | 11,529 | 12,388 | 1,943 MB | 3,440 MB | 424% | 400% | 0 | 0 |

### 10,000 posts on one page (`/?per_page=10000`, ~14.6 MB of HTML)

| Users at once | Req/s Go | Req/s Rust | Median ms Go | Median ms Rust | p99 ms Go | p99 ms Rust | Peak RAM Go | Peak RAM Rust | Avg CPU Go | Avg CPU Rust | Errors Go | Errors Rust |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4.1 | 6.9 | 218 | 123 | 637 | 796 | 131 MB | 244 MB | 101% | 93% | 0 | 0 |
| 5 | 12.7 | 16.0 | 368 | 301 | 536 | 455 | 430 MB | 606 MB | 462% | 420% | 0 | 0 |
| 10 | 14.2 | 12.8 | 691 | 727 | 897 | 1,048 | 707 MB | 832 MB | 598% | 542% | 0 | 0 |
| 25 | 14.2 | 12.7 | 1,607 | 1,734 | 2,687 | 2,854 | 987 MB | 1,226 MB | 607% | 603% | 0 | 0 |
| 50 | 10.8 | 12.1 | 3,460 | 3,465 | 8,080 | 4,621 | 1,332 MB | 3,015 MB | 515% | 582% | 0 | 0 |
| 100 | 9.9 | 7.1 | 5,575 | 8,688 | 11,372 | 8,807 | 2,328 MB | 4,414 MB | 532% | 549% | 0 | 0 |

### 5,000 posts, last page (`/?per_page=5000&page=190`, SQL `OFFSET` 945,000)

| Users at once | Req/s Go | Req/s Rust | Median ms Go | Median ms Rust | p99 ms Go | p99 ms Rust | Peak RAM Go | Peak RAM Rust | Avg CPU Go | Avg CPU Rust | Errors Go | Errors Rust |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5.3 | 9.7 | 184 | 97 | 250 | 184 | 85 MB | 161 MB | 105% | 99% | 0 | 0 |
| 5 | 15.6 | 23.7 | 303 | 202 | 418 | 299 | 207 MB | 378 MB | 484% | 460% | 0 | 0 |
| 10 | 12.8 | 22.9 | 694 | 420 | 1,287 | 619 | 374 MB | 513 MB | 508% | 694% | 0 | 0 |
| 25 | 16.3 | 19.6 | 1,328 | 1,177 | 2,500 | 2,065 | 435 MB | 894 MB | 644% | 527% | 0 | 0 |
| 50 | 15.6 | 19.2 | 2,421 | 2,286 | 5,875 | 3,286 | 775 MB | 1,550 MB | 651% | 568% | 0 | 0 |

**Where each app breaks.** No request failed on the big pages; instead every request waits longer. RAM grows with the number of users, because each request builds its whole page in memory. With 10,000 posts per page and 100 users at once, Go peaked at 2,328 MB and Rust at 4,414 MB, and the median user waited 5.5–9 seconds. On a 1–2 GB server, either app would run out of memory well before that, so cap the page size (this repo allows at most 10,000).

## Database and storage

[`benchmarks/query_bench.py`](benchmarks/query_bench.py) times the exact SQL each page runs, directly in SQLite (median of 5 runs). Both apps use the same schema and indexes, so the numbers are the same for both ([`queries.json`](benchmarks/results/queries.json)).

| Query | Rows | Page | OFFSET | SQLite time |
|---|---:|---|---:|---:|
| public listing | 1,000 | first | 0 | 1.4 ms |
| public listing | 1,000 | middle | 474,000 | 17.69 ms |
| public listing | 1,000 | last | 950,000 | 32.24 ms |
| admin listing | 1,000 | first | 0 | 1.31 ms |
| public listing | 5,000 | first | 0 | 7.9 ms |
| public listing | 5,000 | middle | 470,000 | 24.08 ms |
| public listing | 5,000 | last | 950,000 | 32.9 ms |
| admin listing | 5,000 | first | 0 | 7.6 ms |
| public listing | 10,000 | first | 0 | 16.51 ms |
| public listing | 10,000 | middle | 470,000 | 32.48 ms |
| public listing | 10,000 | last | 950,000 | 32.21 ms |
| admin listing | 10,000 | first | 0 | 16.07 ms |
| `count(*)` of published posts (every page asks for the total) | 950,006 | – | – | 13.57 ms |
| Find one post by slug | 1 | – | – | 0.01 ms |

The SQL is never the slow part: even 10,000 rows deep into a million-row table take about 34 ms. A 5,000-post page takes 65–110 ms in total for one user, so most of that time goes to loading models and rendering HTML, not to SQLite. Query plans use the `published_at` and `(created_at, id)` indexes (no full-table sort).

**Storage:**

| | Laravel for Go | Laravel for Rust |
|---|---:|---:|
| Database with 1,000,006 posts, before the load test | 760 MB | 780 MB |
| After the load test | 832 MB | 959 MB |
| New rows in `sessions` during the test | 181,854 | 386,574 |
| Storage added per anonymous visit | ~397 bytes | ~461 bytes |

**Watch out:** both apps write a session row to SQLite for every visitor who arrives without a cookie, including bots. That's a database write on every public page view, and the table grows forever until sessions expire. For a real public blog, keep the public pages free of sessions, or use cookie sessions.

## Build and deploy

[`benchmarks/build_deploy.py`](benchmarks/build_deploy.py) times builds with empty compiler caches (downloaded packages were already on disk), then unpacks the deploy bundle into a new folder, runs `migrate --force` on a fresh database, starts the binary and waits for `/up` ([`build-deploy.json`](benchmarks/results/build-deploy.json)).

![Build time](docs/charts/build.svg)

| Step | Laravel for Go | Laravel for Rust |
|---|---:|---:|
| Clean production build (native) | **22.3 s** | **220.7 s** (`--release`) |
| Clean debug build | same as above (Go has one mode) | 85.4 s |
| Release build when another Laravel Rust app already filled the shared cache | – | 0.65 s |
| Rebuild after changing one handler file | 0.25 s | 9.3 s release, 3.6 s debug |
| Clean cross-build for Linux x86-64 | 21.3 s | 178.1 s (`cargo zigbuild`) |
| Test suite (11 feature tests each) | 3.2 s | 9.5 s |
| Frontend build (`npm run build`) | 0.92 s | 0.73 s |
| Binary size (macOS arm64) | 51.43 MB | 52.38 MB |
| Binary size (Linux x86-64) | 36.84 MB, statically linked | 42.69 MB, dynamically linked (glibc) |
| Deploy bundle, gzipped | 13.38 MB | 17.2 MB |
| What the server needs | app binary (views, migrations embedded) + public/ | rust-blog binary (migrations embedded) + public/ + resources/views/ |

| Deploy step (fresh folder, fresh SQLite) | Laravel for Go | Laravel for Rust |
|---|---:|---:|
| Unpack bundle | 0.14 s | 0.31 s |
| `migrate --force` | 0.87 s | 0.79 s |
| Start until `/up` answers | 32 ms | 28 ms |
| **Total, unpack to serving** | **1.04 s** | **1.12 s** |
| Home page after deploy | HTTP 200 | HTTP 200 |

**Shipping to a server:**

- **Go:** `npm run build && GOOS=linux GOARCH=amd64 go build -o app .`, then copy `app` and `public/` to the server. The binary has no system dependencies, so it runs on any Linux.
- **Rust:** `npm run build && cargo build --release` on a Linux build machine (or `cargo zigbuild`), then copy the binary, `public/` and `resources/views/`. The binary needs a compatible glibc on the server.
- **Both:** run `./app migrate --force` on each deploy, start the binary under systemd or a container, and put a load balancer in front for HTTPS. Both are ready to serve in about 30 ms, so restarts are nearly instant.

## Code

Both apps were written to the same spec, file for file ([`code-size.json`](benchmarks/results/code-size.json), non-blank lines):

| Area | Go lines | Rust lines |
|---|---:|---:|
| Routes, handlers, middleware, policies | 328 | 247 |
| Models and factories | 84 | 108 |
| Migrations (blog tables) | 39 | 33 |
| Seeders (admin + 1M posts) | 155 | 178 |
| Public views (server-rendered HTML) | 120 | 120 |
| Admin UI (React + Inertia) | 510 | 510 |
| Feature tests | 97 | 139 |
| **Total** | **1,333** | **1,335** |

| | Laravel for Go | Laravel for Rust |
|---|---|---|
| Models | Structs with `db` tags, `model.Query[Post]()` | `#[model]` structs, typed columns (`Post::published_at.desc()`) |
| Validation | `Rules()` method on a form struct | `#[laravel::input]` attributes on the struct |
| Admin check | `auth.Ability` + middleware | `#[policy]` + `request.authorize(...)` |
| Templates | Go `html/template`, compiled into the binary | Jinja (MiniJinja), read from `resources/views/` |
| Queries | Column names as strings, checked when the query runs | Typed columns, checked when it compiles |
| Mistakes caught | Mostly by tests and at runtime | Mostly by the compiler (slower builds, fewer runtime surprises) |

## Which one should you pick?

**Pick Laravel for Go if** you want fast feedback: 0.25 s rebuilds, 22 s clean builds, one static binary that runs on any Linux, and steady memory under heavy pages. Most teams will ship faster with it.

**Pick Laravel for Rust if** your pages are hot and CPU-bound: it served the same traffic with about a third less CPU, handled 1,000-post pages 1.7× faster at moderate load, and kept accepting connections at 2,000 users at once. You pay for that with 3–4 minute clean builds and 4–9 s rebuilds.

**For this blog, either is far more than enough.** At a normal page size (20–50 posts), both answer in a few milliseconds. The real limits here were page size (RAM grows with every post on the page) and the session row written for each visitor, and those are the same in both frameworks.

## Reproduce

See [SETUP.md](SETUP.md) to run both apps, then:

```shell
python3 benchmarks/stress.py          # ~30 min, uses every CPU core
python3 benchmarks/query_bench.py
python3 benchmarks/build_deploy.py    # ~10 min
python3 benchmarks/make_readme_charts.py
```

Numbers will differ on other machines; the comparison between the two apps is what matters. All tests ran on one laptop with the load tool on the same machine, so treat them as a comparison, not as server capacity.
