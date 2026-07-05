import cv2
import numpy as np

def get_limits(color, margin=10):
    """
    Convert BGR color to HSV limits for masking.
    Handles red hue wrap-around.
    """
    c = np.uint8([[color]])  # BGR values
    hsvC = cv2.cvtColor(c, cv2.COLOR_BGR2HSV)
    hue = hsvC[0][0][0]

    if hue >= 165:  # Upper red wrap-around
        lowerLimit = np.array([hue - margin, 100, 100], dtype=np.uint8)
        upperLimit = np.array([180, 255, 255], dtype=np.uint8)
    elif hue <= 15:  # Lower red wrap-around
        lowerLimit = np.array([0, 100, 100], dtype=np.uint8)
        upperLimit = np.array([hue + margin, 255, 255], dtype=np.uint8)
    else:
        lowerLimit = np.array([hue - margin, 100, 100], dtype=np.uint8)
        upperLimit = np.array([hue + margin, 255, 255], dtype=np.uint8)

    return lowerLimit, upperLimit


# --- Define chromatic colors in BGR ---
colors = {
    "yellow": [0, 255, 255],
    "red": [0, 0, 255],
    "blue": [255, 0, 0],
    "green": [0, 255, 0]
}

# --- Define achromatic ranges directly in HSV ---
special_colors = {
    "black": (np.array([0, 0, 0], dtype=np.uint8),
              np.array([180, 255, 50], dtype=np.uint8)),   # low value
    "gray":  (np.array([0, 0, 50], dtype=np.uint8),
              np.array([180, 50, 200], dtype=np.uint8)),   # low saturation, mid value
    "white": (np.array([0, 0, 200], dtype=np.uint8),
              np.array([180, 30, 255], dtype=np.uint8))    # high value, low saturation
}

cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    hsvImage = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    detected_colors = []  # keep track of what we see this frame

    # --- Chromatic colors ---
    for name, bgr in colors.items():
        lowerLimit, upperLimit = get_limits(color=bgr)
        mask = cv2.inRange(hsvImage, lowerLimit, upperLimit)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area > 500:
                x, y, w, h = cv2.boundingRect(cnt)
                cv2.rectangle(frame, (x, y), (x + w, y + h), bgr, 2)
                cv2.putText(frame, name, (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, bgr, 2)
                detected_colors.append(name)

    # --- Achromatic colors ---
    for name, (lowerLimit, upperLimit) in special_colors.items():
        mask = cv2.inRange(hsvImage, lowerLimit, upperLimit)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area > 500:
                x, y, w, h = cv2.boundingRect(cnt)
                cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 255, 255), 2)
                cv2.putText(frame, name, (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                detected_colors.append(name)

    # --- Log detected colors ---
    if detected_colors:
        print("Detected:", ", ".join(set(detected_colors)))

    cv2.imshow('Multi-Color Detection', frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
