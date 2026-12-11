import unittest
from datetime import date
from unittest.mock import patch

from display_selection import select_display
from state import StateStore
from reminder_schedule import CycleReminder
from control import Control
from web import create_app


class DisplayTests(unittest.TestCase):
    def setUp(self):
        self.store = StateStore("10:05")

    def test_unknown_updates_are_rejected_atomically(self):
        with self.assertRaises(AttributeError):
            self.store.update(power_on=False, typo=True)
        self.assertTrue(self.store.get().power_on)

    def test_priority_and_status_use_same_snapshot(self):
        self.store.update(scheduled_time_reminder=True, snake_alert=True)
        self.assertEqual(select_display(self.store.get()).kind, "snake_alert")
        client = create_app(self.store, Control()).test_client()
        self.assertEqual(client.get("/api/state").get_json()["display"]["kind"], "snake_alert")
        self.store.update(bus_takeover=True)
        self.assertEqual(select_display(self.store.get()).kind, "snake_alert")
        self.store.update(snake_alert=False, bread_alert=True)
        self.assertEqual(select_display(self.store.get()).kind, "bread_alert")
        self.store.update(bread_alert=False)
        self.assertEqual(select_display(self.store.get()).kind, "bus_takeover")
        self.store.update(tetris_game=object())
        self.assertEqual(select_display(self.store.get()).kind, "tetris")
        self.store.update(power_on=False)
        self.assertEqual(select_display(self.store.get()).kind, "off")

    def test_reminder_after_each_eligible_cycle(self):
        reminder = CycleReminder()
        thursday = date(2026, 8, 27)
        self.assertFalse(reminder.update(day=thursday, eligible=True, now=3))
        self.assertTrue(reminder.update(day=thursday, eligible=True, now=4, completed=True))
        self.assertTrue(reminder.update(day=thursday, eligible=True, now=15.9))
        self.assertFalse(reminder.update(day=thursday, eligible=True, now=16))
        self.assertTrue(reminder.update(day=thursday, eligible=True, now=20, completed=True))
        self.assertFalse(reminder.update(day=date(2026, 8, 28), eligible=False, now=21, completed=True))
        self.assertEqual(reminder.count, 0)

    def test_scheduled_reminder_reaches_renderer(self):
        from matrix.renderer import Renderer
        with patch("matrix.renderer.MatrixOutput") as output:
            renderer = Renderer(self.store)
            self.store.update(scheduled_time_reminder=True)
            with patch("matrix.renderer.build_scene", return_value=[]) as build:
                renderer.tick()
                self.assertEqual(build.call_args.kwargs["presentation"].kind, "time_reminder")
            output.return_value.show_frame.assert_called_once()

    def test_reminder_flashes_in_rendered_frame(self):
        from matrix.renderer import Renderer
        with patch("matrix.renderer.MatrixOutput"):
            renderer = Renderer(self.store)
            self.store.update(scheduled_time_reminder=True)
            with patch("matrix.renderer.time.monotonic", return_value=10.2):
                renderer.tick()
                on = renderer.img.copy()
            with patch("matrix.renderer.time.monotonic", return_value=10.8):
                renderer.tick()
                off = renderer.img.copy()
            self.assertIsNotNone(off.getbbox())  # frame stays lit
            self.assertIsNotNone(on.crop((1, 1, renderer.w - 1, renderer.h - 1)).getbbox())
            self.assertIsNone(off.crop((1, 1, renderer.w - 1, renderer.h - 1)).getbbox())


if __name__ == "__main__":
    unittest.main()
