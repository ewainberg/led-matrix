import unittest
import sys
import types
from unittest.mock import patch

from slack_integration import USAGE, handle_command, start_slack
from state import StateStore


class SlackIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.store = StateStore("10:00")
        self.allowed = {"U123"}

    def test_alert_commands_update_shared_state(self):
        with patch("slack_integration.time.time", return_value=123.0):
            self.assertEqual(handle_command(self.store, "BrEaD ON", "U123", self.allowed), "Bread alert enabled.")
        self.assertTrue(self.store.get().bread_alert)
        self.assertEqual(self.store.get().bread_alert_changed_at, 123.0)
        handle_command(self.store, "snake on", "U123", self.allowed)
        self.assertTrue(self.store.get().snake_alert)
        handle_command(self.store, "bread off", "U123", self.allowed)
        handle_command(self.store, "snake off", "U123", self.allowed)
        self.assertFalse(self.store.get().bread_alert)
        self.assertFalse(self.store.get().snake_alert)

    def test_rejects_invalid_or_unauthorized_requests(self):
        self.assertIn("not authorized", handle_command(self.store, "bread on", "U999", self.allowed))
        self.assertIn("not authorized", handle_command(self.store, "bread on", "", self.allowed))
        for text in ("", "bread", "snake maybe", "bread on extra", "power on"):
            self.assertEqual(handle_command(self.store, text, "U123", self.allowed), USAGE)
        self.assertFalse(self.store.get().bread_alert)
        self.assertFalse(self.store.get().snake_alert)

    def test_empty_allowlist_allows_workspace_users(self):
        self.assertEqual(handle_command(self.store, "bread on", "U999", set()), "Bread alert enabled.")
        self.assertTrue(self.store.get().bread_alert)
        self.assertIn("not authorized", handle_command(self.store, "snake on", "", set()))

    def test_help_and_timer_commands(self):
        with patch("slack_integration.time.time", return_value=1_700_000_000):
            help_message = handle_command(self.store, "help", "U123", self.allowed)
            for command in ("bread", "snake", "timer set", "timer clear", "help"):
                self.assertIn(command, help_message)
            self.assertIn("Countdown set", handle_command(self.store, "timer set 2030-01-01 12:30", "U123", self.allowed))
            target = self.store.get().countdown_target_unix
            self.assertIsNotNone(target)
            for invalid in ("timer set 2020-01-01 12:30", "timer set 2030-01-01 25:00", "timer set 2030-03-10 02:30"):
                handle_command(self.store, invalid, "U123", self.allowed)
                self.assertEqual(self.store.get().countdown_target_unix, target)
            self.assertIn("not authorized", handle_command(self.store, "timer clear", "U999", self.allowed))
            self.assertEqual(self.store.get().countdown_target_unix, target)
            self.assertEqual(handle_command(self.store, "timer clear", "U123", self.allowed), "Countdown cleared.")
            self.assertIsNone(self.store.get().countdown_target_unix)

    def test_disabled_or_incomplete_configuration_does_not_start(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertIsNone(start_slack(self.store))
        with patch.dict("os.environ", {"SLACK_BOT_TOKEN": "xoxb-test"}, clear=True):
            with self.assertLogs("slack_integration", level="ERROR"):
                self.assertIsNone(start_slack(self.store))

    def test_socket_mode_registers_and_acknowledges_command(self):
        registered = {}

        class FakeApp:
            def __init__(self, token):
                self.token = token

            def command(self, name):
                def register(callback):
                    registered[name] = callback
                    return callback
                return register

        class FakeHandler:
            def __init__(self, app, token):
                self.app = app
                self.token = token

            def start(self):
                pass

        bolt = types.ModuleType("slack_bolt")
        bolt.App = FakeApp
        adapter = types.ModuleType("slack_bolt.adapter")
        socket_mode = types.ModuleType("slack_bolt.adapter.socket_mode")
        socket_mode.SocketModeHandler = FakeHandler
        env = {"SLACK_BOT_TOKEN": "bot", "SLACK_APP_TOKEN": "app", "SLACK_ALLOWED_USER_IDS": "U123"}
        modules = {"slack_bolt": bolt, "slack_bolt.adapter": adapter, "slack_bolt.adapter.socket_mode": socket_mode}
        with patch.dict(sys.modules, modules), patch.dict("os.environ", env, clear=True):
            thread = start_slack(self.store)
            thread.join(timeout=1)
        response = {}
        registered["/matrix"](lambda **kwargs: response.update(kwargs), {"user_id": "U123", "text": "snake on"})
        self.assertTrue(self.store.get().snake_alert)
        self.assertEqual(response["response_type"], "ephemeral")
        self.assertEqual(response["text"], "Snake alert enabled.")


if __name__ == "__main__":
    unittest.main()
