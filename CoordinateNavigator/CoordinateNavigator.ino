/*
  Braccio Coordinate Navigator - Arduino Sketch
  -----------------------------------------------
  Upload this sketch when finding ball coordinates.
  It listens for serial commands from the Processing UI
  and moves the arm to the requested position.

  Serial format received:  step,M1,M2,M3,M4,M5,M6
  Example:                 20,90,90,90,90,90,73

  When done finding coordinates, re-upload your main sketch.
*/

#include <Braccio.h>
#include <Servo.h>

Servo base;
Servo shoulder;
Servo elbow;
Servo wrist_ver;
Servo wrist_rot;
Servo gripper;

// Starting position (safe home)
int curStep = 20;
int curM1 = 90;
int curM2 = 90;
int curM3 = 90;
int curM4 = 90;
int curM5 = 90;
int curM6 = 73;

void setup() {
  Serial.begin(115200);
  delay(5000);
  Braccio.begin();

  // Move to home position
  Braccio.ServoMovement(curStep, curM1, curM2, curM3, curM4, curM5, curM6);
  Serial.println("READY");
}

void loop() {
  if (Serial.available() > 0) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    if (cmd.length() == 0) return;

    // Parse comma-separated: step,M1,M2,M3,M4,M5,M6
    int vals[7];
    int count = 0;
    char buf[64];
    cmd.toCharArray(buf, sizeof(buf));
    char* token = strtok(buf, ",");
    while (token != NULL && count < 7) {
      vals[count++] = atoi(token);
      token = strtok(NULL, ",");
    }

    if (count == 7) {
      curStep = vals[0];
      curM1   = vals[1];
      curM2   = vals[2];
      curM3   = vals[3];
      curM4   = vals[4];
      curM5   = vals[5];
      curM6   = vals[6];

      Braccio.ServoMovement(curStep, curM1, curM2, curM3, curM4, curM5, curM6);

      // Echo back confirmation
      Serial.print("OK:");
      Serial.print(curM1); Serial.print(",");
      Serial.print(curM2); Serial.print(",");
      Serial.print(curM3); Serial.print(",");
      Serial.print(curM4); Serial.print(",");
      Serial.print(curM5); Serial.print(",");
      Serial.println(curM6);
    }
  }
}
