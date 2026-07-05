import cv2
import numpy as np
import serial
import time
import math

# === Serial Setup ===
esp32 = serial.Serial('COM5', 9600, timeout=1)
time.sleep(2)

# === Calibration Values ===
cm_per_pixel_x = 0.031
cm_per_pixel_y = 0.042
origin_x, origin_y = 320, 240

# === Link lengths (from URDF, in cm) ===
L1 = 10.3   # shoulder to elbow
L2 = 8.9    # elbow to wrist
L3 = 6.0    # wrist to gripper

# === Drop Zones ===
drop_zones = {
    "red":   (5, 10),
    "green": (10, 10),
    "blue":  (15, 10)
}

# === Helper Functions ===
def pixel_to_robot(px, py):
    dx = (px - origin_x) * cm_per_pixel_x
    dy = (py - origin_y) * cm_per_pixel_y
    return dx, dy

def inverse_kinematics_6dof(x, y, z=5):
    # Base rotation
    T1 = math.degrees(math.atan2(y, x))
    T1 = int(np.clip(T1 + 90, 0, 180))

    # Distance to target
    r = math.sqrt(x**2 + y**2)
    z = max(z, 0)

    # Planar 2-link IK for shoulder and elbow
    cos_angle2 = (r**2 + z**2 - L1**2 - L2**2) / (2 * L1 * L2)
    cos_angle2 = np.clip(cos_angle2, -1, 1)
    angle2 = math.acos(cos_angle2)

    angle1 = math.atan2(z, r) - math.atan2(L2 * math.sin(angle2), L1 + L2 * math.cos(angle2))

    T2 = int(np.clip(math.degrees(angle1) + 90, 0, 180))
    T3 = int(np.clip(math.degrees(angle2), 0, 180))

    # Wrist/gripper defaults
    T4 = 90
    T5 = 90
    T6 = 0
    return T1, T2, T3, T4, T5, T6

def send_angles(T1, T2, T3, T4, T5, T6):
    cmd = f"{T1},{T2},{T3},{T4},{T5},{T6}\n"
    esp32.write(cmd.encode())
    print("Sent:", cmd)
    time.sleep(0.5)

def pick_and_place(color, x, y):
    # Move above block
    T1, T2, T3, T4, T5, T6 = inverse_kinematics_6dof(x, y, z=5)
    send_angles(T1, T2, T3, T4, T5, 0)

    # Lower to block
    T1, T2, T3, T4, T5, T6 = inverse_kinematics_6dof(x, y, z=0)
    send_angles(T1, T2, T3, T4, T5, 0)

    # Close gripper
    send_angles(T1, T2, T3, T4, T5, 90)
    time.sleep(1)

    # Lift block
    T1, T2, T3, T4, T5, T6 = inverse_kinematics_6dof(x, y, z=10)
    send_angles(T1, T2, T3, T4, T5, 90)

    # Move to drop zone
    dx, dy = drop_zones[color]
    T1, T2, T3, T4, T5, T6 = inverse_kinematics_6dof(dx, dy, z=10)
    send_angles(T1, T2, T3, T4, T5, 90)

    # Release
    send_angles(T1, T2, T3, T4, T5, 0)

# === Vision Setup ===
cap = cv2.VideoCapture(1)
if not cap.isOpened():
    print("External webcam not found, using default camera")
    cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        print("Camera not responding")
        break

    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    masks = {
        "red": cv2.inRange(hsv, np.array([0,120,70]), np.array([10,255,255])) +
               cv2.inRange(hsv, np.array([170,120,70]), np.array([180,255,255])),
        "green": cv2.inRange(hsv, np.array([35,100,100]), np.array([85,255,255])),
        "blue": cv2.inRange(hsv, np.array([90,100,100]), np.array([130,255,255]))
    }

    for color, mask in masks.items():
        contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area > 500:
                x,y,w,h = cv2.boundingRect(cnt)
                cx, cy = x+w//2, y+h//2
                cv2.circle(frame, (cx,cy), 5, (0,0,0), -1)
                dx, dy = pixel_to_robot(cx, cy)
                print(f"{color} block at robot coords: {dx:.2f}, {dy:.2f}")
                pick_and_place(color, dx, dy)

    cv2.imshow("Vision", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
