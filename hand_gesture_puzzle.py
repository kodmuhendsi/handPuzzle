# hand_gesture_puzzle.py
"""
El Hareketi ile Puzzle Oyunu (Kamera Overlay)
Mouse yerine el hareketleri ile puzzle çözme
"""

import cv2
import numpy as np
import mediapipe as mp
import time
from datetime import datetime
import os
from config import *


class HandGesturePuzzle:
    """El hareketi ile puzzle oyunu"""
    
    def __init__(self, screenshot_path, difficulty=(3, 3)):
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        
        # Oyun durumu
        self.running = True
        self.completed = False
        self.start_time = time.time()
        
        # Zorluk ayarı
        self.rows, self.cols = difficulty
        self.total_pieces = self.rows * self.cols
        
        # Görseli yükle
        self._load_image(screenshot_path)
        
        # Puzzle oluştur
        self._create_puzzle()
        
        # El kontrolü için
        self.selected_piece = None
        self.hand_closed = False
        self.prev_hand_closed = False
        self.finger_pos = None
        
        # FPS
        self.fps_time = time.time()
        self.fps = 0
    
    def _load_image(self, path):
        """Görseli yükle"""
        self.original = cv2.imread(path)
        
        # Puzzle alanı boyutu (sol taraf)
        puzzle_width = 600
        puzzle_height = 600
        
        # Orijinal en-boy oranını koru
        h, w = self.original.shape[:2]
        ratio = min(puzzle_width / w, puzzle_height / h)
        new_w = int(w * ratio)
        new_h = int(h * ratio)
        
        self.original = cv2.resize(self.original, (new_w, new_h))
        self.img_width = new_w
        self.img_height = new_h
        
        # Puzzle başlangıç pozisyonu
        self.puzzle_x = 50
        self.puzzle_y = 100
    
    def _create_puzzle(self):
        """Puzzle parçalarını oluştur"""
        self.pieces = []
        
        piece_width = self.img_width // self.cols
        piece_height = self.img_height // self.rows
        
        # Her parça için
        for row in range(self.rows):
            for col in range(self.cols):
                # Parçayı kes
                x = col * piece_width
                y = row * piece_height
                
                piece = self.original[y:y+piece_height, x:x+piece_width].copy()
                
                # Doğru pozisyon
                correct_x = self.puzzle_x + x
                correct_y = self.puzzle_y + y
                
                piece_info = {
                    'image': piece,
                    'correct_pos': (correct_x, correct_y),
                    'current_pos': [correct_x, correct_y],  # Liste (değiştirilebilir)
                    'width': piece_width,
                    'height': piece_height,
                    'index': row * self.cols + col,
                    'is_correct': False
                }
                
                self.pieces.append(piece_info)
        
        # Karıştır
        self._shuffle_pieces()
    
    def _shuffle_pieces(self):
        """Parçaları karıştır (sağ tarafa rastgele dağıt)"""
        import random
        random.seed(time.time())
        
        scatter_x_start = 700
        scatter_x_end = 1200
        scatter_y_start = 50
        scatter_y_end = 650
        
        for piece in self.pieces:
            piece['current_pos'][0] = random.randint(
                scatter_x_start, 
                scatter_x_end - piece['width']
            )
            piece['current_pos'][1] = random.randint(
                scatter_y_start, 
                scatter_y_end - piece['height']
            )
            piece['is_correct'] = False
    
    def _get_finger_tip(self, hand_landmarks, frame_shape):
        """İşaret parmağı ucunun koordinatlarını al"""
        h, w = frame_shape[:2]
        tip = hand_landmarks.landmark[8]  # İşaret parmağı
        x, y = int(tip.x * w), int(tip.y * h)
        return (x, y)
    
    def _is_hand_closed(self, hand_landmarks):
        """El kapalı mı? (Tutma hareketi)"""
        # İşaret parmağı ucu (8) ile orta boğumu (6) karşılaştır
        tip = hand_landmarks.landmark[8]
        pip = hand_landmarks.landmark[6]
        
        # Dikey mesafe - eğer uç aşağıdaysa el kapalı
        return tip.y > pip.y + 0.02
    
    def _check_piece_collision(self, x, y):
        """Parmak hangi parçanın üzerinde?"""
        # Ters sırada kontrol et (üstteki parça önce)
        for piece in reversed(self.pieces):
            px, py = piece['current_pos']
            pw, ph = piece['width'], piece['height']
            
            if px <= x <= px + pw and py <= y <= py + ph:
                return piece
        return None
    
    def _snap_to_grid(self, piece):
        """Doğru yere yakınsa yapıştır"""
        current_x, current_y = piece['current_pos']
        correct_x, correct_y = piece['correct_pos']
        
        dx = abs(current_x - correct_x)
        dy = abs(current_y - correct_y)
        
        if dx < 30 and dy < 30:  # Snap eşiği
            piece['current_pos'][0] = correct_x
            piece['current_pos'][1] = correct_y
            piece['is_correct'] = True
            return True
        return False
    
    def _check_completion(self):
        """Tamamlandı mı?"""
        return all(piece['is_correct'] for piece in self.pieces)
    
    def _draw_puzzle(self, frame):
        """Puzzle'ı çiz"""
        # Puzzle alanı arka planı
        cv2.rectangle(frame, 
                     (self.puzzle_x - 5, self.puzzle_y - 5),
                     (self.puzzle_x + self.img_width + 5, 
                      self.puzzle_y + self.img_height + 5),
                     (70, 70, 80), 2)
        
        # Parçaları çiz
        for piece in self.pieces:
            x, y = piece['current_pos']
            img = piece['image']
            h, w = img.shape[:2]
            
            # Parçayı yerleştir
            if y >= 0 and y + h < frame.shape[0] and x >= 0 and x + w < frame.shape[1]:
                frame[y:y+h, x:x+w] = img
                
                # Kenarlık
                if piece['is_correct']:
                    color = (0, 255, 0)  # Yeşil
                    thickness = 2
                elif piece is self.selected_piece:
                    color = (255, 255, 0)  # Sarı (seçili)
                    thickness = 3
                else:
                    color = (150, 150, 150)  # Gri
                    thickness = 1
                
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, thickness)
    
    def _draw_info(self, frame):
        """Bilgi paneli"""
        h, w = frame.shape[:2]
        
        # Başlık
        cv2.putText(frame, "Hand Gesture Puzzle", (w//2 - 150, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        
        # Zorluk
        cv2.putText(frame, f"Difficulty: {self.rows}x{self.cols}", (20, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
        
        # Süre
        if not self.completed:
            elapsed = time.time() - self.start_time
            cv2.putText(frame, f"Time: {elapsed:.1f}s", (20, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 1)
        
        # İlerleme
        correct_count = sum(1 for p in self.pieces if p['is_correct'])
        progress_text = f"Progress: {correct_count}/{self.total_pieces}"
        cv2.putText(frame, progress_text, (w - 250, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # İlerleme çubuğu
        bar_width = 200
        bar_height = 20
        bar_x = w - 250
        bar_y = 50
        progress_ratio = correct_count / self.total_pieces
        
        cv2.rectangle(frame, (bar_x, bar_y), 
                     (bar_x + bar_width, bar_y + bar_height), 
                     (70, 70, 80), -1)
        cv2.rectangle(frame, (bar_x, bar_y), 
                     (bar_x + int(bar_width * progress_ratio), bar_y + bar_height), 
                     (0, 255, 0), -1)
        cv2.rectangle(frame, (bar_x, bar_y), 
                     (bar_x + bar_width, bar_y + bar_height), 
                     (150, 150, 150), 2)
        
        # FPS
        cv2.putText(frame, f"FPS: {self.fps:.0f}", (w - 100, h - 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        # Talimatlar
        instructions = [
            "Point finger to select piece",
            "Close hand (fist) to grab",
            "Move hand to drag piece",
            "Open hand to release",
            "",
            "Press 'R' to reset | 'Q' to quit"
        ]
        
        y_start = h - 180
        for i, line in enumerate(instructions):
            cv2.putText(frame, line, (20, y_start + i * 25),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 180), 1)
    
    def _draw_completion(self, frame):
        """Tamamlanma mesajı"""
        h, w = frame.shape[:2]
        
        # Yarı saydam overlay
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, h), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
        
        # Mesajlar
        elapsed = time.time() - self.start_time
        
        cv2.putText(frame, "PUZZLE COMPLETED!", (w//2 - 200, h//2 - 50),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 3)
        
        cv2.putText(frame, f"Time: {elapsed:.2f} seconds", (w//2 - 150, h//2 + 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)
        
        cv2.putText(frame, f"Difficulty: {self.rows}x{self.cols}", (w//2 - 120, h//2 + 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 200), 2)
        
        cv2.putText(frame, "Press 'R' to play again | 'Q' to quit", (w//2 - 220, h//2 + 120),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (180, 180, 180), 1)
    
    def process_frame(self, frame):
        """Her frame'i işle"""
        # FPS hesapla
        current_time = time.time()
        self.fps = 1.0 / (current_time - self.fps_time) if (current_time - self.fps_time) > 0 else 0
        self.fps_time = current_time
        
        # El tespit et
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)
        
        # Puzzle'ı çiz
        self._draw_puzzle(frame)
        
        # El varsa
        if results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks[0]
            
            # El çiz
            self.mp_draw.draw_landmarks(
                frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS,
                self.mp_draw.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=3),
                self.mp_draw.DrawingSpec(color=(255, 255, 255), thickness=2)
            )
            
            # Parmak pozisyonu
            self.finger_pos = self._get_finger_tip(hand_landmarks, frame.shape)
            
            # El kapalı mı?
            self.hand_closed = self._is_hand_closed(hand_landmarks)
            
            # Parmak imleci çiz
            if self.finger_pos:
                cv2.circle(frame, self.finger_pos, 15, (255, 0, 255), -1)
                cv2.circle(frame, self.finger_pos, 20, (255, 255, 255), 2)
                
                # El durumu göster
                status = "GRABBING" if self.hand_closed else "POINTING"
                color = (0, 255, 255) if self.hand_closed else (255, 255, 255)
                cv2.putText(frame, status, 
                           (self.finger_pos[0] - 50, self.finger_pos[1] - 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            # El kontrolü
            if not self.completed:
                # El kapandı (yeni tutma)
                if self.hand_closed and not self.prev_hand_closed:
                    piece = self._check_piece_collision(*self.finger_pos)
                    if piece and not piece['is_correct']:
                        self.selected_piece = piece
                        # Parçayı en üste getir
                        # Parçayı en üste getir (numpy problemi olmadan)
                        for i, p in enumerate(self.pieces):
                            if p is piece:   # identity check (== değil!)
                                self.pieces.pop(i)
                                self.pieces.append(piece)
                                break
                
                # El hala kapalı (sürükleme)
                elif self.hand_closed and self.selected_piece:
                    if self.finger_pos:
                        # Parçayı parmağın merkezinde tut
                        self.selected_piece['current_pos'][0] = self.finger_pos[0] - self.selected_piece['width'] // 2
                        self.selected_piece['current_pos'][1] = self.finger_pos[1] - self.selected_piece['height'] // 2
                
                # El açıldı (bırakma)
                elif not self.hand_closed and self.prev_hand_closed:
                    if self.selected_piece:
                        # Doğru yere yakınsa yapıştır
                        self._snap_to_grid(self.selected_piece)
                        self.selected_piece = None
                
                self.prev_hand_closed = self.hand_closed
                
                # Tamamlanma kontrolü
                if self._check_completion():
                    self.completed = True
                    print(f"\n🎉 Puzzle completed in {time.time() - self.start_time:.2f} seconds!")
        
        # Bilgi paneli
        self._draw_info(frame)
        
        # Tamamlandıysa
        if self.completed:
            self._draw_completion(frame)
        
        return frame
    
    def reset(self):
        """Oyunu sıfırla"""
        self._shuffle_pieces()
        self.completed = False
        self.start_time = time.time()
        self.selected_piece = None


def main():
    """Ana fonksiyon - El hareketi puzzle testi"""
    print("=" * 60)
    print("🎮 HAND GESTURE PUZZLE GAME")
    print("=" * 60)
    
    # Test için mevcut bir screenshot kullan veya yeni al
    screenshot_path = input("\nScreenshot path (or press Enter to capture new): ").strip()
    
    if not screenshot_path or not os.path.exists(screenshot_path):
        print("\n📸 Capturing new screenshot...")
        cap = cv2.VideoCapture(0)
        ret, frame = cap.read()
        if ret:
            os.makedirs("screenshots", exist_ok=True)
            screenshot_path = f"screenshots/test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            cv2.imwrite(screenshot_path, frame)
            print(f"✅ Saved: {screenshot_path}")
        cap.release()
    
    # Zorluk seçimi
    print("\nSelect difficulty:")
    print("1. Easy (3x3)")
    print("2. Medium (4x4)")
    print("3. Hard (5x5)")
    print("4. Expert (6x6)")
    print("5. Custom")
    
    choice = input("Choice (1-5): ").strip() or "1"
    
    difficulties = {
        "1": (3, 3),
        "2": (4, 4),
        "3": (5, 5),
        "4": (6, 6),
    }
    
    if choice == "5":
        rows = int(input("Rows: ") or 3)
        cols = int(input("Cols: ") or 3)
        difficulty = (rows, cols)
    else:
        difficulty = difficulties.get(choice, (3, 3))
    
    print(f"\n🧩 Starting {difficulty[0]}x{difficulty[1]} puzzle...")
    print("\nCONTROLS:")
    print("- Point finger to hover over pieces")
    print("- Close hand (make fist) to grab piece")
    print("- Move hand while closed to drag")
    print("- Open hand to release piece")
    print("- Press 'R' to reset | 'Q' to quit\n")
    
    # Kamerayı aç
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    if not cap.isOpened():
        print("❌ Cannot open camera!")
        return
    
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
            break
        elif key == ord('r'):
            game.reset()
            print("🔄 Puzzle reset!")
    
    cap.release()
    cv2.destroyAllWindows()
    
    print("\n✅ Game finished!")
    print("=" * 60)


if __name__ == "__main__":
    main()