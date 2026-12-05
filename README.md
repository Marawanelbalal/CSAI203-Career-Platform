# Internship & Career Portal

A CSAI 203 web app for students to find internships and jobs and for recruiters to publish listings and review applications.

**Team:** Marawan Abdulrahim, Rabie Alsayed, and Nezar Muhammad.

## Run with Docker

Install and start [Docker Desktop](https://www.docker.com/products/docker-desktop/) on Windows or macOS. On Linux, use [Docker Engine](https://docs.docker.com/engine/install/) or Docker Desktop. On Windows, use Linux containers.

From the repository root:

```sh
docker build -t career-portal .
docker run --rm -p 127.0.0.1:8000:8000 career-portal
```

Open <http://localhost:8000/healthz>. The current app returns `ok`. Press Ctrl+C to stop the container.

## Run without Docker

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run:

```sh
uv sync --locked
uv run --locked flask --app wsgi:app run --port 8000
```

## Project documents

- [Submitted SRS](Docs/CSAI203_SRS_Team00_202402293.pdf)
- [Design](Docs/CSAI203_Design_Team00_202402293.pdf)
- [Phase 4 traceability report](Docs/Phase4_Traceability_Report.md)
