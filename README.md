# Braccio Coordinate Navigator

A terminal tool for finding Braccio robot arm joint angles using keyboard controls. Navigate each joint interactively, then copy the coordinates into your notes.

## Requirements

- Python 3.6+
- `pyserial` (optional — only needed for live robot control)

## Installation

### 1. Clone or download this project

Place the files in a folder on your machine.

### 2. Install Python

Check if Python is already installed:

```bash
python3 --version
```

If not installed, download it from [python.org](https://www.python.org/downloads/).

### 3. Install pyserial (optional)

Only needed if you want to send positions to the Braccio over USB in real time:

```bash
pip install pyserial
```

Skip this step if you just want to log coordinates without controlling the robot.

## Running the Script

```bash
cd path/to/Braccio
python3 coordinate_navigator.py
```

## Controls

| Key | Action |
|-----|--------|
| `←` / `→` | M1 Base rotation |
| `↑` / `↓` | M2 Shoulder |
| `W` / `S` | M3 Elbow |
| `A` / `D` | M4 Wrist Vertical |
| `R` / `F` | M5 Wrist Rotation |
| `O` / `C` | M6 Gripper (Open / Close) |
| `SHIFT` + movement | Fine adjustment (1° steps) |
| `ENTER` | Record current position |
| `T` | Send position to robot over serial |
| `X` | Clear recorded positions |
| `Q` / `ESC` | Quit and print all recorded positions |

## Usage Workflow

1. Run the script — the current joint angles display at the top.
2. Use the keys above to move each joint until the arm is over a ball.
3. Press `ENTER` to record the position.
4. Repeat for each ball.
5. Press `Q` to quit — all recorded positions are printed to the terminal for copying into Notepad.

## Serial Connection

If `pyserial` is installed and a Braccio/Arduino is plugged in via USB, the script auto-detects the port and shows `Serial: Connected: /dev/cu.usbXXX` (Mac) or `COM3` (Windows) at the top.

Press `T` at any time to send the current joint angles to the robot.

If no device is detected, the script still runs normally in coordinate-logging mode.

## Joint Limits

| Joint | Min | Max |
|-------|-----|-----|
| M1 Base | 0° | 180° |
| M2 Shoulder | 15° | 165° |
| M3 Elbow | 0° | 180° |
| M4 Wrist Vertical | 0° | 180° |
| M5 Wrist Rotation | 0° | 180° |
| M6 Gripper | 10° | 73° |
