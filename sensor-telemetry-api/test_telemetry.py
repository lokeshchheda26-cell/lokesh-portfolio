import json
import os
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen

import telemetry


class TelemetryApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        telemetry.DB_PATH = os.path.join(cls.tmp.name, "test.sqlite3")
        telemetry.initialize()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), telemetry.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.tmp.cleanup()

    def post(self, path, data):
        request = Request(self.base+path, data=json.dumps(data).encode(), headers={"Content-Type":"application/json"})
        with urlopen(request) as response:
            return response.status, json.loads(response.read())

    def test_threshold_generates_single_alert_for_retried_reading(self):
        self.post("/api/thresholds", {"sensor_id":"ridge-1","metric":"soil_moisture","max_value":70})
        sample = {"sensor_id":"ridge-1","metric":"soil_moisture","value":82,"recorded_at":"2026-12-01T12:00:00Z"}
        _, first = self.post("/api/readings", sample)
        _, retry = self.post("/api/readings", sample)
        self.assertIsNotNone(first["alert"])
        self.assertEqual(first["reading"]["id"], retry["reading"]["id"])
        with urlopen(self.base+"/api/alerts") as response:
            self.assertEqual(len(json.loads(response.read())), 1)


if __name__ == "__main__":
    unittest.main()
