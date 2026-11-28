"""Estados y bucle principal del juego.

Uso del controlador de visión:
  - controller puede ser None (modo --sin-camara): solo barra espaciadora.
  - controller.poll() devuelve GestureState o None (None = sin imagen nueva:
    no hay aleteo y se conserva el último hand_visible).
"""
import math
from enum import Enum, auto

import pygame

from background import Background
from bird import Bird
from constants import (BIRD_RADIUS, ENEMY_POINTS, FLAP_SPEED, GROUND_Y,
                       HIT_INVULNERABLE_SECONDS, INVULNERABLE_SECONDS,
                       KNOCKOUT_PENALTY, LEVELS, MAX_HEARTS, PRACTICE_FLAPS,
                       PREVIEW_SIZE, READY_SECONDS, RESPAWN_SECONDS,
                       RESTART_DELAY_SECONDS, SCREEN_HEIGHT, SCREEN_WIDTH)
from inventory import Inventory
from objects import ObjectField, draw_heart
from pipe import PipeField
from session import Session


class State(Enum):
    START = auto()
    PRACTICE = auto()
    READY = auto()
    PLAYING = auto()
    RESPAWN = auto()
    FINISHED = auto()


# Estados que se detienen cuando la cámara no ve la mano.
PAUSABLE = (State.PRACTICE, State.READY, State.PLAYING, State.RESPAWN)
START_Y = GROUND_Y / 2
MAX_STEP = 1 / 60  # paso máximo para que las balas no atraviesen a los enemigos


