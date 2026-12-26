# Sensor Telemetry API

A lightweight Python HTTP service for ingesting sensor readings, managing per-sensor thresholds, and generating alerts. SQLite stores readings and alerts; deterministic reading IDs and database uniqueness constraints make repeated submissions idempotent.

## Tech Stack
- Python 3.10+
- SQLite
- Python standard library (`http.server`, `sqlite3`, `json`, `uuid`)

## Features
- Ingest timestamped sensor readings.
- Configure a maximum threshold for each sensor and metric.
- Generate an alert when a reading exceeds its configured maximum.
- Prevent duplicate readings for the same sensor, metric, and normalized timestamp.
- Prevent duplicate alerts for a reading.
- Query recent readings globally or for one sensor.
- List recent alerts and check service health.
- Integration tests use a temporary SQLite database.

## API Endpoints

Default base URL: `http://127.0.0.1:8081`

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Service health |
| POST | `/api/thresholds` | Create or update a sensor/metric maximum threshold |
| POST | `/api/readings` | Ingest a reading and evaluate its threshold |
| GET | `/api/readings` | List readings; supports `sensor_id` and `limit` |
| GET | `/api/alerts` | List recent alerts |

## Run the Server

Requires Python 3.10 or later. No third-party packages are needed.

```bash
cd sensor-telemetry-api
python3 telemetry.py
```

The server listens on `127.0.0.1:8081` by default. Set `HOST`, `PORT`, or `TELEMETRY_DB` to customize the listener or database path.

## Run Integration Tests

```bash
python3 -m unittest -v
```

The integration test checks threshold alert creation and verifies that retrying the same reading does not create a duplicate alert.

> **Demo scope:** This is a local portfolio prototype. Authentication, TLS, device identity management, retention policies, and production deployment controls are not included.
