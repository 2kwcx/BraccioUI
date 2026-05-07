#!/usr/bin/env python3
"""
Braccio Robot Arm - Coordinate Navigator
=========================================
Control each joint with keyboard shortcuts (game-style).
Press ENTER to record a position, then copy from the log below.

Controls:
  ←/→       M1 Base rotation
  ↑/↓       M2 Shoulder
  W / S     M3 Elbow
  A / D     M4 Wrist vertical
  R / F     M5 Wrist rotation
  O / C     M6 Gripper (Open / Close)

  Hold SHIFT  Fine adjustment (1° instead of 5°)
  ENTER       Record current position
  X           Clear recorded positions
  T           Send to robot over serial (if connected)
  ESC / Q     Quit
"""

import curses
import sys
import time
from datetime import datetime

try:
    import serial
    import serial.tools.list_ports
    SERIAL_AVAILABLE = True
except ImportError:
    SERIAL_AVAILABLE = False

# ── Joint definitions ─────────────────────────────────────────────────────────
JOINTS = [
    {"name": "M1  Base      ", "min":  0, "max": 180, "value": 90},
    {"name": "M2  Shoulder  ", "min": 15, "max": 165, "value": 90},
    {"name": "M3  Elbow     ", "min":  0, "max": 180, "value": 90},
    {"name": "M4  Wrist Ver ", "min":  0, "max": 180, "value": 90},
    {"name": "M5  Wrist Rot ", "min":  0, "max": 180, "value": 90},
    {"name": "M6  Gripper   ", "min": 10, "max":  73, "value": 73},
]

STEP_COARSE = 5
STEP_FINE   = 1
SERIAL_BAUD = 115200
SERIAL_STEP_DELAY = 20   # ms between steps, sent to Braccio


def find_braccio_port():
    """Try to auto-detect an Arduino/Braccio serial port."""
    if not SERIAL_AVAILABLE:
        return None
    for p in serial.tools.list_ports.comports():
        desc = (p.description or "").lower()
        if any(k in desc for k in ("arduino", "ch340", "cp210", "ftdi", "usbserial")):
            return p.device
    return None


def clamp(value, lo, hi):
    return max(lo, min(hi, value))


def position_string(joints):
    vals = [str(j["value"]) for j in joints]
    return "M1={} M2={} M3={} M4={} M5={} M6={}".format(*vals)


def position_tuple_string(joints):
    vals = [str(j["value"]) for j in joints]
    return "({})".format(", ".join(vals))


def send_to_robot(ser, joints, step_delay=SERIAL_STEP_DELAY):
    """Send a position command to the Braccio via serial.

    Format expected by the standard Braccio library sketch:
        <step_delay,M1,M2,M3,M4,M5,M6>
    Adjust this string to match your Arduino sketch if different.
    """
    vals = [j["value"] for j in joints]
    cmd = "<{},{},{},{},{},{},{}>\\n".format(step_delay, *vals)
    ser.write(cmd.encode())


def draw_bar(window, y, x, value, lo, hi, width=20):
    filled = int((value - lo) / (hi - lo) * width)
    bar = "█" * filled + "░" * (width - filled)
    window.addstr(y, x, bar)