class Game:
    def __init__(self, controller=None):
        pygame.init()
        pygame.display.set_caption("Flappy Pinch")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.big_font = pygame.font.Font(None, 56)
        self.font = pygame.font.Font(None, 30)
        self.controller = controller
        self.running = True

        self.hand_visible = controller is None
        self.preview = None
        self.background = Background()
        self.reset()

    # --- cambios de estado ---
    def _enter(self, state: State):
        self.state = state
        self.state_time = 0.0

    def _reset_world(self):
        self.bird = Bird(START_Y)
        self.field = PipeField()
        self.objects = ObjectField()

    def reset(self):
        self.session = Session()
        self.inventory = Inventory()
        self.practice_flaps = 0
        self.invulnerable = 0.0
        self._reset_world()
        self._enter(State.START)

    def start_session(self):
        self.session = Session()
        self.inventory = Inventory()
        self.invulnerable = 0.0
        self._reset_world()
        self._enter(State.READY)

    def _start_playing(self):
        self.invulnerable = INVULNERABLE_SECONDS
        self._enter(State.PLAYING)

    def _knock_out(self):
        self.session.add_crash()
        self.session.add_points(-min(KNOCKOUT_PENALTY, self.session.score))
        self.inventory.refill()
        self.invulnerable = 0.0
        self._reset_world()
        self._enter(State.RESPAWN)

    def _take_hit(self) -> bool:
        """Quita un corazón si el pájaro no está protegido. True si hubo daño."""
        if self.inventory.shielded or self.invulnerable > 0:
            return False
        self.inventory.hearts -= 1
        if self.inventory.hearts <= 0:
            self._knock_out()
        else:
            self.invulnerable = HIT_INVULNERABLE_SECONDS
        return True

    # --- entrada ---
    @property
    def paused(self) -> bool:
        # Sin cámara (o si la cámara falla) se juega con teclado y no se pausa.
        if self.controller is None or not self.controller.camera_available:
            return False
        return self.state in PAUSABLE and not self.hand_visible

    def _read_input(self):
        """Devuelve (aleteo, enter) combinando teclado y cámara."""
        flap = enter = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_SPACE:
                    flap = True
                elif event.key == pygame.K_RETURN:
                    enter = True

        if self.controller is not None:
            state = self.controller.poll()
            if state is not None:
                flap = flap or state.flap
                self.hand_visible = state.hand_visible
                self.preview = state.preview
        return flap, enter

    # --- lógica ---
    def update(self, dt: float):
        flap, enter = self._read_input()
        if self.paused:
            return
        self.state_time += dt

        if self.state is State.START:
            if flap or enter:
                self.practice_flaps = 0
                self._enter(State.PRACTICE)
        elif self.state is State.PRACTICE:
            self._update_practice(dt, flap, enter)
        elif self.state is State.READY:
            if self.state_time >= READY_SECONDS:
                self._start_playing()
        elif self.state is State.PLAYING:
            self._update_playing(dt, flap)
        elif self.state is State.RESPAWN:
            self.session.update(dt)
            if self.session.finished:
                self._enter(State.FINISHED)
            elif self.state_time >= RESPAWN_SECONDS:
                self._start_playing()
        elif self.state is State.FINISHED:
            if (flap or enter) and self.state_time >= RESTART_DELAY_SECONDS:
                self.reset()

    def _update_practice(self, dt, flap, enter):
        if flap:
            self.bird.flap()
            self.practice_flaps += 1
        self.bird.update(dt)
        self.background.update(dt, LEVELS[0].speed)
        if enter or self.practice_flaps >= PRACTICE_FLAPS:
            self.start_session()

    def _update_playing(self, dt, flap):
        self.session.update(dt)
        if self.session.finished:
            self._enter(State.FINISHED)
            return
        level = LEVELS[self.session.level - 1]
        if flap:
            self.bird.flap()
            # El mismo aleteo lanza una bala si hay un enemigo a tiro (una a la vez).
            if (not self.objects.bullets
                    and self.objects.has_target(self.bird.x, self.bird.y)
                    and self.inventory.use_ammo()):
                self.objects.spawn_bullet(self.bird.x + BIRD_RADIUS, self.bird.y)
        self.bird.update(dt)
        self.background.update(dt, level.speed)
        self._update_world(dt, level)

        self.invulnerable = max(0.0, self.invulnerable - dt)
        was_shielded = self.inventory.shielded
        self.inventory.update(dt)
        if was_shielded and not self.inventory.shielded:
            # Margen para salir de una tubería cuando se acaba el escudo.
            self.invulnerable = max(self.invulnerable, HIT_INVULNERABLE_SECONDS)
        self._collect_items()
        self._check_collisions()

    def _update_world(self, dt, level):
        last_pipe = self.field.pipes[-1] if self.field.pipes else None
        self.session.add_points(self.field.update(dt, level, self.bird.x))
        if self.field.pipes and self.field.pipes[-1] is not last_pipe:
            self.objects.on_new_pipe(self.field.pipes[-1], level)

        while dt > 0:
            step = min(dt, MAX_STEP)
            self.objects.update(step, self.session.level)
            defeated = self.objects.resolve_bullets(self.field.pipes)
            self.session.add_points(defeated * ENEMY_POINTS)
            dt -= step

    def _collect_items(self):
        for item in list(self.objects.items):
            if item.touches(self.bird.x, self.bird.y, BIRD_RADIUS):
                self.inventory.collect(item.kind)
                self.objects.items.remove(item)

    def _check_collisions(self):
        for enemy in list(self.objects.enemies):
            if not enemy.touches(self.bird.x, self.bird.y, BIRD_RADIUS):
                continue
            # El escudo destruye al enemigo; un choque con daño también lo elimina.
            if self.inventory.shielded or self._take_hit():
                if enemy in self.objects.enemies:
                    self.objects.enemies.remove(enemy)
            if self.state is not State.PLAYING:
                return

        if self.bird.on_ground:
            if self._take_hit() and self.state is State.PLAYING:
                self.bird.speed = FLAP_SPEED  # rebote
        elif any(p.collides(self.bird.x, self.bird.y, BIRD_RADIUS)
                 for p in self.field.pipes):
            self._take_hit()

    # --- dibujo ---
    def render(self):
        self.background.render(self.screen)
        self.field.render(self.screen)
        self.objects.render(self.screen)
        self.background.render_ground(self.screen)
        # El pájaro parpadea mientras es inmune.
        if self.invulnerable <= 0 or int(self.invulnerable * 10) % 2 == 0:
            self.bird.render(self.screen)
        if self.inventory.shielded:
            pygame.draw.circle(self.screen, (60, 110, 220),
                               (self.bird.x, round(self.bird.y)), BIRD_RADIUS + 12, 4)
        self._render_preview()
        self._render_hud()
        self._render_message()
        pygame.display.flip()

    def _text(self, text, font, center=None, topleft=None, color="white"):
        # Sombra para que el texto se lea sobre cualquier fondo.
        for offset, shade in ((2, (30, 50, 60)), (0, color)):
            surface = font.render(text, True, shade)
            rect = surface.get_rect()
            if center is not None:
                rect.center = (center[0] + offset, center[1] + offset)
            else:
                rect.topleft = (topleft[0] + offset, topleft[1] + offset)
            self.screen.blit(surface, rect)

    def _render_preview(self):
        if self.preview is None:
            return
        height, width = self.preview.shape[:2]
        surface = pygame.image.frombuffer(self.preview.tobytes(), (width, height), "RGB")
        self.screen.blit(pygame.transform.smoothscale(surface, PREVIEW_SIZE),
                         (SCREEN_WIDTH - PREVIEW_SIZE[0] - 10, 10))

    def _render_hud(self):
        if self.state in (State.READY, State.PLAYING, State.RESPAWN):
            self._text(f"Tiempo {self.session.clock_text}", self.font, topleft=(14, 12))
            self._text(f"Nivel {self.session.level}/{len(LEVELS)}", self.font, topleft=(14, 40))
            self._text(f"Puntos {self.session.score}", self.font, topleft=(14, 68))
            for i in range(MAX_HEARTS):
                color = (230, 40, 70) if i < self.inventory.hearts else (70, 85, 95)
                draw_heart(self.screen, 26 + i * 30, 109, 24, color)
            self._text(f"Balas {self.inventory.ammo}", self.font, topleft=(14, 130))
            if self.inventory.shielded:
                self._text(f"Escudo {math.ceil(self.inventory.shield)} s", self.font,
                           topleft=(14, 158))

        if self.controller is None:
            status = "Modo teclado: barra espaciadora"
        elif not self.controller.camera_available:
            status = "Cámara no disponible: usa la barra espaciadora"
        else:
            status = "Pellizca con pulgar e índice para aletear"
        self._text(status, self.font, center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 22))

    def _message_lines(self):
        """(título, [detalles]) del mensaje central, o None si no corresponde."""
        if self.paused:
            return "PAUSA", ["Muestra la mano a la cámara"]
        if self.state is State.START:
            return "FLAPPY PINCH", ["Pellizca para empezar", "Tienes 5 minutos"]
        if self.state is State.PRACTICE:
            return "PRÁCTICA", [
                f"Pellizca, abre los dedos y repite: {self.practice_flaps}/{PRACTICE_FLAPS}",
                "Enter: saltar la práctica"]
        if self.state is State.READY:
            return "PREPÁRATE", [
                str(max(1, int(READY_SECONDS - self.state_time) + 1)),
                "Recoge balas, corazones y escudos",
                "Alinéate con un enemigo y pellizca: disparas"]
        if self.state is State.RESPAWN:
            return "¡SIN CORAZONES!", [f"Pierdes hasta {KNOCKOUT_PENALTY} puntos",
                                       f"Vuelves con {MAX_HEARTS} corazones"]
        if self.state is State.FINISHED:
            details = [f"Puntos: {self.session.score}",
                       f"Veces sin corazones: {self.session.crashes}"]
            if self.state_time >= RESTART_DELAY_SECONDS:
                details.append("Pellizca para volver a jugar")
            return "¡TIEMPO!", details
        return None

    def _render_message(self):
        message = self._message_lines()
        if message is None:
            return
        title, details = message
        # En la práctica el texto va arriba para no tapar al pájaro.
        y = 200 if self.state is State.PRACTICE else SCREEN_HEIGHT // 2 - 60
        # Panel translúcido para que el texto no se pierda sobre las tuberías.
        panel = pygame.Surface((540, 90 + 34 * len(details)), pygame.SRCALPHA)
        pygame.draw.rect(panel, (15, 35, 45, 170), panel.get_rect(), border_radius=16)
        self.screen.blit(panel, panel.get_rect(midtop=(SCREEN_WIDTH // 2, y - 40)))
        self._text(title, self.big_font, center=(SCREEN_WIDTH // 2, y))
        for i, line in enumerate(details):
            self._text(line, self.font, center=(SCREEN_WIDTH // 2, y + 55 + i * 34))

    def loop(self):
        try:
            while self.running:
                dt = min(self.clock.tick(60), 100) / 1000
                self.update(dt)
                self.render()
        finally:
            pygame.quit()
