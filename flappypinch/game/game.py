"""Estados y bucle principal del juego.

Uso del controlador de visión:
  - controller puede ser None (modo --sin-camara): solo barra espaciadora.
  - controller.poll() devuelve GestureState o None (None = sin imagen nueva:
    no hay aleteo y se conserva el último hand_visible).
"""
import math
from enum import Enum, auto

import pygame

from flappypinch.game.aiming import approach, tilt_to_angle
from flappypinch.sound.audio import SilentAudio
from flappypinch.ui.background import Background
from flappypinch.entities.bird import Bird
from flappypinch.entities.boss import Boss
from flappypinch.constants import (AIM_KEY_SPEED, AIM_MAX_DEGREES, AIM_TURN_SPEED,
                                   BIRD_RADIUS, BOSS_ARRIVAL_SECONDS, BOSS_HP, BOSS_POINTS,
                                   ENEMY_POINTS, POINTER_SMOOTHING, FIRE_INTERVAL,
                                   FLAP_SPEED, GROUND_Y, HIT_INVULNERABLE_SECONDS,
                                   INTRO_SECONDS, INVULNERABLE_SECONDS, KNOCKOUT_PENALTY,
                                   MAX_HEARTS, PART_COUNT, PART_SECONDS,
                                   PORTAL_GRACE_SECONDS, PRACTICE_FLAPS, PREVIEW_SIZE,
                                   READY_SECONDS, RESPAWN_SECONDS, REST_SECONDS,
                                   RESTART_DELAY_SECONDS, SCREEN_HEIGHT, SCREEN_WIDTH)
