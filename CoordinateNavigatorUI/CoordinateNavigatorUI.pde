/*
  Braccio Coordinate Navigator - Processing UI
  ----------------------------------------------
  Run this in Processing (processing.org) while the
  CoordinateNavigator.ino sketch is running on the Arduino.

  Controls:
    ← / →       M1 Base rotation
    ↑ / ↓       M2 Shoulder
    W / S       M3 Elbow
    A / D       M4 Wrist Vertical
    R / F       M5 Wrist Rotation
    O / C       M6 Gripper (Open / Close)
    SHIFT       Fine mode (1° steps)
    ENTER       Record current position
    BACKSPACE   Clear recorded positions
    ESC         Quit
*/

import processing.serial.*;

// ── Serial ─────────────────────────────────────────────────────────────────
Serial port;
boolean connected = false;
String serialStatus = "Not connected";

// ── Change PORT_INDEX to match your Arduino's port from the printed list ──
// 0 = first port, 1 = second port, etc.
final int PORT_INDEX = 0;
final int BAUD_RATE  = 115200;
final int STEP_DELAY = 20;  // ms between servo steps (10–30)

// ── Joint state ────────────────────────────────────────────────────────────
int[] joints  = { 90,  90,  90,  90,  90, 73 };
int[] minVals = {  0,  15,   0,   0,   0, 10 };
int[] maxVals = {180, 165, 180, 180, 180, 73 };
String[] names    = { "M1  Base", "M2  Shoulder", "M3  Elbow",
                      "M4  Wrist Ver", "M5  Wrist Rot", "M6  Gripper" };
String[] controls = { "← / →", "↑ / ↓", "W / S", "A / D", "R / F", "O / C" };

// ── Input state ────────────────────────────────────────────────────────────
boolean shiftHeld  = false;
boolean needsSend  = false;
int     stepCoarse = 5;
int     stepFine   = 1;

// ── Log ────────────────────────────────────────────────────────────────────
ArrayList<String> recorded = new ArrayList<String>();
String statusMsg = "";

// ── Layout constants ───────────────────────────────────────────────────────
final int W = 780;
final int H = 700;
final int MARGIN = 30;
final int JOINT_START_Y = 160;
final int JOINT_ROW_H   = 48;

// ── Colours ────────────────────────────────────────────────────────────────
color BG        = color(18, 18, 24);
color ACCENT    = color(0, 200, 160);
color DIM       = color(100, 110, 130);
color BRIGHT    = color(220, 225, 235);
color WARN      = color(230, 80, 80);
color HIGHLIGHT = color(255, 200, 60);
color BAR_FILL  = color(0, 180, 140);
color BAR_EMPTY = color(40, 44, 55);

PFont monoFont;

// ───────────────────────────────────────────────────────────────────────────
void setup() {
  size(780, 700);
  monoFont = createFont("Monospaced", 14, true);
  textFont(monoFont);

  // Print available ports to console so user can set PORT_INDEX
  println("=== Available Serial Ports ===");
  String[] portList = Serial.list();
  for (int i = 0; i < portList.length; i++) {
    println("[" + i + "] " + portList[i]);
  }
  println("==============================");
  println("Set PORT_INDEX at the top of the sketch if needed.");

  if (portList.length > PORT_INDEX) {
    try {
      port = new Serial(this, portList[PORT_INDEX], BAUD_RATE);
      port.bufferUntil('\n');
      connected = true;
      serialStatus = "Connected: " + portList[PORT_INDEX];
    } catch (Exception e) {
      serialStatus = "Failed to open port [" + PORT_INDEX + "]: " + e.getMessage();
    }
  } else {
    serialStatus = "No serial port at index " + PORT_INDEX + " — display only";
  }
}

// ───────────────────────────────────────────────────────────────────────────
void draw() {
  background(BG);

  drawTitle();
  drawSerialStatus();
  drawCurrentPosition();
  drawJoints();
  drawLegend();
  drawStatus();
  drawLog();

  // Send to robot if a joint changed
  if (needsSend && connected) {
    sendPosition();
    needsSend = false;
  }
}

// ── Serial receive ─────────────────────────────────────────────────────────
void serialEvent(Serial p) {
  String msg = p.readStringUntil('\n');
  if (msg != null) {
    msg = msg.trim();
    if (msg.startsWith("OK:")) {
      statusMsg = "Robot moved → " + msg.substring(3);
    } else if (msg.equals("READY")) {
      statusMsg = "Robot ready.";
    }
  }
}

// ── Send joint angles to Arduino ───────────────────────────────────────────
void sendPosition() {
  if (!connected) return;
  String cmd = STEP_DELAY + "," +
               joints[0] + "," + joints[1] + "," + joints[2] + "," +
               joints[3] + "," + joints[4] + "," + joints[5] + "\n";
  port.write(cmd);
}

// ── Adjust a joint value ───────────────────────────────────────────────────
void adjust(int idx, int delta) {
  int step = shiftHeld ? stepFine : stepCoarse;
  joints[idx] = constrain(joints[idx] + delta * step, minVals[idx], maxVals[idx]);
  needsSend = true;
}

// ── Key handling ───────────────────────────────────────────────────────────
void keyPressed() {
  if (key == CODED) {
    if      (keyCode == SHIFT) { shiftHeld = true; return; }
    if      (keyCode == LEFT)  adjust(0, -1);
    else if (keyCode == RIGHT) adjust(0, +1);
    else if (keyCode == UP)    adjust(1, +1);
    else if (keyCode == DOWN)  adjust(1, -1);
  } else {
    switch (Character.toLowerCase(key)) {
      case 'w': adjust(2, +1); break;
      case 's': adjust(2, -1); break;
      case 'a': adjust(3, -1); break;
      case 'd': adjust(3, +1); break;
      case 'r': adjust(4, +1); break;
      case 'f': adjust(4, -1); break;
      case 'o': adjust(5, +1); break;  // open (higher value = more open for Braccio? check your hardware)
      case 'c': adjust(5, -1); break;  // close
      case '\n': case '\r':
        recordPosition(); break;
      case BACKSPACE:
        if (!recorded.isEmpty()) recorded.clear();
        statusMsg = "Log cleared.";
        break;
    }
  }
}

