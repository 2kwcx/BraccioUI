# Braccio Coordinate Navigator

Find Braccio robot arm joint angles using keyboard controls — like a game.
Navigate each joint, press ENTER to record a position, then copy the
ready-made `Braccio.ServoMovement(...)` line straight into your main sketch.

---

## What you need

| Tool | Purpose | Download |
|------|---------|----------|
| Arduino IDE | Upload the coordinator sketch to the Braccio | Already installed |
| Processing | Run the arrow-key navigator UI on your PC | [processing.org](https://processing.org/download) |

---

## Setup — one time

### 1. Upload the Arduino sketch

Open `CoordinateNavigator/CoordinateNavigator.ino` in Arduino IDE and upload
it to your Arduino. This replaces your main sketch temporarily — it listens
for serial commands and moves the arm on demand.

### 2. Install Processing

Download and install Processing from [processing.org](https://processing.org/download).
No extra libraries needed — serial support is built in.

### 3. Find your serial port index

When you run the Processing sketch it prints a numbered list of serial ports
to the console, for example:

```
=== Available Serial Ports ===
[0] /dev/cu.usbmodem14201
[1] /dev/cu.Bluetooth-Incoming-Port
==============================
```

If your Arduino is not at index `0`, open `CoordinateNavigatorUI.pde` and
change the line near the top:

```java
final int PORT_INDEX = 0;   // ← change this number
```

### 4. Open and run the Processing sketch

Open `CoordinateNavigatorUI/CoordinateNavigatorUI.pde` in Processing and
press the **Run** button (▶).

> **Important:** Close the Arduino IDE Serial Monitor before running
> Processing — both cannot use the serial port at the same time.

---

## Controls

| Key | Joint |
|-----|-------|
| `←` / `→` | M1 Base rotation |
| `↑` / `↓` | M2 Shoulder |
| `W` / `S` | M3 Elbow |
| `A` / `D` | M4 Wrist Vertical |
| `R` / `F` | M5 Wrist Rotation |
| `O` / `C` | M6 Gripper (Open / Close) |
| Hold `SHIFT` | Fine mode — 1° steps instead of 5° |
| `ENTER` | Record current position |
| `BACKSPACE` | Clear recorded positions |

---

## Workflow

1. Run the Processing sketch — the arm moves to its home position.
2. Use the keys to navigate the arm over a ball.
3. The navigator displays the ready-to-use line at the top, e.g.:
   ```
   Braccio.ServoMovement(20, 40, 90, 35, 10, 130, 10);
   ```
4. Press `ENTER` to log it. Repeat for every ball position.
5. Copy the logged lines into your main Arduino sketch.
6. Re-upload your main sketch (`BraccioMain` or equivalent) when done.

---

## Joint limits

| Joint | Min | Max |
|-------|-----|-----|
| M1 Base | 0° | 180° |
| M2 Shoulder | 15° | 165° |
| M3 Elbow | 0° | 180° |
| M4 Wrist Vertical | 0° | 180° |
| M5 Wrist Rotation | 0° | 180° |
| M6 Gripper | 10° | 73° (10 = open, 73 = closed) |
