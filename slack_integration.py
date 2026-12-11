from __future__ import annotations

import logging
import os
import re
import threading
import time

from state import StateStore
from config import device
from countdown import parse_local_target


log = logging.getLogger(__name__)
USAGE = "Try /matrix help for available commands."


def help_text() -> str:
    return (
        "*Matrix commands*\n"
        "• `/matrix bread on|off` — turn Bread Alert on or off\n"
        "• `/matrix snake on|off` — turn Snake Alert on or off\n"
        "• `/matrix timer set YYYY-MM-DD HH:MM` — set a countdown\n"
        "• `/matrix timer clear` — remove the countdown\n"
        "• `/matrix help` — show this message\n"
        f"Timer dates and times use {device.TZ} (24-hour clock)."
    )


def handle_command(store: StateStore, text: str, user_id: str, allowed_users: set[str]) -> str:
    if not user_id or (allowed_users and user_id not in allowed_users):
        return "You are not authorized to control the matrix."

    parts = text.lower().split()
    if parts == ["help"]:
        return help_text()
    if parts == ["timer", "clear"]:
        try:
            store.update(countdown_target_unix=None)
        except OSError:
            log.exception("Failed to save countdown")
            return "Could not save the countdown. Please check the matrix logs."
        return "Countdown cleared."
    if len(parts) == 4 and parts[:2] == ["timer", "set"]:
        date, clock = parts[2:]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) or not re.fullmatch(r"\d{2}:\d{2}", clock):
            return "Use `/matrix timer set YYYY-MM-DD HH:MM` with a 24-hour time."
        try:
            timestamp = parse_local_target(f"{date}T{clock}", device.TZ)
        except (ValueError, OverflowError, OSError):
            return "Invalid or ambiguous date/time. Use `/matrix timer set YYYY-MM-DD HH:MM`."
        if timestamp <= time.time():
            return "Choose a date and time in the future."
        try:
            store.update(countdown_target_unix=timestamp)
        except OSError:
            log.exception("Failed to save countdown")
            return "Could not save the countdown. Please check the matrix logs."
        return f"Countdown set for {date} {clock} ({device.TZ})."
    if len(parts) != 2 or parts[0] not in ("bread", "snake") or parts[1] not in ("on", "off"):
        return USAGE

    alert = parts[0] + "_alert"
    enabled = parts[1] == "on"
    store.update(**{alert: enabled, alert + "_changed_at": time.time()})
    return f"{parts[0].capitalize()} alert {'enabled' if enabled else 'disabled'}."


def start_slack(store: StateStore) -> threading.Thread | None:
    """Start optional Socket Mode integration without exposing an HTTP endpoint."""
    bot_token = os.environ.get("SLACK_BOT_TOKEN", "").strip()
    app_token = os.environ.get("SLACK_APP_TOKEN", "").strip()
    allowed_users = {user.strip() for user in os.environ.get("SLACK_ALLOWED_USER_IDS", "").split(",") if user.strip()}
    if not (bot_token or app_token):
        return None
    if not (bot_token and app_token):
        log.error("Slack disabled: configure both the bot token and app token")
        return None

    try:
        from slack_bolt import App
        from slack_bolt.adapter.socket_mode import SocketModeHandler
    except ImportError:
        log.error("Slack disabled: install the slack-bolt dependency")
        return None

    try:
        app = App(token=bot_token)
    except Exception:
        log.exception("Slack disabled: could not initialize the app")
        return None

    @app.command("/matrix")
    def matrix_command(ack, command):
        message = handle_command(
            store, command.get("text", ""), command.get("user_id", ""), allowed_users
        )
        ack(response_type="ephemeral", text=message)

    def run() -> None:
        try:
            SocketModeHandler(app, app_token).start()
        except Exception:
            log.exception("Slack Socket Mode stopped")

    thread = threading.Thread(target=run, name="slack-socket-mode", daemon=True)
    thread.start()
    return thread
