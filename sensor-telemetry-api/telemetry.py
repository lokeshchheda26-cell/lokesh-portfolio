"""Small standard-library HTTP service for sensor readings and threshold alerts."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

DB_PATH = os.environ.get("TELEMETRY_DB", "telemetry.sqlite3")
MAX_BODY = 16_384
LOCK = threading.Lock()


def connect():
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    return db


def initialize():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS readings (
          id TEXT PRIMARY KEY, sensor_id TEXT NOT NULL, metric TEXT NOT NULL,
          value REAL NOT NULL, recorded_at TEXT NOT NULL, received_at TEXT NOT NULL,
          UNIQUE(sensor_id, metric, recorded_at)
        );
        CREATE INDEX IF NOT EXISTS idx_readings_sensor_time ON readings(sensor_id, recorded_at DESC);
        CREATE TABLE IF NOT EXISTS alerts (
          id INTEGER PRIMARY KEY AUTOINCREMENT, reading_id TEXT NOT NULL UNIQUE,
          sensor_id TEXT NOT NULL, metric TEXT NOT NULL, value REAL NOT NULL,
          threshold REAL NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS thresholds (
          sensor_id TEXT NOT NULL, metric TEXT NOT NULL, max_value REAL NOT NULL,
          PRIMARY KEY(sensor_id, metric)
        );
        """)


def iso_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Handler(BaseHTTPRequestHandler):
    server_version = "SensorTelemetry/1.0"

    def send_json(self, code, value):
        payload = json.dumps(value, separators=(",", ":")).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def body(self):
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ValueError("Invalid Content-Length")
        if size < 1 or size > MAX_BODY:
            raise ValueError("Body must be between 1 and 16384 bytes")
        try:
            return json.loads(self.rfile.read(size))
        except json.JSONDecodeError as exc:
            raise ValueError("Request body must be valid JSON") from exc

    def do_GET(self):
        path = urlparse(self.path)
        if path.path == "/health":
            return self.send_json(200, {"status": "ok"})
        if path.path == "/api/alerts":
            with connect() as db:
                rows = db.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT 100").fetchall()
            return self.send_json(200, [dict(row) for row in rows])
        if path.path == "/api/readings":
            from urllib.parse import parse_qs
            args = parse_qs(path.query)
            sensor = args.get("sensor_id", [None])[0]
            limit = min(max(int(args.get("limit", ["100"])[0]), 1), 500)
            with connect() as db:
                if sensor:
                    rows = db.execute("SELECT * FROM readings WHERE sensor_id=? ORDER BY recorded_at DESC LIMIT ?", (sensor, limit)).fetchall()
                else:
                    rows = db.execute("SELECT * FROM readings ORDER BY recorded_at DESC LIMIT ?", (limit,)).fetchall()
            return self.send_json(200, [dict(row) for row in rows])
        return self.send_json(404, {"error": "Route not found"})

    def do_POST(self):
        try:
            data = self.body()
            if self.path == "/api/thresholds":
                sensor, metric, maximum = data.get("sensor_id"), data.get("metric"), data.get("max_value")
                if not isinstance(sensor, str) or not sensor.strip() or not isinstance(metric, str) or not metric.strip() or not isinstance(maximum, (int, float)):
                    raise ValueError("sensor_id, metric and numeric max_value are required")
                with connect() as db:
                    db.execute("INSERT INTO thresholds VALUES(?,?,?) ON CONFLICT(sensor_id,metric) DO UPDATE SET max_value=excluded.max_value", (sensor.strip(), metric.strip(), float(maximum)))
                return self.send_json(201, {"sensor_id":sensor, "metric":metric, "max_value":float(maximum)})
            if self.path != "/api/readings":
                return self.send_json(404, {"error": "Route not found"})
            sensor, metric, value = data.get("sensor_id"), data.get("metric"), data.get("value")
            recorded = data.get("recorded_at") or iso_now()
            if not isinstance(sensor, str) or not sensor.strip() or not isinstance(metric, str) or not metric.strip() or isinstance(value, bool) or not isinstance(value, (float, int)):
                raise ValueError("sensor_id, metric and numeric value are required")
            # Reject malformed timestamps; normalize accepted timestamps to UTC ISO form.
            stamp = datetime.fromisoformat(recorded.replace("Z", "+00:00"))
            if stamp.tzinfo is None: raise ValueError("recorded_at must include a timezone")
            stamp = stamp.astimezone(timezone.utc).isoformat(timespec="seconds")
            reading_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{sensor}|{metric}|{stamp}"))
            with LOCK, connect() as db:
                db.execute("INSERT OR IGNORE INTO readings VALUES(?,?,?,?,?,?)", (reading_id,sensor.strip(),metric.strip(),float(value),stamp,iso_now()))
                row = db.execute("SELECT * FROM readings WHERE id=?", (reading_id,)).fetchone()
                threshold = db.execute("SELECT max_value FROM thresholds WHERE sensor_id=? AND metric=?", (sensor.strip(),metric.strip())).fetchone()
                if threshold and float(value) > threshold["max_value"]:
                    db.execute("INSERT OR IGNORE INTO alerts(reading_id,sensor_id,metric,value,threshold,created_at) VALUES(?,?,?,?,?,?)", (reading_id,sensor.strip(),metric.strip(),float(value),threshold["max_value"],iso_now()))
                alert = db.execute("SELECT * FROM alerts WHERE reading_id=?", (reading_id,)).fetchone()
            return self.send_json(201, {"reading":dict(row), "alert":dict(alert) if alert else None})
        except (ValueError, TypeError, AttributeError) as exc:
            return self.send_json(400, {"error":str(exc)})

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    initialize()
    server = ThreadingHTTPServer((os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8081"))), Handler)
    print(f"Sensor telemetry API listening on http://{server.server_address[0]}:{server.server_address[1]}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
