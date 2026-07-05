#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();  

// Servo channel assignments on PCA9685
int baseChannel     = 0;  // Base rotation
int shoulderChannel = 1;  // Shoulder
int elbowChannel    = 2;  // Elbow
int wristChannel    = 3;  // Wrist (optional)
int wristRotateChannel = 4; // Wrist rotation (optional)
int gripperChannel  = 5;  // Gripper

// Servo pulse limits (adjust for your servos)
#define SERVOMIN  150  // Min pulse length out of 4096
#define SERVOMAX  600  // Max pulse length out of 4096

void setup() {
  Serial.begin(9600);
  pwm.begin();
  pwm.setPWMFreq(50);  // Analog servos run at ~50 Hz
}

void setServoAngle(int channel, int angle) {
  int pulse = map(angle, 0, 180, SERVOMIN, SERVOMAX);
  pwm.setPWM(channel, 0, pulse);
}

void loop() {
  if (Serial.available()) {
    String data = Serial.readStringUntil('\n');
    int t1, t2, t3, t4, t5, t6;

    // Expecting "T1,T2,T3,T4,T5,T6"
    sscanf(data.c_str(), "%d,%d,%d,%d,%d,%d", &t1, &t2, &t3, &t4, &t5, &t6);

    setServoAngle(baseChannel, t1);
    setServoAngle(shoulderChannel, t2);
    setServoAngle(elbowChannel, t3);
    setServoAngle(wristChannel, t4);
    setServoAngle(wristRotateChannel, t5);
    setServoAngle(gripperChannel, t6);

    Serial.printf("Received: %d,%d,%d,%d,%d,%d\n", t1,t2,t3,t4,t5,t6);
  }
}