def main(stdscr):
    curses.curs_set(0)
    stdscr.nodelay(False)
    stdscr.keypad(True)

    # Colours
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_CYAN,    -1)   # header / labels
    curses.init_pair(2, curses.COLOR_GREEN,   -1)   # values / bars
    curses.init_pair(3, curses.COLOR_YELLOW,  -1)   # recorded entries
    curses.init_pair(4, curses.COLOR_RED,     -1)   # warnings / limits
    curses.init_pair(5, curses.COLOR_WHITE,   -1)   # normal text
    curses.init_pair(6, curses.COLOR_MAGENTA, -1)   # serial status

    joints = [dict(j) for j in JOINTS]   # working copy
    recorded = []
    status_msg = ""
    serial_conn = None

    # ── Try to open serial port ───────────────────────────────────────────────
    port = find_braccio_port()
    if port and SERIAL_AVAILABLE:
        try:
            serial_conn = serial.Serial(port, SERIAL_BAUD, timeout=1)
            time.sleep(2)   # let Arduino reset
            serial_status = "Connected: {}".format(port)
        except Exception as e:
            serial_status = "Serial error: {}".format(e)
    elif not SERIAL_AVAILABLE:
        serial_status = "pyserial not installed (pip install pyserial)"
    else:
        serial_status = "No Braccio detected — copy mode only"

    while True:
        stdscr.clear()
        rows, cols = stdscr.getmaxyx()

        # ── Title bar ─────────────────────────────────────────────────────────
        title = "  BRACCIO COORDINATE NAVIGATOR  "
        stdscr.attron(curses.color_pair(1) | curses.A_BOLD)
        stdscr.addstr(0, max(0, (cols - len(title)) // 2), title)
        stdscr.attroff(curses.color_pair(1) | curses.A_BOLD)

        # ── Serial status ─────────────────────────────────────────────────────
        stdscr.attron(curses.color_pair(6))
        stdscr.addstr(1, 2, "Serial: " + serial_status)
        stdscr.attroff(curses.color_pair(6))

        # ── Current position (easy to read/copy) ──────────────────────────────
        pos_str  = position_string(joints)
        tup_str  = position_tuple_string(joints)
        stdscr.attron(curses.color_pair(2) | curses.A_BOLD)
        stdscr.addstr(3, 2, "CURRENT POSITION")
        stdscr.attroff(curses.color_pair(2) | curses.A_BOLD)
        stdscr.attron(curses.color_pair(5))
        stdscr.addstr(4, 2, pos_str)
        stdscr.addstr(5, 2, "Tuple: " + tup_str)
        stdscr.attroff(curses.color_pair(5))

        # ── Joint sliders ─────────────────────────────────────────────────────
        stdscr.attron(curses.color_pair(1) | curses.A_BOLD)
        stdscr.addstr(7, 2, "JOINTS")
        stdscr.attroff(curses.color_pair(1) | curses.A_BOLD)

        controls = ["←/→", "↑/↓", "W/S", "A/D", "R/F", "O/C"]
        for i, j in enumerate(joints):
            row = 8 + i
            at_min = j["value"] == j["min"]
            at_max = j["value"] == j["max"]
            color = curses.color_pair(4) if (at_min or at_max) else curses.color_pair(5)

            stdscr.attron(curses.color_pair(1))
            stdscr.addstr(row, 2, j["name"])
            stdscr.attroff(curses.color_pair(1))

            stdscr.attron(color | curses.A_BOLD)
            stdscr.addstr(row, 18, "{:>3}°".format(j["value"]))
            stdscr.attroff(color | curses.A_BOLD)

            stdscr.attron(curses.color_pair(2))
            draw_bar(stdscr, row, 24, j["value"], j["min"], j["max"], width=24)
            stdscr.attroff(curses.color_pair(2))

            stdscr.attron(curses.color_pair(5))
            stdscr.addstr(row, 49, "  [{:>3}-{:<3}]  {}".format(
                j["min"], j["max"], controls[i]))
            stdscr.attroff(curses.color_pair(5))

        # ── Controls legend ───────────────────────────────────────────────────
        legend_row = 16
        stdscr.attron(curses.color_pair(1) | curses.A_BOLD)
        stdscr.addstr(legend_row, 2, "CONTROLS")
        stdscr.attroff(curses.color_pair(1) | curses.A_BOLD)

        legend = [
            ("←/→",   "M1 Base"),
            ("↑/↓",   "M2 Shoulder"),
            ("W/S",   "M3 Elbow"),
            ("A/D",   "M4 Wrist Ver"),
            ("R/F",   "M5 Wrist Rot"),
            ("O/C",   "M6 Gripper"),
            ("SHIFT", "Fine (1°)"),
            ("ENTER", "Record position"),
            ("T",     "Send to robot"),
            ("X",     "Clear log"),
            ("Q/ESC", "Quit"),
        ]
        col_offsets = [2, 28, 54]
        for idx, (key, desc) in enumerate(legend):
            r = legend_row + 1 + (idx % 6)
            c = col_offsets[idx // 6]
            stdscr.attron(curses.color_pair(3) | curses.A_BOLD)
            stdscr.addstr(r, c, "{:<7}".format(key))
            stdscr.attroff(curses.color_pair(3) | curses.A_BOLD)
            stdscr.attron(curses.color_pair(5))
            stdscr.addstr(r, c + 8, desc)
            stdscr.attroff(curses.color_pair(5))

        # ── Status message ────────────────────────────────────────────────────
        if status_msg:
            stdscr.attron(curses.color_pair(3) | curses.A_BOLD)
            stdscr.addstr(24, 2, status_msg)
            stdscr.attroff(curses.color_pair(3) | curses.A_BOLD)

        # ── Recorded positions ────────────────────────────────────────────────
        log_start_row = 25
        stdscr.attron(curses.color_pair(1) | curses.A_BOLD)
        stdscr.addstr(log_start_row, 2,
                      "RECORDED POSITIONS ({})".format(len(recorded)))
        stdscr.attroff(curses.color_pair(1) | curses.A_BOLD)

        visible_rows = max(0, rows - log_start_row - 3)
        shown = recorded[-visible_rows:] if visible_rows else []
        for i, entry in enumerate(shown):
            r = log_start_row + 1 + i
            if r >= rows - 1:
                break
            stdscr.attron(curses.color_pair(5))
            stdscr.addstr(r, 2, entry[:cols - 4])
            stdscr.attroff(curses.color_pair(5))

        stdscr.refresh()

        # ── Input handling ────────────────────────────────────────────────────
        ch = stdscr.getch()

        def adjust(joint_idx, delta):
            j = joints[joint_idx]
            j["value"] = clamp(j["value"] + delta, j["min"], j["max"])

        # Determine step size (SHIFT held = fine)
        # curses doesn't expose shift state directly for arrow keys,
        # but shifted letter keys produce uppercase already.
        # For arrow keys we use KEY_SR / KEY_SF / KEY_SLEFT / KEY_SRIGHT.
        fine = False

        if ch == curses.KEY_SLEFT or ch == curses.KEY_SRIGHT:
            fine = True
            ch = curses.KEY_LEFT if ch == curses.KEY_SLEFT else curses.KEY_RIGHT
        elif ch == curses.KEY_SR or ch == curses.KEY_SF:
            fine = True
            ch = curses.KEY_UP if ch == curses.KEY_SR else curses.KEY_DOWN

        step = STEP_FINE if fine else STEP_COARSE

        # Arrow keys → M1 and M2
        if   ch == curses.KEY_LEFT:  adjust(0, -step)
        elif ch == curses.KEY_RIGHT: adjust(0, +step)
        elif ch == curses.KEY_UP:    adjust(1, +step)
        elif ch == curses.KEY_DOWN:  adjust(1, -step)

        # Letter keys (case-insensitive)
        elif ch in (ord('w'), ord('W')): adjust(2, +step)
        elif ch in (ord('s'), ord('S')): adjust(2, -step)
        elif ch in (ord('a'), ord('A')): adjust(3, -step)
        elif ch in (ord('d'), ord('D')): adjust(3, +step)
        elif ch in (ord('r'), ord('R')): adjust(4, +step)
        elif ch in (ord('f'), ord('F')): adjust(4, -step)
        elif ch in (ord('o'), ord('O')): adjust(5, +step)   # open
        elif ch in (ord('c'), ord('C')): adjust(5, -step)   # close

        # ENTER → record
        elif ch in (curses.KEY_ENTER, ord('\n'), ord('\r')):
            ts = datetime.now().strftime("%H:%M:%S")
            entry = "[{}]  {}   tuple={}".format(
                ts, position_string(joints), position_tuple_string(joints))
            recorded.append(entry)
            status_msg = "Recorded #{}: {}".format(
                len(recorded), position_tuple_string(joints))

        # T → send to robot
        elif ch in (ord('t'), ord('T')):
            if serial_conn and serial_conn.is_open:
                try:
                    send_to_robot(serial_conn, joints)
                    status_msg = "Sent to robot: " + position_tuple_string(joints)
                except Exception as e:
                    status_msg = "Send error: {}".format(e)
            else:
                status_msg = "No serial connection — cannot send."

        # X → clear log
        elif ch in (ord('x'), ord('X')):
            recorded.clear()
            status_msg = "Recorded positions cleared."

        # Q / ESC → quit
        elif ch in (ord('q'), ord('Q'), 27):
            break

    # ── On exit, print recorded positions to stdout ───────────────────────────
    if serial_conn:
        serial_conn.close()

    curses.endwin()
    if recorded:
        print("\n=== Recorded Positions ===")
        for entry in recorded:
            print(entry)
        print("==========================\n")
    else:
        print("No positions recorded.")


if __name__ == "__main__":
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        pass
