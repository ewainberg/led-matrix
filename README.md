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
Tetris, imminent bus, scheduled Thursday reminder, snake alert, bread alert,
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

Run the display tests after installing dependencies and configuring the device:

```bash
python -m unittest discover -s tests
```
