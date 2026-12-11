## Installation

### 1. Create a virtual environment

It is recommended to use a virtual environment to isolate dependencies.

```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Create the environment file

Copy the example file:

```bash
cp .env.example .env
```

- Add your weather API key to `.env`
- The `NEXT_URL` variable can be ignored

### 4. Configure device settings

Copy the example device configuration:

```bash
cd config
cp device.py.example device.py
cd ..
```

Edit `config/device.py` as needed for your matrix setup.

---

## Running the Application

When running the app, you will likely encounter a permission error related to `/dev/mem`.

The `rpi_ws281x` library requires elevated permissions because it accesses physical memory and PWM hardware directly.

Run the app as root using the Python interpreter inside your virtual environment:

```bash
sudo /home/user/led-matrix/venv/bin/python /home/user/led-matrix/app.py
```

Replace `/home/user/led-matrix` with the correct path to your project.

## Display priority and reminders

The display selects one presentation at a time, in this order: power off,
Tetris, snake alert, bread alert, imminent bus, scheduled Thursday reminder,
manual reminder, and normal rotation. The dashboard and `/api/state` report
the selected display and the reason it was selected.

On Thursday, outside quiet hours, the reminder runs for 12 seconds after every
completed normal rotation (weather, bus, excuse, message). Counting
restarts on a new day, after quiet hours, and on application restart. Paused or
forced rotation and time spent in other presentations do not count as normal
rotation. Higher-priority displays can interrupt or suppress the reminder;
missed reminders are not replayed. The debug controls can display it manually
on other days.

Fetches run separately from display scheduling so slow APIs do not stop
rotation, quiet-hour checks, or reminder checks.

Set or clear a countdown from the dashboard. Enter the date and time in the
matrix's configured timezone. When set, the countdown appears in the normal
rotation and displays `TIME'S UP` after the target until cleared. The target
is saved in `data/countdown.json` and survives app restarts. Set the
`COUNTDOWN_STATE_FILE` environment variable to use a different file.

Run the display tests after installing dependencies and configuring the device:

```bash
python -m unittest discover -s tests
```

## Optional Slack controls

Create a Slack app in your workspace and enable **Socket Mode**. Create an
app-level token with the `connections:write` scope, add a `/matrix` slash
command, and grant the bot the `commands` scope. Install the app to the
workspace and copy its bot token and app-level token into the device's `.env`:

```dotenv
SLACK_BOT_TOKEN=xoxb-...
SLACK_APP_TOKEN=xapp-...
# Optional: restrict commands to these users. Leave blank to allow workspace users.
SLACK_ALLOWED_USER_IDS=
```

Both tokens are required to enable the integration; leave them blank to disable
it. By default, anyone who can use the command in the workspace can control
the alerts. To restrict access, set the optional comma-separated allowlist to
actual Slack user IDs.
Install the updated requirements and restart the application. The Pi connects
outbound to Slack, so no public inbound webhook is required.

Users can run `/matrix bread on`, `/matrix bread off`,
`/matrix snake on`, or `/matrix snake off`. Replies are private. These commands
set the same alert switches as the web interface. Each alert turns off
automatically 30 minutes after it is enabled; enabling it again restarts its
timer. Alerts also turn off on application restart. Existing display priorities
and power settings still apply, so an enabled alert may be temporarily hidden.
Run `/matrix help` to see the commands, including
`/matrix timer set YYYY-MM-DD HH:MM` and `/matrix timer clear`. Timer input
uses the matrix's configured timezone and a 24-hour clock.
