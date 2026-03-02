import cv2
import numpy as np
from cvzone.HandTrackingModule import HandDetector
import pytesseract
import webbrowser
import sys
import threading
from collections import deque

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

COMMAND_MAP = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "unity": "https://docs.unity3d.com/",
    "aeroscan": "https://www.google.com/search?q=AeroScan+TUSAS+LiftUp",
    "tusas": "https://www.google.com/search?q=AeroScan+TUSAS+LiftUp",
    "quantum": "https://www.google.com/search?q=Introduction+to+Classical+and+Quantum+Computing+Tomas+Wong",
    "phantom": "https://www.google.com/search?q=Phantom+Time+Hypothesis"
}

class AirCanvasApp:
    def __init__(self):
        self.cap = cv2.VideoCapture(0)
        self.cap.set(3, 1280)
        self.cap.set(4, 720)
        
        self.detector = HandDetector(detectionCon=0.7, maxHands=1)
        self.canvas = np.zeros((720, 1280, 3), np.uint8)

        self.xp, self.yp = 0, 0
        self.draw_buffer = deque(maxlen=4) 
        self.brush_thickness = 10 
        
        self.current_word = "" 
        
        self.execute_counter = 0
        self.clear_counter = 0
        self.quit_counter = 0
        self.letter_counter = 0 
        self.backspace_counter = 0 
        
        self.ACTION_THRESHOLD = 20
        self.LONG_ACTION_THRESHOLD = 40
        
        self.is_processing = False

    def process_letter_background(self, image_canvas):
        """Reads a single letter and appends it to the current word."""
        self.is_processing = True
        gray = cv2.cvtColor(image_canvas, cv2.COLOR_BGR2GRAY)
        
        try:
            custom_config = r'--psm 10 -c tessedit_char_whitelist=abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
            text = pytesseract.image_to_string(gray, lang='eng', config=custom_config).strip()
            
            if text:
                recognized_char = text[0].upper()
                self.current_word += recognized_char
                print(f"Recognized Letter: '{recognized_char}' | Current Word: '{self.current_word}'")
        except Exception as e:
            print("OCR Error:", e)
        finally:
            self.is_processing = False

    def execute_command(self):
        """Executes the built-up word and resets it."""
        text = self.current_word.lower()
        if not text:
            print("No word to execute!")
            return

        print(f"Attempting to execute: {text}")

        if "pubg" in text or "stranded" in text:
            webbrowser.open(f"https://www.google.com/search?q={text}+gameplay")
        else:
            matched = False
            for key, url in COMMAND_MAP.items():
                if key in text:
                    print(f"Executing shortcut for: {key}")
                    webbrowser.open(url)
                    matched = True
                    break
                    
            if not matched:
                print(f"Searching the web for: {text}")
                webbrowser.open(f"https://www.google.com/search?q={text}")
        
        self.current_word = ""

    def run(self):
        while True:
            success, img = self.cap.read()
            if not success: break
            
            img = cv2.flip(img, 1)
            hands, img = self.detector.findHands(img, draw=True, flipType=False)
            
            cv2.rectangle(img, (0, 0), (1280, 80), (0, 0, 0), cv2.FILLED) 
            cv2.putText(img, f"Current Word: {self.current_word}", (20, 55), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 255), 4)
            
            if self.is_processing:
                cv2.putText(img, "Thinking...", (1000, 55), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 165, 255), 3)

            if hands:
                hand = hands[0]
                lmList = hand["lmList"]
                fingers = self.detector.fingersUp(hand)
                
                x1, y1 = lmList[8][0], lmList[8][1]
                x2, y2 = lmList[12][0], lmList[12][1]
                
                # Action 1: EXECUTE WORD (Open Hand: 5 fingers)
                if fingers == [1, 1, 1, 1, 1]:
                    self.execute_counter += 1
                    cv2.putText(img, f"Executing... {self.execute_counter}/{self.ACTION_THRESHOLD}", (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)
                    if self.execute_counter >= self.ACTION_THRESHOLD:
                        self.execute_command()
                        self.canvas = np.zeros((720, 1280, 3), np.uint8) 
                        self.execute_counter = 0
                else:
                    self.execute_counter = 0

                # Action 2: SAVE LETTER (3 Fingers: Index, Middle, Ring)
                if fingers == [0, 1, 1, 1, 0]:
                    self.letter_counter += 1
                    cv2.putText(img, f"Saving Letter... {self.letter_counter}/{self.ACTION_THRESHOLD}", (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 3)
                    
                    if self.letter_counter >= self.ACTION_THRESHOLD and not self.is_processing:
                        threading.Thread(target=self.process_letter_background, args=(self.canvas.copy(),), daemon=True).start()
                        self.canvas = np.zeros((720, 1280, 3), np.uint8) 
                        self.letter_counter = 0
                else:
                    self.letter_counter = 0
                    
                # Action 3: BACKSPACE (Thumb and Pinky extended)
                if fingers == [1, 0, 0, 0, 1]:
                    self.backspace_counter += 1
                    cv2.putText(img, f"Backspace... {self.backspace_counter}/{self.ACTION_THRESHOLD}", (10, 180), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 165, 255), 3)
                    
                    if self.backspace_counter >= self.ACTION_THRESHOLD:
                        if len(self.current_word) > 0:
                            self.current_word = self.current_word[:-1] 
                        self.canvas = np.zeros((720, 1280, 3), np.uint8) 
                        self.backspace_counter = 0
                else:
                    self.backspace_counter = 0
                
                # Action 4: CLEAR EVERYTHING (Fist: 0 fingers) - NOW USES LONG_ACTION_THRESHOLD
                if fingers == [0, 0, 0, 0, 0]:
                    self.clear_counter += 1
                    cv2.putText(img, f"Clearing All... {self.clear_counter}/{self.LONG_ACTION_THRESHOLD}", (10, 230), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
                    if self.clear_counter >= self.LONG_ACTION_THRESHOLD:
                        self.canvas = np.zeros((720, 1280, 3), np.uint8)
                        self.current_word = "" 
                        self.clear_counter = 0
                else:
                    self.clear_counter = 0
                    
                # Action 5: QUIT (Pinky only)
                if fingers == [0, 0, 0, 0, 1]:
                    self.quit_counter += 1
                    cv2.putText(img, f"Quitting... {self.quit_counter}/{self.LONG_ACTION_THRESHOLD}", (10, 280), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 3)
                    if self.quit_counter >= self.LONG_ACTION_THRESHOLD:
                        break
                else:
                    self.quit_counter = 0

                # Action 6: HOVER (Index & Middle)
                if fingers == [0, 1, 1, 0, 0]:
                    cv2.rectangle(img, (x1, y1 - 25), (x2, y2 + 25), (255, 0, 255), cv2.FILLED)
                    self.xp, self.yp = 0, 0
                    self.draw_buffer.clear() 
                
                # Action 7: DRAW (Index only)
                elif fingers == [0, 1, 0, 0, 0] or fingers == [1, 1, 0, 0, 0]:
                    self.draw_buffer.append((x1, y1))
                    
                    smooth_x = int(sum(p[0] for p in self.draw_buffer) / len(self.draw_buffer))
                    smooth_y = int(sum(p[1] for p in self.draw_buffer) / len(self.draw_buffer))
                    
                    cv2.circle(img, (smooth_x, smooth_y), 10, (255, 0, 255), cv2.FILLED)
                    
                    if self.xp == 0 and self.yp == 0: 
                        self.xp, self.yp = smooth_x, smooth_y

                    cv2.line(self.canvas, (self.xp, self.yp), (smooth_x, smooth_y), (255, 255, 255), self.brush_thickness)
                    self.xp, self.yp = smooth_x, smooth_y
                
                else:
                    self.xp, self.yp = 0, 0
                    self.draw_buffer.clear()

            gray_canvas = cv2.cvtColor(self.canvas, cv2.COLOR_BGR2GRAY)
            _, mask = cv2.threshold(gray_canvas, 50, 255, cv2.THRESH_BINARY_INV)
            mask = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
            img = cv2.bitwise_and(img, mask)
            img = cv2.bitwise_or(img, self.canvas)

            cv2.imshow("Air Canvas AI", img)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'): break
            elif key == ord('c'): 
                self.canvas = np.zeros((720, 1280, 3), np.uint8)
                self.current_word = ""

        self.cap.release()
        cv2.destroyAllWindows()
        sys.exit()

if __name__ == "__main__":
    app = AirCanvasApp()
    app.run()