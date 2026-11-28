import pygame
from constants import *
from player import Player
from pygame.locals import *
from webcam import Webcam
from enemy import Enemy
from events import *
from background import Background
import globals
import random

import cv2
import mediapipe as mp
import math
from time import monotonic_ns

class Game:
    def __init__(self, camera_index=0):
        pygame.init()
        self.screen = pygame.display.set_mode([SCREEN_WIDTH, SCREEN_HEIGHT])
        self.clock = pygame.time.Clock()
        self.running = True
        self.started = False

        self.webcam = Webcam(camera_index)
        self.preview = None
        self.last_camera_ms = -1
        self.camera_status = "Abriendo cámara..."
        pygame.display.set_caption("Misiles")

        self.font = pygame.font.Font(None, 32)
        self.smaller_font = pygame.font.Font(None, 22)
        self.background = Background()

        self.initialize()

    def initialize(self):
        self.start_time = pygame.time.get_ticks()
        self.player = Player()
        self.movement = 0

        # Timers
        self.enemy_timer = 1000
        pygame.time.set_timer(ADD_ENEMY, self.enemy_timer)

        self.enemies = pygame.sprite.Group()

        self.lost = False
        self.score = 0

    def update(self, delta_time):
        events = pygame.event.get()

        for event in events:
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    self.running = False

        if self.lost or not self.started:
            for event in events:
                # Cuando perdimos o no hemos empezado, ENTER comienza el juego
                if event.type == KEYDOWN and event.key == K_RETURN:
                    self.initialize()
                    self.started = True
        else:
            # Aumentar la velocidad segun el tiempo qu ehemos durado
            globals.game_speed = 1 + ( (pygame.time.get_ticks() - self.start_time) / 1000) * .1
            self.score = self.score + (delta_time * globals.game_speed)

            for event in events:
                if event.type == ADD_ENEMY:
                    # Agregar 1 o 2 enemigos
                    num = random.randint(1 ,2)
                    for e in range(num):
                        enemy = Enemy()
                        self.enemies.add(enemy)

                    # Actualizar el timer que define cuando aparecera un nuevo enemigo
                    self.enemy_timer = 1000 - ((globals.game_speed - 1) * 100)
                    if self.enemy_timer < 50: self.enemy_timer = 50
                    pygame.time.set_timer(ADD_ENEMY, int(self.enemy_timer))

            keys = pygame.key.get_pressed()
            keyboard = int(keys[K_RIGHT]) - int(keys[K_LEFT])
            self.player.update(keyboard or self.movement, delta_time)
            self.enemies.update(delta_time)
            self.process_collisions()
            self.background.update(delta_time)

    def process_collisions(self):
        # Colisiones para este juego los hacemos con mascaras
        collide = pygame.sprite.spritecollide(self.player, self.enemies, False, pygame.sprite.collide_mask)
        if collide:
            self.lost = True

    def render(self):
        self.screen.fill((0 ,0 ,0))

        self.background.render(self.screen)

        if self.preview is not None:
            self.screen.blit(self.preview, (0, 0))
        elif self.camera_status:
            status = self.smaller_font.render(self.camera_status, True, "white", "black")
            self.screen.blit(status, (8, 8))

        self.screen.blit(self.player.surf, self.player.rect)

        for e in self.enemies:
            self.screen.blit(e.surf, e.rect)

        display_score = round(self.score /1000)
        text_score = self.font.render('Score: ' + str(display_score), True, (255 ,255 ,255))
        scoreTextRect = text_score.get_rect()
        scoreTextRect.bottom = SCREEN_HEIGHT -5
        scoreTextRect.left = 5
        self.screen.blit(text_score, scoreTextRect)

        if self.lost:
            game_over_text = self.font.render('GAME OVER :(', True, (255 ,255 ,255), (0 ,0 ,0))
            game_over_text_rect = game_over_text.get_rect()
            game_over_text_rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
            self.screen.blit(game_over_text, game_over_text_rect)

            retry_text = self.smaller_font.render('Presiona Enter para reintentar', True, (200 ,200 ,200), (0 ,0 ,0))
            retry_text_rect = retry_text.get_rect()
            retry_text_rect.center = (SCREEN_WIDTH // 2, (SCREEN_HEIGHT // 2) + 40)
            self.screen.blit(retry_text, retry_text_rect)

        if not self.started:
            game_over_text = self.font.render('Presiona Enter para comenzar', True, (255 ,255 ,255), (0 ,0 ,0))
            game_over_text_rect = game_over_text.get_rect()
            game_over_text_rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
            self.screen.blit(game_over_text, game_over_text_rect)

        pygame.display.flip()

    def loop(self):
        vision = mp.tasks.vision
        try:
            options = vision.FaceLandmarkerOptions(
                base_options=mp.tasks.BaseOptions(model_asset_buffer=FACE_MODEL.read_bytes()),
                running_mode=vision.RunningMode.VIDEO,
                num_faces=1,
            )
            with vision.FaceLandmarker.create_from_options(options) as landmarker:
                self.webcam.start()
                try:
                    while self.running:
                        delta_time = min(self.clock.tick(60), 100)
                        if not self.lost:
                            self.process_camera(landmarker)
                        self.update(delta_time)
                        self.render()
                finally:
                    self.webcam.stop()
        finally:
            pygame.quit()

    def process_camera(self, landmarker):
        sample = self.webcam.read()
        if sample is None:
            now_ms = monotonic_ns() // 1_000_000
            if self.webcam.finished.is_set():
                self.movement, self.preview = 0, None
                self.camera_status = "Cámara no disponible. Usa las flechas para jugar."
            elif self.last_camera_ms >= 0 and now_ms - self.last_camera_ms > 500:
                self.movement, self.preview = 0, None
                self.camera_status = "Esperando imagen de la cámara..."
            return

        capture_ms, frame = sample
        timestamp_ms = max(capture_ms, self.last_camera_ms + 1)
        self.last_camera_ms = timestamp_ms
        rgb = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = landmarker.detect_for_video(image, timestamp_ms)
        if not result.face_landmarks:
            self.movement, self.preview = 0, None
            self.camera_status = "Coloca el rostro frente a la cámara."
            return

        face = result.face_landmarks[0]
        height, width = rgb.shape[:2]
        top = (round(face[10].x * width), round(face[10].y * height))
        chin = (round(face[152].x * width), round(face[152].y * height))
        # En vista espejo, inclinar la frente hacia la derecha produce un ángulo > 90°.
        angle = math.degrees(math.atan2(chin[1] - top[1], chin[0] - top[0]))
        self.movement = max(-1.0, min(1.0, (angle - 90) / 20))
        cv2.line(rgb, top, chin, (0, 255, 0), 3)
        for point in (top, chin):
            cv2.circle(rgb, point, 6, (255, 0, 0), -1)

        surface = pygame.image.frombuffer(rgb, (width, height), "RGB")
        left = int((min(face[234].x, face[454].x) - 0.1) * width)
        right = int((max(face[234].x, face[454].x) + 0.1) * width)
        crop = pygame.Rect(left, min(top[1], chin[1]) - int(0.1 * height),
                           right - left, abs(chin[1] - top[1]) + 2 * int(0.1 * height))
        crop = crop.clip(surface.get_rect())
        self.preview = None
        self.camera_status = ""
        if crop.width and crop.height:
            target = crop.fit(pygame.Rect(0, 0, 130, 160))
            self.preview = pygame.transform.scale(surface.subsurface(crop), target.size)
