"""Juego provisional para probar la conexión con la visión.

Desarrollador B: reemplaza este archivo por el juego real. Lo único que hay
que conservar es cómo se usa el controlador (ver update()):
  - controller puede ser None (modo --sin-camara): solo barra espaciadora.
  - controller.poll() devuelve GestureState o None (None = sin imagen nueva:
    no hay aleteo y se conserva el último hand_visible).
"""
import pygame

from constants import SCREEN_HEIGHT, SCREEN_WIDTH

GRAVITY = 1400      # px/s²
FLAP_SPEED = -420   # px/s
PREVIEW_SIZE = (160, 120)


class Game:
    def __init__(self, controller=None):
        pygame.init()
        pygame.display.set_caption("Flappy Pinch (prueba de conexión)")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 28)
        self.controller = controller
        self.running = True

        self.hand_visible = controller is None
        self.preview = None
        self.flaps = 0
        self.y = SCREEN_HEIGHT / 2
        self.speed = 0.0

    @property
    def paused(self):
        # Sin cámara (o si la cámara falla) se juega con teclado y no se pausa.
        if self.controller is None or not self.controller.camera_available:
            return False
        return not self.hand_visible

    def flap(self):
        self.speed = FLAP_SPEED
        self.flaps += 1

    def update(self, dt):
        flap = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_SPACE:
                    flap = True

        if self.controller is not None:
            state = self.controller.poll()
            if state is not None:
                flap = flap or state.flap
                self.hand_visible = state.hand_visible
                self.preview = state.preview

        if self.paused:
            return
        if flap:
            self.flap()
        self.speed += GRAVITY * dt
        self.y += self.speed * dt
        if self.y > SCREEN_HEIGHT - 20:
            self.y, self.speed = SCREEN_HEIGHT - 20, 0.0
        elif self.y < 20:
            self.y, self.speed = 20, 0.0

    def render(self):
        self.screen.fill((112, 197, 206))
        pygame.draw.circle(self.screen, (250, 210, 50), (SCREEN_WIDTH // 3, int(self.y)), 20)

        if self.preview is not None:
            height, width = self.preview.shape[:2]
            surface = pygame.image.frombuffer(self.preview.tobytes(), (width, height), "RGB")
            self.screen.blit(pygame.transform.smoothscale(surface, PREVIEW_SIZE),
                             (SCREEN_WIDTH - PREVIEW_SIZE[0] - 10, 10))

        if self.controller is None:
            status = "Modo teclado: barra espaciadora"
        elif not self.controller.camera_available:
            status = "Cámara no disponible: usa la barra espaciadora"
        elif self.paused:
            status = "PAUSA: muestra la mano a la cámara"
        else:
            status = "Pellizca (pulgar + índice) o usa la barra espaciadora"
        self.screen.blit(self.font.render(status, True, "black"), (10, 10))
        self.screen.blit(self.font.render(f"Aleteos: {self.flaps}", True, "black"), (10, 40))
        pygame.display.flip()

    def loop(self):
        try:
            while self.running:
                dt = min(self.clock.tick(60), 100) / 1000
                self.update(dt)
                self.render()
        finally:
            pygame.quit()
