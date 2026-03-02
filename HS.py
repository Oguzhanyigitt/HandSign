# handsign_hand_only.py
import cv2
import numpy as np
import mediapipe as mp
import pytesseract
import webbrowser
import sys

# Initialize MediaPipe Hands (using the models we just downloaded)
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.5
)

# Initialize Camera
cap = cv2.VideoCapture(0)
cap.set(3, 1280)
cap.set(4, 720)

canvas = np.zeros((720, 1280, 3), np.uint8)
xp, yp = 0, 0

# Action counters
read_counter = 0
clear_counter = 0
quit_counter = 0
ACTION_THRESHOLD = 20

def count_fingers(hand_landmarks):
    """Count raised fingers"""
    fingers = []
    
    # Thumb
    if hand_landmarks.landmark[4].x < hand_landmarks.landmark[3].x:
        fingers.append(1)
    else:
        fingers.append(0)
    
    # Other fingers
    tips = [8, 12, 16, 20]
    for tip in tips:
        if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[tip-2].y:
            fingers.append(1)
        else:
            fingers.append(0)
    
    return fingers

def process_text_and_execute(image_canvas):
    """Read canvas and search"""
    gray = cv2.cvtColor(image_canvas, cv2.COLOR_BGR2GRAY)
    
    try:
        text = pytesseract.image_to_string(gray, lang='eng+tur', config='--psm 7').strip()
        print(f"📝 Recognized: '{text}'")
        
        if not text:
            print("No text recognized")
            return
        
        text_lower = text.lower()
        
        if "youtube" in text_lower:
            webbrowser.open("https://www.youtube.com")
        elif "google" in text_lower:
            webbrowser.open("https://www.google.com")
        elif "unity" in text_lower:
            webbrowser.open("https://docs.unity3d.com/")
        elif "aeroscan" in text_lower:
            webbrowser.open("https://www.google.com/search?q=AeroScan+TUSAS")
        else:
            webbrowser.open(f"https://www.google.com/search?q={text}")
    except Exception as e:
        print(f"OCR Error: {e}")

print("="*50)
print("🎨 AIR CANVAS WITH HAND DETECTION")
print("="*50)
print("\n✋ HAND GESTURES:")
print("  • Draw: Point your index finger")
print("  • Read: Open hand (hold for 1 second)")
print("  • Clear: Make a fist (hold for 1 second)")
print("  • Quit: Show only pinky finger (hold for 1 second)")
print("  • Hover: Peace sign (index & middle)")
print("\n⌨️ KEYBOARD CONTROLS:")
print("  • Press 'q' to quit")
print("  • Press 'c' to clear canvas")
print("="*50)

while True:
    success, img = cap.read()
    if not success:
        print("Failed to grab frame")
        break
    
    img = cv2.flip(img, 1)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)
    
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            # Draw hand landmarks on the image
            mp_drawing.draw_landmarks(
                img, 
                hand_landmarks, 
                mp_hands.HAND_CONNECTIONS,
                mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
                mp_drawing.DrawingSpec(color=(0, 0, 255), thickness=2)
            )
            
            # Count fingers
            fingers = count_fingers(hand_landmarks)
            
            # Get finger positions
            h, w, _ = img.shape
            index_tip = (int(hand_landmarks.landmark[8].x * w), 
                        int(hand_landmarks.landmark[8].y * h))
            middle_tip = (int(hand_landmarks.landmark[12].x * w), 
                         int(hand_landmarks.landmark[12].y * h))
            
            # Display finger count
            finger_text = f"Fingers: {sum(fingers)}"
            cv2.putText(img, finger_text, (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            # GESTURE: READ - Open hand (all fingers up)
            if fingers == [1, 1, 1, 1, 1]:
                read_counter += 1
                cv2.putText(img, f"📖 READ: {read_counter}/{ACTION_THRESHOLD}", 
                          (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)
                if read_counter >= ACTION_THRESHOLD:
                    process_text_and_execute(canvas)
                    canvas = np.zeros((720, 1280, 3), np.uint8)
                    read_counter = 0
            
            # GESTURE: CLEAR - Fist (no fingers up)
            elif fingers == [0, 0, 0, 0, 0]:
                clear_counter += 1
                cv2.putText(img, f"🗑️ CLEAR: {clear_counter}/{ACTION_THRESHOLD}", 
                          (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
                if clear_counter >= ACTION_THRESHOLD:
                    canvas = np.zeros((720, 1280, 3), np.uint8)
                    print("Canvas cleared")
                    clear_counter = 0
            
            # GESTURE: QUIT - Pinky only
            elif fingers == [0, 0, 0, 0, 1]:
                quit_counter += 1
                cv2.putText(img, f"🚪 QUIT: {quit_counter}/{ACTION_THRESHOLD}", 
                          (10, 160), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 3)
                if quit_counter >= ACTION_THRESHOLD:
                    print("Goodbye!")
                    cap.release()
                    cv2.destroyAllWindows()
                    sys.exit()
            
            # GESTURE: HOVER - Peace sign (index and middle)
            elif fingers == [0, 1, 1, 0, 0]:
                xp, yp = 0, 0
                # Draw a rectangle between fingers
                cv2.rectangle(img, 
                            (index_tip[0]-20, index_tip[1]-20),
                            (middle_tip[0]+20, middle_tip[1]+20),
                            (255, 0, 255), cv2.FILLED)
                cv2.putText(img, "HOVER", (index_tip[0]-30, index_tip[1]-30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 255), 2)
            
            # GESTURE: DRAW - Index finger only
            elif fingers == [0, 1, 0, 0, 0] or fingers == [1, 1, 0, 0, 0]:
                cv2.circle(img, index_tip, 15, (255, 0, 255), cv2.FILLED)
                cv2.putText(img, "DRAW", (index_tip[0]-30, index_tip[1]-30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 255), 2)
                
                if xp == 0 and yp == 0:
                    xp, yp = index_tip
                
                # Draw on canvas
                cv2.line(canvas, (xp, yp), index_tip, (255, 255, 255), 25)
                xp, yp = index_tip
            
            else:
                # Reset counters if no gesture detected
                read_counter = max(0, read_counter - 1)
                clear_counter = max(0, clear_counter - 1)
                quit_counter = max(0, quit_counter - 1)
                xp, yp = 0, 0
    
    # Blend canvas with camera feed
    gray_canvas = cv2.cvtColor(canvas, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray_canvas, 50, 255, cv2.THRESH_BINARY_INV)
    mask = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
    img = cv2.bitwise_and(img, mask)
    img = cv2.bitwise_or(img, canvas)
    
    # Show instructions at the bottom
    instructions = "Index: Draw | Open Hand: Read | Fist: Clear | Pinky: Quit"
    cv2.putText(img, instructions, (10, img.shape[0]-20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    cv2.imshow("Air Canvas - Hand Detection Mode", img)
    
    # Keyboard fallback
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('c'):
        canvas = np.zeros((720, 1280, 3), np.uint8)

cap.release()
cv2.destroyAllWindows()