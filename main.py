# main.py
"""
Ana Program - El Hareketi ile Puzzle Oyunu
1. El ile kare çiz → Ekran görüntüsü al
2. El hareketleri ile puzzle çöz
"""

import cv2
import time
from datetime import datetime
import os

from hand_detector import HandDetector
from hand_gesture_puzzle import HandGesturePuzzle
from config import *


def capture_screenshot_with_hand():
    """El hareketi ile ekran görüntüsü alma aşaması"""
    print("=" * 60)
    print("🎮 HAND GESTURE PUZZLE GAME")
    print("=" * 60)
    print("\n📸 PHASE 1: Capture Screenshot")
    print("Starting camera...")
    
    # Kamera başlat
    cap = cv2.VideoCapture(CAMERA_ID)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, FPS)
    
    if not cap.isOpened():
        print("❌ ERROR: Cannot open camera!")
        print("Try changing CAMERA_ID in config.py (0, 1, or 2)")
        return None
    
    print("✅ Camera ready!")
    print("\nINSTRUCTIONS:")
    print("1. Point your index finger at corner #1")
    print("2. Move to corners #2, #3, #4 in order")
    print("3. Complete the square - screenshot will be captured!")
    print("\nPress 'Q' to quit | 'R' to reset corners\n")
    
    # El dedektörü
    detector = HandDetector()
    
    # Döngü
    screenshot_path = None
    screenshot_taken = False
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Failed to read frame")
            break
        
        # Ayna efekti
        if FLIP_CAMERA:
            frame = cv2.flip(frame, 1)
        
        # El tespit et
        frame, hand_landmarks = detector.find_hands(frame)
        
        # İşaret parmağı pozisyonu
        finger_pos = detector.get_finger_tip(hand_landmarks, frame.shape)
        
        # Parmak izi güncelle
        detector.update_trail(finger_pos)
        detector.draw_trail(frame)
        
        # Parmak pozisyonunu göster
        if finger_pos:
            cv2.circle(frame, finger_pos, 15, (255, 0, 255), -1)
            cv2.circle(frame, finger_pos, 20, (255, 255, 255), 2)
        
        # Köşeleri kontrol et
        should_capture = detector.update_corners(frame, finger_pos)
        
        # Ekran görüntüsü al
        if should_capture and not screenshot_taken:
            # Temiz frame al
            ret, clean_frame = cap.read()
            if FLIP_CAMERA:
                clean_frame = cv2.flip(clean_frame, 1)
            
            # Kaydet
            os.makedirs("screenshots", exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            screenshot_path = f"screenshots/capture_{timestamp}.jpg"
            cv2.imwrite(screenshot_path, clean_frame)
            
            print(f"\n📸 Screenshot saved: {screenshot_path}")
            screenshot_taken = True
            
            # Mesaj göster
            h, w = frame.shape[:2]
            cv2.putText(frame, "CAPTURED! Starting puzzle...", 
                       (w//2 - 250, h//2),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
            cv2.imshow("Hand Gesture Capture", frame)
            cv2.waitKey(2000)
            
            break
        
        # Talimatları çiz
        detector.draw_instructions(frame)
        
        # FPS göster
        cv2.putText(frame, f"FPS: {cap.get(cv2.CAP_PROP_FPS):.0f}", 
                   (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Göster
        cv2.imshow("Hand Gesture Capture", frame)
        
        # Klavye kontrolleri
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == 27:
            print("\n👋 Exiting...")
            break
        elif key == ord('r'):
            detector.reset_corners()
            print("🔄 Corners reset!")
    
    cap.release()
    cv2.destroyAllWindows()
    
    return screenshot_path


def choose_difficulty():
    """Zorluk seçimi"""
    print("\n" + "=" * 60)
    print("🧩 SELECT DIFFICULTY")
    print("=" * 60)
    print("\n1. Easy (3x3) - 9 pieces")
    print("2. Medium (4x4) - 16 pieces")
    print("3. Hard (5x5) - 25 pieces")
    print("4. Expert (6x6) - 36 pieces")
    print("5. Insane (8x8) - 64 pieces")
    print("6. Custom (Your choice)")
    
    choice = input("\nSelect (1-6) [default: 1]: ").strip() or "1"
    
    difficulties = {
        "1": (3, 3),
        "2": (4, 4),
        "3": (5, 5),
        "4": (6, 6),
        "5": (8, 8),
    }
    
    if choice == "6":
        print("\nCustom difficulty:")
        try:
            rows = int(input("  Rows (2-10): ") or 3)
            cols = int(input("  Cols (2-10): ") or 3)
            rows = max(2, min(10, rows))
            cols = max(2, min(10, cols))
            difficulty = (rows, cols)
        except:
            print("Invalid input, using 3x3")
            difficulty = (3, 3)
    else:
        difficulty = difficulties.get(choice, (3, 3))
    
    pieces = difficulty[0] * difficulty[1]
    print(f"\n✅ Selected: {difficulty[0]}x{difficulty[1]} ({pieces} pieces)")
    
    return difficulty


def play_puzzle_with_hand(screenshot_path, difficulty):
    """El hareketi ile puzzle oyna"""
    print("\n" + "=" * 60)
    print("🎮 PHASE 2: Play Puzzle with Hand Gestures")
    print("=" * 60)
    print(f"\n🧩 Starting {difficulty[0]}x{difficulty[1]} puzzle...")
    print("\nHAND CONTROLS:")
    print("✋ Point finger → Hover over piece")
    print("✊ Close hand (fist) → Grab piece")
    print("👉 Move closed hand → Drag piece")
    print("✋ Open hand → Release piece")
    print("\nKEYBOARD:")
    print("R → Reset puzzle")
    print("Q/ESC → Quit game\n")
    
    time.sleep(2)
    
    # Kamerayı aç
    cap = cv2.VideoCapture(CAMERA_ID)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    if not cap.isOpened():
        print("❌ Cannot open camera!")
        return
    
    print("✅ Camera ready! Starting game...\n")
    
    # Puzzle oyununu başlat
    game = HandGesturePuzzle(screenshot_path, difficulty)
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Ayna efekti
        frame = cv2.flip(frame, 1)
        
        # Oyunu işle
        frame = game.process_frame(frame)
        
        # Göster
        cv2.imshow("Hand Gesture Puzzle", frame)
        
        # Klavye kontrolleri
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == 27:
            print("\n👋 Quitting game...")
            break
        elif key == ord('r'):
            game.reset()
            print("🔄 Puzzle reset!")
    
    cap.release()
    cv2.destroyAllWindows()
    
    if game.completed:
        elapsed = time.time() - game.start_time
        print(f"\n🎉 CONGRATULATIONS!")
        print(f"✅ Puzzle completed in {elapsed:.2f} seconds!")
        print(f"🧩 Difficulty: {difficulty[0]}x{difficulty[1]} ({difficulty[0]*difficulty[1]} pieces)")


def main():
    """Ana program"""
    try:
        # Adım 1: Ekran görüntüsü al
        screenshot_path = capture_screenshot_with_hand()
        
        if not screenshot_path:
            print("\n❌ No screenshot taken, exiting...")
            return
        
        # Adım 2: Zorluk seç
        difficulty = choose_difficulty()
        
        # Adım 3: Puzzle oyna
        play_puzzle_with_hand(screenshot_path, difficulty)
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("Thanks for playing! 🎮")
    print("=" * 60)


if __name__ == "__main__":
    main()