from flappypinch.game.course import Course
from flappypinch.ui.effects import Effects
from flappypinch.entities.inventory import Inventory
from flappypinch.ui.menu import draw_cursor, draw_menu, over_button, pointer_to_screen
from flappypinch.entities.objects import ObjectField, draw_heart
from flappypinch.entities.obstacles import Meteor, Pillar, Portal, Saw
from flappypinch.game.parts import PARTS
from flappypinch.game.session import Session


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
    def __init__(self, controller=None, audio=None):
        pygame.init()
        self.audio = audio if audio is not None else SilentAudio()
        pygame.display.set_caption("Flappy Pinch")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.big_font = pygame.font.Font(None, 56)
        self.font = pygame.font.Font(None, 30)
        self.title_font = pygame.font.Font(None, 110)
        self.controller = controller
        self.running = True

        self.hand_visible = controller is None
        self.camera_tilt = None  # inclinación de la cabeza; None = sin dato
        self.cursor = None       # puntero del menú en pantalla
        self.hand_target = None  # a dónde se dirige el puntero de la mano
        self.pinched = False     # hubo un pellizco de la cámara en este fotograma
        self.click = None        # posición de un clic del mouse en este fotograma
        self.preview = None
        self.background = Background()
        self.effects = Effects()
        self.reset()

    # --- cambios de estado ---
    def _enter(self, state: State):
        self.state = state
        self.state_time = 0.0

    def _reset_world(self):
        self.bird = Bird(START_Y)
        self.obstacles = []
        self.objects = ObjectField()
        self.speed_factor = 1.0
        self.active_boss = None
        self.fire_cooldown = FIRE_INTERVAL

    def _new_course(self):
        self.course = Course()
        self.part_number = 1
        self.boss = Boss()

    def reset(self):
        self.session = Session()
        self.inventory = Inventory()
        self.practice_flaps = 0
        self.invulnerable = 0.0
        self._new_course()
        self._reset_world()
        self._enter(State.START)

    def start_session(self):
        self.session = Session()
        self.inventory = Inventory()
        self.invulnerable = 0.0
        self._new_course()
        self._reset_world()
        self._enter(State.READY)

    def _start_playing(self):
        self.invulnerable = INVULNERABLE_SECONDS
        self._enter(State.PLAYING)

    def _knock_out(self):
        self.boss.enter()  # conserva el daño y vuelve a entrar
        self.effects.flash((255, 20, 50))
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
        self.audio.sfx("hit")
        self.effects.flash((255, 40, 60))
        self.effects.burst(self.bird.x, self.bird.y, (255, 90, 90))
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
        self.pinched, self.click = False, None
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
                elif event.key == pygame.K_m:
                    self.audio.toggle_mute()

            elif event.type == pygame.MOUSEMOTION and not self.camera_active:
                self.cursor = event.pos
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.click = event.pos

        if self.controller is not None:
            state = self.controller.poll()
            if state is not None:
                flap = flap or state.flap
                self.pinched = state.flap
                point = getattr(state, "cursor", None)
                self.hand_target = pointer_to_screen(point) if point else None
                self.hand_visible = state.hand_visible
                self.preview = state.preview
                # Opcional: la visión todavía puede no informar la cabeza.
                self.camera_tilt = getattr(state, "head_tilt", None)
        return flap, enter

    def _keyboard_aim(self) -> int:
        keys = pygame.key.get_pressed()
        return int(keys[pygame.K_DOWN]) - int(keys[pygame.K_UP])

    @property
    def camera_active(self) -> bool:
        return self.controller is not None and self.controller.camera_available

    # --- puntería y disparo ---
    def _update_aim(self, dt):
        keys = self._keyboard_aim()
        if keys:
            aim = self.bird.aim + keys * AIM_KEY_SPEED * dt
            self.bird.aim = max(-AIM_MAX_DEGREES, min(AIM_MAX_DEGREES, aim))
        elif self.camera_active:
            # Sin dato de la cabeza el pico vuelve al frente.
            target = tilt_to_angle(self.camera_tilt or 0.0)
            self.bird.aim = approach(self.bird.aim, target, AIM_TURN_SPEED * dt)

    def _auto_fire(self, dt):
        self.fire_cooldown -= dt
        if self.fire_cooldown <= 0:
            self.fire_cooldown = max(0.0, self.fire_cooldown + FIRE_INTERVAL)
            self.objects.spawn_bullet(*self.bird.muzzle(), self.bird.aim)

    # --- jefe ---
    def _update_boss(self, dt, part):
        fighting = (part.boss and not self.boss.defeated
                    and BOSS_ARRIVAL_SECONDS <= self.session.time_in_level
                    < PART_SECONDS - REST_SECONDS)
        self.active_boss = self.boss if fighting else None
        if fighting:
            self.obstacles.extend(self.boss.update(dt, self.bird.y))

    def _hit_boss(self):
        boss = self.active_boss
        for bullet in list(self.objects.bullets):
            if boss and boss.touches(bullet.x, bullet.y, bullet.radius):
                self.objects.bullets.remove(bullet)
                boss.hit()
                self.effects.burst(bullet.x, bullet.y, (255, 200, 60))
                if boss.defeated:
                    self.effects.flash((255, 220, 90))
                    self.audio.sfx("boss_down")
                    self.effects.burst(boss.x, boss.y, (255, 40, 90), count=90)
                if boss.defeated:
                    self.session.add_points(BOSS_POINTS)
                    self.active_boss = boss = None

    # --- lógica ---
    def _update_cursor(self, dt):
        """El puntero sigue a la mano con suavidad."""
        if not self.camera_active:
            return
        if self.hand_target is None:
            self.cursor = None
        elif self.cursor is None:
            self.cursor = self.hand_target
        else:
            amount = min(1.0, POINTER_SMOOTHING * dt)
            self.cursor = tuple(c + (t - c) * amount
                                for c, t in zip(self.cursor, self.hand_target))

    def _menu_selected(self, flap, enter) -> bool:
        """Con cámara: solo un pellizco sobre el botón. Enter y el mouse sirven siempre."""
        if enter or over_button(self.click):
            return True
        if self.camera_active:
            return self.pinched and over_button(self.cursor)
        return flap

    def _sync_audio(self):
        """Pone la música de la etapa actual; en reaparición sigue la que sonaba."""
        self.audio.set_paused(self.paused)
        if self.paused or self.state is State.RESPAWN:
            return
        if self.state is State.PLAYING:
            self.audio.play_music(f"part{self.part_number}")
        elif self.state is State.FINISHED:
            self.audio.play_music("final")
        else:
            self.audio.play_music("menu")

    def update(self, dt: float):
        self._update_state(dt)
        self._sync_audio()

    def _update_state(self, dt: float):
        flap, enter = self._read_input()
        if self.paused:
            return
        self.state_time += dt
        self.effects.update(dt)
        self._update_cursor(dt)

        if self.state is State.START:
            self.background.update(dt, 40)
            if self._menu_selected(flap, enter):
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
        self._update_aim(dt)
        self._auto_fire(dt)
        self.objects.update(dt, 0)
        self.background.update(dt, PARTS[0].speed)
        if enter or self.practice_flaps >= PRACTICE_FLAPS:
            self.start_session()

    def _update_playing(self, dt, flap):
        self.session.update(dt)
        if self.session.finished:
            self._enter(State.FINISHED)
            return
        if self.session.level != self.part_number:
            self._change_part(self.session.level)
        speed = PARTS[self.part_number - 1].speed * self.speed_factor
        if flap:
            self.bird.flap()
        part = PARTS[self.part_number - 1]
        self.bird.update(dt)
        self._update_aim(dt)
        self._auto_fire(dt)
        self.background.update(dt, speed)
        self._update_boss(dt, part)
        self._update_world(dt, speed)

        self.invulnerable = max(0.0, self.invulnerable - dt)
        was_shielded = self.inventory.shielded
        self.inventory.update(dt)
        if was_shielded and not self.inventory.shielded:
            # Margen para salir de una tubería cuando se acaba el escudo.
            self.invulnerable = max(self.invulnerable, HIT_INVULNERABLE_SECONDS)
        self._collect_items()
        self._check_collisions()

    def _change_part(self, number: int):
        self.part_number = number
        y, speed, aim = self.bird.y, self.bird.speed, self.bird.aim
        self._reset_world()  # limpia obstáculos y devuelve la gravedad normal
        self.bird.y, self.bird.speed, self.bird.aim = y, speed, aim
        self.invulnerable = INVULNERABLE_SECONDS
        self.effects.flash(PARTS[number - 1].accent)

    def _spawn(self, step):
        args = dict(step.args)
        if step.kind == "pillar":
            self.obstacles.append(Pillar(SCREEN_WIDTH, args["y"], args["gap"],
                                         args["amp"], args["period"]))
        elif step.kind == "saw":
            self.obstacles.append(Saw(SCREEN_WIDTH + Saw.radius, args["y"],
                                      args["amp"], args["period"]))
        elif step.kind == "meteor":
            self.obstacles.append(Meteor(SCREEN_WIDTH + Meteor.radius, args["y"]))
        elif step.kind == "enemy":
            self.objects.spawn_enemy(args["y"])
        elif step.kind == "item":
            self.objects.spawn_item(args["name"], args["y"])
        else:
            self.obstacles.append(Portal(SCREEN_WIDTH, step.kind, args["value"]))

    def _use_portal(self, portal):
        self.audio.sfx("portal")
        self.effects.flash(portal.color())
        self.effects.burst(self.bird.x, self.bird.y, portal.color())
        if portal.kind == "speed":
            self.speed_factor = portal.value
        else:
            self.bird.set_gravity(portal.value)
            self.invulnerable = max(self.invulnerable, PORTAL_GRACE_SECONDS)

    def _update_world(self, dt, speed):
        for step in self.course.update(dt, self.part_number,
                                       self.session.time_in_level, speed):
            self._spawn(step)

        for obstacle in self.obstacles:
            obstacle.update(dt, speed)
            if obstacle.pass_by(self.bird.x):
                self.session.add_points(1)
            if isinstance(obstacle, Portal) and obstacle.trigger(self.bird.x):
                self._use_portal(obstacle)
        self.obstacles = [o for o in self.obstacles if not o.offscreen]

        solids = [o for o in self.obstacles if isinstance(o, (Pillar, Saw))]
        while dt > 0:
            step = min(dt, MAX_STEP)
            self.objects.update(step, speed)
            targets = list(self.objects.enemies)
            defeated = self.objects.resolve_bullets(solids)
            for enemy in targets:
                if defeated and enemy not in self.objects.enemies and enemy.x + enemy.radius > 0:
                    self.effects.burst(enemy.x, enemy.y, (200, 90, 230))
                    self.audio.sfx("defeat")
            self.session.add_points(defeated * ENEMY_POINTS)
            self._hit_boss()
            dt -= step

    def _collect_items(self):
        for item in list(self.objects.items):
            if item.touches(self.bird.x, self.bird.y, BIRD_RADIUS):
                self.inventory.collect(item.kind)
                self.audio.sfx("pickup")
                self.effects.burst(item.x, item.y, item.COLORS[item.kind], count=10)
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

        if self.bird.on_danger_edge:
            if self._take_hit() and self.state is State.PLAYING:
                self.bird.speed = FLAP_SPEED * self.bird.direction  # rebote
            if self.state is not State.PLAYING:
                return

        for obstacle in list(self.obstacles):
            if not obstacle.collides(self.bird.x, self.bird.y, BIRD_RADIUS):
                continue
            hurt = self._take_hit()
            if self.state is not State.PLAYING:
                return
            # Un meteorito se destruye al chocar, con daño o contra el escudo.
            if isinstance(obstacle, Meteor) and (hurt or self.inventory.shielded):
                self.obstacles.remove(obstacle)

    # --- dibujo ---
    def render(self):
        number = self.part_number
        self.background.render(self.screen, number)
        for obstacle in self.obstacles:
            obstacle.render(self.screen, PARTS[number - 1].accent)
        self.objects.render(self.screen)
        if self.active_boss is not None:
            self.active_boss.render(self.screen)
        self.background.render_ground(self.screen, number, self.bird.direction < 0)
        # El pájaro parpadea mientras es inmune.
        if self.state is not State.START and (
                self.invulnerable <= 0 or int(self.invulnerable * 10) % 2 == 0):
            self.bird.render(self.screen)
        if self.inventory.shielded:
            pygame.draw.circle(self.screen, (60, 110, 220),
                               (round(self.bird.x), round(self.bird.y)), BIRD_RADIUS + 12, 4)
        self.effects.render(self.screen)
        self._render_preview()
        self._render_hud()
        self._render_part_info()
        self._render_message()
        if self.state is State.START:
            draw_menu(self.screen, self.title_font, self.big_font, self.cursor)
            if self.cursor is not None:
                draw_cursor(self.screen, self.cursor)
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
            self._text(f"Parte {self.session.level}/{PART_COUNT}", self.font, topleft=(14, 40))
            self._text(f"Puntos {self.session.score}", self.font, topleft=(14, 68))
            for i in range(MAX_HEARTS):
                color = (230, 40, 70) if i < self.inventory.hearts else (70, 85, 95)
                draw_heart(self.screen, 26 + i * 30, 109, 24, color)
            if self.inventory.shielded:
                self._text(f"Escudo {math.ceil(self.inventory.shield)} s", self.font,
                           topleft=(14, 130))

        if self.controller is None:
            status = "Teclado: espacio aletea, flechas arriba/abajo apuntan"
        elif not self.controller.camera_available:
            status = "Sin cámara: espacio aletea, flechas apuntan"
        elif self.camera_tilt is None:
            status = "Pellizca para aletear (cabeza sin detectar)"
        else:
            status = "Pellizca: aletear. Inclina la cabeza: apuntar"
        if self.state is not State.START:
            self._text(status, self.font, center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 22))

    def _render_part_info(self):
        """Aviso al entrar a la parte y vida del jefe."""
        part = PARTS[self.part_number - 1]
        center = SCREEN_WIDTH // 2
        if self.state is State.PLAYING and self.session.time_in_level < INTRO_SECONDS:
            self._text(f"PARTE {self.part_number}: {part.name}", self.big_font,
                       center=(center, 215), color=part.accent)
            self._text(part.hint, self.font, center=(center, 260))
        if self.active_boss is not None:
            bar = pygame.Rect(center - 120, 14, 240, 18)
            pygame.draw.rect(self.screen, (40, 10, 18), bar)
            fill = bar.width * self.active_boss.hp // BOSS_HP
            pygame.draw.rect(self.screen, (255, 40, 90), (bar.x, bar.y, fill, bar.height))
            pygame.draw.rect(self.screen, "white", bar, 2)
            self._text(f"NÚCLEO - fase {self.active_boss.phase}", self.font,
                       center=(center, 48))

    def _message_lines(self):
        """(título, [detalles]) del mensaje central, o None si no corresponde."""
        if self.paused:
            return "PAUSA", ["Muestra la mano a la cámara"]
        if self.state is State.PRACTICE:
            return "PRÁCTICA", [
                f"Pellizca, abre los dedos y repite: {self.practice_flaps}/{PRACTICE_FLAPS}",
                "Disparas solo: prueba apuntar con la cabeza",
                "Enter: saltar la práctica"]
        if self.state is State.READY:
            return "PREPÁRATE", [
                str(max(1, int(READY_SECONDS - self.state_time) + 1)),
                "Recoge corazones y escudos",
                "Disparo automático: cabeza a la izquierda sube,",
                "a la derecha baja"]
        if self.state is State.RESPAWN:
            return "¡SIN CORAZONES!", [f"Pierdes hasta {KNOCKOUT_PENALTY} puntos",
                                       f"Vuelves con {MAX_HEARTS} corazones"]
        if self.state is State.FINISHED:
            details = [f"Puntos: {self.session.score}",
                       f"Veces sin corazones: {self.session.crashes}",
                       "¡Jefe derrotado!" if self.boss.defeated else "El jefe sigue en pie"]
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
        y = 130 if self.state is State.PRACTICE else SCREEN_HEIGHT // 2 - 60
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
            self.audio.stop()
            pygame.quit()
