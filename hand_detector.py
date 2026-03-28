# hand_detector.py
"""
MediaPipe ile El Tespiti ve Kare Şekli Algılama
"""

import cv2
import mediapipe as mp
import numpy as np
import time
from config import *


class HandDetector:
    """El tespiti ve kare şekli çizme algılama"""
    
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,  # Tek el yeterli
            min_detection_confidence=MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=MIN_TRACKING_CONFIDENCE
        )
        
        # Kare algılama için değişkenler
        self.corners = [None, None, None, None]  # [top-left, top-right, bottom-right, bottom-left]
        self.corner_times = [0, 0, 0, 0]
        self.square_complete_time = None
        
        # Çizim için trail
        self.finger_trail = []
        self.max_trail_length = 50
    
    def find_hands(self, frame):
        """Frame'de el bul ve landmark'ları döndür"""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)
        
        hand_landmarks = None
        if results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks[0]
            
            # El çiz
            self.mp_draw.draw_landmarks(
                frame, 
                hand_landmarks, 
                self.mp_hands.HAND_CONNECTIONS,
                self.mp_draw.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=3),
                self.mp_draw.DrawingSpec(color=(255, 255, 255), thickness=2)
            )
        
        return frame, hand_landmarks
    
    def get_finger_tip(self, hand_landmarks, frame_shape):
        """İşaret parmağı ucunun koordinatlarını al (landmark 8)"""
        if hand_landmarks is None:
            return None
        
        h, w, _ = frame_shape
        tip = hand_landmarks.landmark[8]  # İşaret parmağı ucu
        x, y = int(tip.x * w), int(tip.y * h)
        return (x, y)
    
    def update_trail(self, finger_pos):
        """Parmak izini güncelle"""
        if finger_pos:
            self.finger_trail.append(finger_pos)
            if len(self.finger_trail) > self.max_trail_length:
                self.finger_trail.pop(0)
    
    def draw_trail(self, frame):
        """Parmak izini çiz"""
        if len(self.finger_trail) > 1:
            for i in range(1, len(self.finger_trail)):
                thickness = int(1 + (i / len(self.finger_trail)) * 3)
                cv2.line(frame, self.finger_trail[i-1], self.finger_trail[i], 
                        (0, 255, 255), thickness)
    
    def check_corner(self, finger_pos, corner_index):
        """Parmak belirli bir köşeye yakın mı kontrol et"""
        if finger_pos is None:
            return False
        
        # Köşe pozisyonları (frame boyutuna göre ayarlanacak)
        h, w = 720, 1280  # Config'den alınabilir
        corners_pos = [
            (w // 4, h // 4),           # Top-left
            (3 * w // 4, h // 4),       # Top-right
            (3 * w // 4, 3 * h // 4),   # Bottom-right
            (w // 4, 3 * h // 4),       # Bottom-left
        ]
        
        target_pos = corners_pos[corner_index]
        distance = np.sqrt((finger_pos[0] - target_pos[0])**2 + 
                          (finger_pos[1] - target_pos[1])**2)
        
        return distance < CORNER_THRESHOLD
    
    def update_corners(self, frame, finger_pos):
        """Köşeleri güncelle ve durumu kontrol et"""
        h, w = frame.shape[:2]
        
        # Köşe pozisyonları
        corners_pos = [
            (w // 4, h // 4),
            (3 * w // 4, h // 4),
            (3 * w // 4, 3 * h // 4),
            (w // 4, 3 * h // 4),
        ]
        
        current_time = time.time()
        
        # Her köşeyi kontrol et
        for i, corner_pos in enumerate(corners_pos):
            # Köşe rehberi çiz
            color = (0, 255, 0) if self.corners[i] else (100, 100, 100)
            cv2.circle(frame, corner_pos, 30, color, 3)
            cv2.circle(frame, corner_pos, 5, color, -1)
            
            # Numara yaz
            cv2.putText(frame, str(i+1), (corner_pos[0]-10, corner_pos[1]-40),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            
            # Parmak köşeye yakınsa
            if finger_pos and self.check_corner(finger_pos, i):
                if self.corners[i] is None:
                    self.corners[i] = corner_pos
                    self.corner_times[i] = current_time
                    # Yeşil patlama efekti
                    cv2.circle(frame, corner_pos, 50, (0, 255, 0), 5)
        
        # Kare çizgilerini çiz
        completed_corners = [c for c in self.corners if c is not None]
        if len(completed_corners) >= 2:
            for i in range(len(completed_corners)):
                cv2.line(frame, completed_corners[i], 
                        completed_corners[(i+1) % len(completed_corners)],
                        (0, 200, 255), 3)
        
        # Tüm köşeler tamamlandı mı?
        if all(self.corners) and self.square_complete_time is None:
            self.square_complete_time = current_time
            return True
        
        # Bekleme süresi doldu mu?
        if self.square_complete_time:
            elapsed = current_time - self.square_complete_time
            remaining = HOLD_TIME - elapsed
            
            # Geri sayım göster
            if remaining > 0:
                text = f"Capturing in {remaining:.1f}s..."
                cv2.putText(frame, text, (w//2 - 150, 50),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 3)
                
                # İlerleme çubuğu
                bar_width = 300
                bar_height = 20
                bar_x = (w - bar_width) // 2
                bar_y = 80
                progress = 1 - (remaining / HOLD_TIME)
                
                cv2.rectangle(frame, (bar_x, bar_y), 
                             (bar_x + bar_width, bar_y + bar_height), 
                             (100, 100, 100), -1)
                cv2.rectangle(frame, (bar_x, bar_y), 
                             (bar_x + int(bar_width * progress), bar_y + bar_height), 
                             (0, 255, 0), -1)
                
                return False
            else:
                return True  # Ekran görüntüsü al!
        
        return False
    
    def reset_corners(self):
        """Köşeleri sıfırla"""
        self.corners = [None, None, None, None]
        self.corner_times = [0, 0, 0, 0]
        self.square_complete_time = None
        self.finger_trail = []
    
    def draw_instructions(self, frame):
        """Kullanım talimatları"""
        h, w = frame.shape[:2]
        instructions = [
            "1. Hold index finger at corner 1",
            "2. Move to corners 2, 3, 4 in order",
            "3. Complete the square to capture!",
            "Press 'Q' to quit | 'R' to reset"
        ]
        
        y_offset = h - 120
        for i, text in enumerate(instructions):
            cv2.putText(frame, text, (20, y_offset + i*25),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)