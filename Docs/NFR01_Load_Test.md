# NFR-01: Response time under load

**Owner:** Nezar Muhammad · **Script:** `tests/locustfile.py`

The target is a 95th percentile below 2 seconds with 500 simulated students. The script checks the overall measured p95 and the application submission p95 separately. A failed request or zero confirmed submissions fails the run.

Each student registers, saves a complete profile and uploads a PDF. Locust labels these requests `[setup]` and excludes their timings. Students then visit the dashboard, search by keyword, open listings and apply, waiting 1–3 seconds between tasks. The task weights are 3:4:3:1. An application counts only when the redirect reaches that application's history with the submission confirmation. A rejected form can also return HTTP 200, so the status alone is insufficient.

## Reproduce the test

From the repository root, build a fresh image and run it without mounting the development database. The container stores the synthetic accounts and files until it stops.

```sh
docker build -t career-portal:audit .
docker run -d --rm -v /app/instance --name portal-nfr19 career-portal:audit sh -c '/app/.venv/bin/python -m deployment.seed >/dev/null && exec /app/.venv/bin/gunicorn --no-control-socket --workers 6 --threads 4 --keep-alive 180 --bind 0.0.0.0:8000 wsgi:app'
```

Once Gunicorn starts, run Locust in the server's network namespace. This measures the portal over Linux loopback without Docker Desktop port forwarding. Compare the number of confirmed submissions to the query result before stopping the container. The query excludes the seeded application.

```sh
docker run --rm --network container:portal-nfr19 -v "${PWD}/tests/locustfile.py:/tmp/locustfile.py:ro" locustio/locust:2.48.0 -f /tmp/locustfile.py --host http://127.0.0.1:8000 --headless --users 500 --spawn-rate 5 --run-time 4m --stop-timeout 10 --only-summary
docker exec portal-nfr19 /app/.venv/bin/python -c "import sqlite3; print(sqlite3.connect('instance/career_portal.db').execute('SELECT count(*) FROM applications WHERE cover_note IS NOT NULL').fetchone()[0])"
docker stop portal-nfr19
```

## Results

**PASS — 19 December 2026.** Locust 2.48.0 (`FastHttpUser`) and Gunicorn ran in separate Linux containers on Docker Desktop. The four minutes included about 100 seconds of setup at five students per second. Timing began only after all 500 students had completed setup. Each request reused a single SQLite connection, closed at request teardown. The database used WAL and an anonymous Docker volume.

| Measured operation | Requests | p95 (ms) |
|---|---:|---:|
| Dashboard | 9,473 | 13 |
| Listing detail | 9,363 | 16 |
| Application form | 1,373 | 19 |
| Application submission including redirect | 1,373 | 84 |
| Search | 13,041 | 20 |
| **Overall, excluding setup** | **34,623** | **23** |

All measured requests took less than two seconds. There were zero failures. SQLite contained 1,373 non-seed applications from 499 distinct students, matching the 1,373 confirmed submissions. The same setup before request-scoped connection reuse measured 1,522 ms overall p95 and 3,165 ms submission p95. These results apply to the server configuration above, not the default single-worker command.

## Earlier runs with concurrent registration

The earlier result based on HTTP status alone is superseded. On 19 December 2026 the corrected workload with 3 workers and 8 threads each recorded 32,032 measured requests, 1,296 confirmed applications and zero failures. Overall p95 was 2,719 ms and submission p95 was 5,562 ms. This configuration missed the target.

With SQLite write-ahead logging and 8 workers with 2 threads each, the Windows client using Docker Desktop port forwarding recorded 33,442 successful measured requests, 1,305 confirmed applications and one disconnected listing request. Overall p95 was 2,548 ms and submission p95 was 5,240 ms. Both Windows runs used Locust 2.48.0 against `http://127.0.0.1:18019` with `-p 127.0.0.1:18019:8000`. Database counts matched confirmed applications in both runs.
