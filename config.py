# config.py
"""
Oyun Ayarları
"""

# === KAMERA AYARLARI ===
CAMERA_ID = 0  # 0 = varsayılan kamera, 1 = harici kamera
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720
FLIP_CAMERA = True  # Ayna modu

# === EL TESPİTİ AYARLARI ===
MIN_DETECTION_CONFIDENCE = 0.7  # El bulma eşiği (0.0 - 1.0)
MIN_TRACKING_CONFIDENCE = 0.5   # El takip eşiği

# === KARE ÇİZME AYARLARI ===
SQUARE_MIN_SIZE = 200  # Minimum kare boyutu (piksel)
SQUARE_MAX_SIZE = 500  # Maximum kare boyutu
CORNER_THRESHOLD = 50  # Köşe yakınlık eşiği (piksel)
HOLD_TIME = 1.5        # Kare tamamlandıktan sonra bekleme süresi (saniye)

# === PUZZLE AYARLARI ===
DEFAULT_DIFFICULTY = "3x3"  # "3x3", "4x4", "5x5"
DIFFICULTIES = {
    "3x3": (3, 3),   # (satır, sütun)
    "4x4": (4, 4),
    "5x5": (5, 5),
}
PUZZLE_PADDING = 5   # Parçalar arası boşluk (piksel)
SHUFFLE_MOVES = 100  # Karıştırma sayısı

# === OYUN AYARLARI ===
TIMER_ENABLED = True
SHOW_PREVIEW = True  # Orijinal görseli küçük göster
SNAP_THRESHOLD = 30  # Parçaların yerine oturma hassasiyeti (piksel)

# === GÖRSEL AYARLAR ===
WINDOW_TITLE = "🧩 Hand Gesture Puzzle Game"
FPS = 30
BG_COLOR = (30, 30, 40)       # Koyu mavi-gri
TEXT_COLOR = (255, 255, 255)  # Beyaz
ACCENT_COLOR = (0, 200, 100)  # Yeşil
ERROR_COLOR = (220, 50, 50)   # Kırmızı

# === SES AYARLARI ===
SOUND_ENABLED = True
SOUND_VOLUME = 0.7  # 0.0 - 1.0