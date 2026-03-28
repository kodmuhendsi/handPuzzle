
# camera_capture.py
"""Kamera kontrolü ve ekran görüntüsü alma"""

import cv2
import numpy as np
from datetime import datetime
import os


class CameraCapture:
    """Kamera yönetimi sınıfı"""
    
    def __init__(self, camera_id=0, width=640, height=480):
        self.cap = cv2.VideoCapture(camera_id)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        
        self.is_open = self.cap.isOpened()
        
        if not self.is_open:
            raise Exception("Kamera açılamadı!")
        
        print(f"✅ Kamera açıldı: {width}x{height}")
    
    def read_frame(self):
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.flip(frame, 1)
        return ret, frame
    
    def capture_screenshot(self, frame, save_dir="screenshots"):
        os.makedirs(save_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"puzzle_{timestamp}.png"
        filepath = os.path.join(save_dir, filename)
        
        cv2.imwrite(filepath, frame)
        print(f"📸 Ekran görüntüsü: {filepath}")
        
        return filepath
    
    def release(self):
        if self.cap:
            self.cap.release()
        print("📴 Kamera kapatıldı")


class CaptureEffect:
    """Ekran görüntüsü alma efekti"""
    
    @staticmethod
    def flash_effect(frame, intensity=0.8):
        overlay = np.ones_like(frame) * 255
        return cv2.addWeighted(frame, 1 - intensity, overlay, intensity, 0)
