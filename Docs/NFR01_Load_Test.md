# NFR-01 Load Test: Response Time Under Load

**Requirement (SRS NFR-01):** the 95th-percentile response time for standard pages, listing searches and application submissions is under 2 seconds with 500 concurrent users.
**Pass rule:** at least 95% of measured requests finish in under 2 seconds.
**Script:** `tests/locustfile.py` (Locust)
**Owner:** Nezar Muhammad

## What the script does

Each of the 500 simulated students:

1. registers its own Student account and uploads a small PDF resume (setup, reported as `[setup]` and excluded from the result);
2. then repeats, with a 1 to 3 second pause between actions:
   - opens the dashboard (weight 3),
   - searches listings by keyword (weight 4),
   - opens a listing's detail page (weight 3),
   - opens the apply form and submits an application to a listing it has not applied to yet (weight 1).

At the end the script prints one line with the number of measured requests, the share under 2 seconds and the 95th percentile, and exits with code 1 if the share is below 95% or any request failed.

## How to run it

1. Seed the database so there are open listings: `uv run --locked python -m deployment.seed`
2. Start the portal with several workers. With Docker:

   ```sh
   docker run --rm --env-file .env -p 127.0.0.1:8000:8000 -v career-portal-data:/app/instance career-portal \
     /app/.venv/bin/gunicorn --no-control-socket --workers 3 --threads 8 --keep-alive 10 --bind 0.0.0.0:8000 wsgi:app
   ```

   The keep-alive must be longer than the 3-second think time; with gunicorn's default of 2 seconds, connections close between requests and a few requests fail.
3. Run Locust without adding it to the project dependencies:

   ```sh
   uvx locust -f tests/locustfile.py --host http://localhost:8000 --headless \
       --users 500 --spawn-rate 5 --run-time 4m --csv Docs/nfr01 --only-summary
   ```

## Result

**Environment:** Linux, 2 vCPU, Python 3.13, gunicorn 27.0.1 (3 workers × 8 threads, keep-alive 10 s), SQLite, Locust 2.48.0 on the same machine. 500 users, spawn rate 5 users per second, 4 minutes.

```
NFR-01: 45059 measured requests, 100.0% under 2000 ms, 95th percentile 341 ms, 0 failures -> PASS
```

| Request | Count | Failures | Median (ms) | 95% (ms) | 99% (ms) | Max (ms) |
|---|---|---|---|---|---|---|
| GET /dashboard | 12617 | 0 | 4 | 320 | 510 | 951 |
| GET /listings/[id] | 12405 | 0 | 6 | 320 | 530 | 965 |
| GET /listings/[id]/apply form | 1437 | 0 | 9 | 400 | 630 | 931 |
| POST /listings/[id]/apply submit | 1437 | 0 | 17 | 710 | 980 | 1296 |
| GET /listings?q=[keyword] | 17163 | 0 | 6 | 330 | 530 | 978 |
| POST [setup] register | 500 | 0 | 1000 | 2400 | 2600 | 2999 |
| GET [setup] register form | 500 | 0 | 20 | 320 | 470 | 522 |
| GET [setup] resumes page | 500 | 0 | 24 | 390 | 570 | 909 |
| POST [setup] upload resume | 500 | 0 | 73 | 820 | 1200 | 1310 |

Every measured request type, including application submissions, stayed under 2 seconds at the 95th percentile. Registration is the slowest request because bcrypt hashing (NFR-03) is deliberately expensive; it runs once per user during setup and is not one of the request types NFR-01 covers.

**Result: PASS.**
