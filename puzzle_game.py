# puzzle_game.py
"""
Pygame ile Puzzle Oyunu
"""

import pygame
import random
import time
from PIL import Image
import numpy as np
from config import *


class PuzzlePiece:
    """Puzzle parçası"""
    
    def __init__(self, image, correct_pos, current_pos, index):
        self.image = image
        self.correct_pos = correct_pos  # (row, col)
        self.current_pos = current_pos
        self.index = index
        self.rect = image.get_rect(topleft=current_pos)
        self.dragging = False
        self.offset = (0, 0)
    
    def is_correct(self):
        """Doğru yerde mi?"""
        dx = abs(self.rect.x - self.correct_pos[0])
        dy = abs(self.rect.y - self.correct_pos[1])
        return dx < SNAP_THRESHOLD and dy < SNAP_THRESHOLD
    
    def snap_to_grid(self):
        """Doğru yere yapış"""
        self.rect.topleft = self.correct_pos


class PuzzleGame:
    """Ana puzzle oyunu"""
    
    def __init__(self, screenshot_path, difficulty=DEFAULT_DIFFICULTY):
        pygame.init()
        
        # Ekran ayarları
        self.screen = pygame.display.set_mode((1200, 800))
        pygame.display.set_caption(WINDOW_TITLE)
        self.clock = pygame.time.Clock()
        
        # Oyun durumu
        self.running = True
        self.completed = False
        self.start_time = time.time()
        
        # Puzzle ayarları
        self.difficulty = difficulty
        self.rows, self.cols = DIFFICULTIES[difficulty]
        
        # Görseli yükle ve puzzle oluştur
        self._load_image(screenshot_path)
        self._create_puzzle()
        
        # Font
        self.font_large = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 28)
        
        # Sesler (opsiyonel)
        self.sounds_enabled = SOUND_ENABLED
        try:
            pygame.mixer.init()
            # self.sound_snap = pygame.mixer.Sound("assets/sounds/snap.mp3")
        except:
            self.sounds_enabled = False
    
    def _load_image(self, path):
        """Görseli yükle ve boyutlandır"""
        # PIL ile yükle
        pil_img = Image.open(path)
        
        # Puzzle için uygun boyut (sol taraf)
        puzzle_area_width = 750
        puzzle_area_height = 750
        
        # En-boy oranını koru
        img_ratio = pil_img.width / pil_img.height
        if img_ratio > 1:  # Yatay
            new_w = puzzle_area_width
            new_h = int(new_w / img_ratio)
        else:  # Dikey
            new_h = puzzle_area_height
            new_w = int(new_h * img_ratio)
        
        pil_img = pil_img.resize((new_w, new_h), Image.LANCZOS)
        
        # Pygame surface'e çevir
        img_array = np.array(pil_img)
        self.original_image = pygame.surfarray.make_surface(
            np.transpose(img_array, (1, 0, 2))
        )
        
        self.img_width = new_w
        self.img_height = new_h
        
        # Puzzle başlangıç pozisyonu (ortada)
        self.puzzle_x = 50
        self.puzzle_y = (800 - self.img_height) // 2
    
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
                
                piece_surf = self.original_image.subsurface(
                    pygame.Rect(x, y, piece_width, piece_height)
                ).copy()
                
                # Doğru pozisyon
                correct_x = self.puzzle_x + x
                correct_y = self.puzzle_y + y
                
                # Şimdilik aynı yerde başlat
                piece = PuzzlePiece(
                    piece_surf,
                    (correct_x, correct_y),
                    (correct_x, correct_y),
                    row * self.cols + col
                )
                self.pieces.append(piece)
        
        # Karıştır
        self._shuffle_pieces()
    
    def _shuffle_pieces(self):
        """Parçaları karıştır"""
        # Sağ tarafta rastgele dağıt
        random.seed(time.time())
        
        scatter_x_start = 820
        scatter_x_end = 1150
        scatter_y_start = 50
        scatter_y_end = 750
        
        for piece in self.pieces:
            piece.rect.x = random.randint(scatter_x_start, scatter_x_end - piece.rect.width)
            piece.rect.y = random.randint(scatter_y_start, scatter_y_end - piece.rect.height)
    
    def _check_completion(self):
        """Puzzle tamamlandı mı?"""
        return all(piece.is_correct() for piece in self.pieces)
    
    def _handle_events(self):
        """Olayları işle"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Sol tık
                    # Ters sırada kontrol et (üstteki parça önce)
                    for piece in reversed(self.pieces):
                        if piece.rect.collidepoint(event.pos):
                            piece.dragging = True
                            piece.offset = (
                                piece.rect.x - event.pos[0],
                                piece.rect.y - event.pos[1]
                            )
                            # En üste getir
                            self.pieces.remove(piece)
                            self.pieces.append(piece)
                            break
            
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    for piece in self.pieces:
                        if piece.dragging:
                            piece.dragging = False
                            
                            # Doğru yere yakınsa yapıştır
                            if piece.is_correct():
                                piece.snap_to_grid()
                                # if self.sounds_enabled:
                                #     self.sound_snap.play()
            
            elif event.type == pygame.MOUSEMOTION:
                for piece in self.pieces:
                    if piece.dragging:
                        piece.rect.x = event.pos[0] + piece.offset[0]
                        piece.rect.y = event.pos[1] + piece.offset[1]
            
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_r:
                    self._shuffle_pieces()
                    self.completed = False
                    self.start_time = time.time()
    
    def _draw(self):
        """Çiz"""
        self.screen.fill(BG_COLOR)
        
        # Puzzle alanı arka planı
        pygame.draw.rect(self.screen, (50, 50, 60),
                        (self.puzzle_x - 10, self.puzzle_y - 10,
                         self.img_width + 20, self.img_height + 20), 2)
        
        # Parçaları çiz
        for piece in self.pieces:
            self.screen.blit(piece.image, piece.rect)
            
            # Kenarlık
            if not piece.is_correct():
                pygame.draw.rect(self.screen, (100, 100, 100), piece.rect, 1)
            else:
                pygame.draw.rect(self.screen, (0, 255, 0), piece.rect, 2)
        
        # Sağ panel - bilgi
        self._draw_info_panel()
        
        # Tamamlandı mı?
        if not self.completed and self._check_completion():
            self.completed = True
            elapsed = time.time() - self.start_time
            print(f"🎉 Puzzle completed in {elapsed:.2f} seconds!")
        
        if self.completed:
            self._draw_completion_screen()
        
        pygame.display.flip()
    
    def _draw_info_panel(self):
        """Bilgi paneli"""
        panel_x = 820
        
        # Başlık
        title = self.font_large.render("Puzzle Game", True, TEXT_COLOR)
        self.screen.blit(title, (panel_x, 20))
        
        # Zorluk
        diff_text = self.font_small.render(f"Difficulty: {self.difficulty}", True, (200, 200, 200))
        self.screen.blit(diff_text, (panel_x, 80))
        
        # Zamanlayıcı
        if TIMER_ENABLED and not self.completed:
            elapsed = time.time() - self.start_time
            timer_text = self.font_small.render(f"Time: {elapsed:.1f}s", True, ACCENT_COLOR)
            self.screen.blit(timer_text, (panel_x, 120))
        
        # İlerleme
        correct_count = sum(1 for p in self.pieces if p.is_correct())
        total_count = len(self.pieces)
        progress_text = self.font_small.render(
            f"Progress: {correct_count}/{total_count}", True, TEXT_COLOR
        )
        self.screen.blit(progress_text, (panel_x, 160))
        
        # İlerleme çubuğu
        bar_width = 300
        bar_height = 25
        bar_x = panel_x
        bar_y = 200
        progress_ratio = correct_count / total_count
        
        pygame.draw.rect(self.screen, (70, 70, 80),
                        (bar_x, bar_y, bar_width, bar_height))
        pygame.draw.rect(self.screen, ACCENT_COLOR,
                        (bar_x, bar_y, int(bar_width * progress_ratio), bar_height))
        pygame.draw.rect(self.screen, (150, 150, 150),
                        (bar_x, bar_y, bar_width, bar_height), 2)
        
        # Talimatlar
        instructions = [
            "Click & drag pieces",
            "Place them correctly",
            "",
            "R - Reshuffle",
            "ESC - Quit"
        ]
        
        y_start = 300
        for i, line in enumerate(instructions):
            text = self.font_small.render(line, True, (180, 180, 180))
            self.screen.blit(text, (panel_x, y_start + i * 30))
    
    def _draw_completion_screen(self):
        """Tamamlanma ekranı"""
        # Overlay
        overlay = pygame.Surface((1200, 800))
        overlay.set_alpha(180)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))
        
        # Mesaj
        elapsed = time.time() - self.start_time
        
        texts = [
            ("🎉 PUZZLE COMPLETED! 🎉", self.font_large, (100, 300)),
            (f"Time: {elapsed:.2f} seconds", self.font_small, (150, 370)),
            (f"Difficulty: {self.difficulty}", self.font_small, (150, 410)),
            ("Press R to play again", self.font_small, (150, 470)),
            ("Press ESC to quit", self.font_small, (150, 510)),
        ]
        
        for text, font, pos in texts:
            rendered = font.render(text, True, (255, 255, 100))
            # Ortalanmış x pozisyonu
            text_rect = rendered.get_rect(center=(600, pos[1]))
            self.screen.blit(rendered, text_rect)
    
    def run(self):
        """Ana oyun döngüsü"""
        while self.running:
            self._handle_events()
            self._draw()
            self.clock.tick(FPS)
        
        pygame.quit()