void keyReleased() {
  if (key == CODED && keyCode == SHIFT) shiftHeld = false;
}

// ── Record current position ────────────────────────────────────────────────
void recordPosition() {
  String pos = positionString();
  String ts  = nf(hour(), 2) + ":" + nf(minute(), 2) + ":" + nf(second(), 2);
  recorded.add("[" + ts + "]  " + pos);
  statusMsg = "Recorded #" + recorded.size() + ": " + positionTuple();
}

// ── Format helpers ─────────────────────────────────────────────────────────
String positionString() {
  return "M1=" + joints[0] + " M2=" + joints[1] + " M3=" + joints[2] +
         " M4=" + joints[3] + " M5=" + joints[4] + " M6=" + joints[5];
}

String positionTuple() {
  return "(" + joints[0] + ", " + joints[1] + ", " + joints[2] + ", " +
               joints[3] + ", " + joints[4] + ", " + joints[5] + ")";
}

// ── Draw helpers ───────────────────────────────────────────────────────────
void drawTitle() {
  fill(ACCENT);
  textSize(18);
  textAlign(CENTER, TOP);
  text("BRACCIO COORDINATE NAVIGATOR", W / 2, 14);
  textAlign(LEFT, TOP);
}

void drawSerialStatus() {
  textSize(12);
  fill(connected ? ACCENT : WARN);
  text("Serial: " + serialStatus, MARGIN, 42);
}

void drawCurrentPosition() {
  int y = 70;
  fill(DIM);
  textSize(12);
  text("CURRENT POSITION", MARGIN, y);

  fill(BRIGHT);
  textSize(15);
  text(positionString(), MARGIN, y + 18);

  fill(HIGHLIGHT);
  textSize(13);
  text("Braccio.ServoMovement(" + STEP_DELAY + ", " +
       joints[0] + ", " + joints[1] + ", " + joints[2] + ", " +
       joints[3] + ", " + joints[4] + ", " + joints[5] + ");",
       MARGIN, y + 40);
}

void drawJoints() {
  int barW = 240;
  fill(DIM);
  textSize(12);
  text("JOINTS", MARGIN, JOINT_START_Y - 18);

  for (int i = 0; i < 6; i++) {
    int y = JOINT_START_Y + i * JOINT_ROW_H;
    boolean atLimit = (joints[i] == minVals[i] || joints[i] == maxVals[i]);

    // Name
    fill(DIM);
    textSize(13);
    text(names[i], MARGIN, y + 4);

    // Value
    fill(atLimit ? WARN : BRIGHT);
    textSize(16);
    textAlign(RIGHT, TOP);
    text(nf(joints[i], 3) + "°", MARGIN + 200, y);
    textAlign(LEFT, TOP);

    // Bar background
    noStroke();
    fill(BAR_EMPTY);
    rect(MARGIN + 210, y + 4, barW, 14, 4);

    // Bar fill
    float pct = (float)(joints[i] - minVals[i]) / (maxVals[i] - minVals[i]);
    fill(atLimit ? WARN : BAR_FILL);
    rect(MARGIN + 210, y + 4, pct * barW, 14, 4);

    // Range
    fill(DIM);
    textSize(11);
    text("[" + minVals[i] + "–" + maxVals[i] + "]", MARGIN + 460, y + 4);

    // Control hint
    fill(HIGHLIGHT);
    textSize(12);
    text(controls[i], MARGIN + 540, y + 4);
  }
}

void drawLegend() {
  int y = JOINT_START_Y + 6 * JOINT_ROW_H + 12;
  fill(DIM);
  textSize(12);
  text("CONTROLS", MARGIN, y);
  y += 16;

  String[][] legend = {
    { "← →",   "M1 Base" },
    { "↑ ↓",   "M2 Shoulder" },
    { "W / S",  "M3 Elbow" },
    { "A / D",  "M4 Wrist Vertical" },
    { "R / F",  "M5 Wrist Rotation" },
    { "O / C",  "M6 Gripper" },
    { "SHIFT",  "Fine mode (1°)" },
    { "ENTER",  "Record position" },
    { "BKSP",   "Clear log" },
  };

  int cols = 3;
  int colW = (W - MARGIN * 2) / cols;
  for (int i = 0; i < legend.length; i++) {
    int col = i / 3;
    int row = i % 3;
    int lx = MARGIN + col * colW;
    int ly = y + row * 18;
    fill(HIGHLIGHT);
    textSize(12);
    text(legend[i][0], lx, ly);
    fill(BRIGHT);
    text("  " + legend[i][1], lx + 58, ly);
  }
}

void drawStatus() {
  int y = H - 120;
  if (statusMsg.length() > 0) {
    fill(HIGHLIGHT);
    textSize(12);
    text(statusMsg, MARGIN, y);
  }
}

void drawLog() {
  int y = H - 100;
  fill(DIM);
  textSize(12);
  text("RECORDED POSITIONS (" + recorded.size() + ")  —  press ENTER to add, BACKSPACE to clear", MARGIN, y);
  y += 16;

  int maxLines = 4;
  int start = max(0, recorded.size() - maxLines);
  for (int i = start; i < recorded.size(); i++) {
    fill(BRIGHT);
    textSize(12);
    text(recorded.get(i), MARGIN, y + (i - start) * 18);
  }
}
