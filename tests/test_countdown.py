import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from datetime import datetime, timezone

from countdown import countdown_text, parse_local_target
from control import Control
from state import StateStore
from web import create_app


class CountdownTests(unittest.TestCase):
    def test_countdown_survives_restart_and_clear(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data" / "countdown.json"
            store = StateStore("10:00", countdown_file=path)
            store.update(countdown_target_unix=1893456000.0)
            restarted = StateStore("10:00", countdown_file=path)
            self.assertEqual(restarted.get().countdown_target_unix, 1893456000.0)
            restarted.update(countdown_target_unix=None)
            self.assertIsNone(StateStore("10:00", countdown_file=path).get().countdown_target_unix)

    def test_save_failure_does_not_change_live_target(self):
        with tempfile.TemporaryDirectory() as directory:
            store = StateStore("10:00", countdown_file=Path(directory) / "timer.json")
            store.update(countdown_target_unix=1000.0)
            with patch("state.os.replace", side_effect=OSError("disk error")):
                with self.assertRaises(OSError):
                    store.update(countdown_target_unix=2000.0)
            self.assertEqual(store.get().countdown_target_unix, 1000.0)
            self.assertEqual(StateStore("10:00", countdown_file=Path(directory) / "timer.json").get().countdown_target_unix, 1000.0)

    def test_format_and_finish(self):
        self.assertEqual(countdown_text(None, 0), "")
        self.assertEqual(countdown_text(90061, 0), "1d 01h 01m 01s")
        self.assertEqual(countdown_text(10, 10), "TIME'S UP")
        self.assertEqual(countdown_text(10, 11), "TIME'S UP")

    def test_device_timezone_and_clock_change(self):
        target = parse_local_target("2030-01-01T12:00", "America/New_York")
        self.assertEqual(datetime.fromtimestamp(target, timezone.utc).hour, 17)
        for target in ("2030-03-10T02:30", "2030-11-03T01:30", "2030-01-01T12:00+01:00"):
            with self.assertRaises(ValueError):
                parse_local_target(target, "America/New_York")

    def test_set_clear_and_validation(self):
        store = StateStore("10:00")
        client = create_app(store, Control()).test_client()
        with patch("web.time.time", return_value=1_700_000_000):
            self.assertEqual(client.post("/api/countdown", json={"target": "2030-01-01T12:00"}).status_code, 200)
            self.assertIsNotNone(store.get().countdown_target_unix)
            self.assertTrue(client.get("/api/state").get_json()["countdown"]["display_text"])
            for payload in ({}, {"target": ""}, {"target": "bad"}, {"target": "2020-01-01T12:00"}):
                self.assertEqual(client.post("/api/countdown", json=payload).status_code, 400)
            self.assertIsNotNone(store.get().countdown_target_unix)
            self.assertEqual(client.post("/api/countdown", json={"target": None}).status_code, 200)
            self.assertIsNone(store.get().countdown_target_unix)

    def test_renderer_uses_countdown(self):
        from matrix.renderer import Renderer
        store = StateStore("10:00")
        store.update(current_mode="countdown", countdown_target_unix=100)
        with patch("matrix.renderer.MatrixOutput"), patch("matrix.renderer.time.time", return_value=0):
            renderer = Renderer(store)
            with patch("matrix.renderer.build_scene", return_value=[]) as build:
                renderer.tick()
                self.assertEqual(build.call_args.kwargs["display_text"], "0d 00h 01m 40s")


if __name__ == "__main__":
    unittest.main()
