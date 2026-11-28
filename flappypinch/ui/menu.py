"""Pantalla inicial: título, botón Jugar y cursor controlado con la mano."""
import pygame

from flappypinch.constants import POINTER_MARGIN, SCREEN_HEIGHT, SCREEN_WIDTH

TITLE = "FlappyPinch"
BUTTON = pygame.Rect(0, 0, 260, 90)
BUTTON.center = (SCREEN_WIDTH // 2, 350)
NEON = (40, 200, 255)
HOVER = (255, 225, 40)


def pointer_to_screen(point) -> tuple[float, float]:
    """Convierte un punto de la cámara (0..1) en un punto de la pantalla.

    Solo se usa la zona central de la imagen: así se llega a los bordes de la
    pantalla sin que la mano salga del encuadre.
    """
    def stretch(value, size):
        inner = (value - POINTER_MARGIN) / (1 - 2 * POINTER_MARGIN)
        return round(max(0.0, min(1.0, inner)) * size, 3)

    return stretch(point[0], SCREEN_WIDTH), stretch(point[1], SCREEN_HEIGHT)


def over_button(position) -> bool:
    return position is not None and BUTTON.collidepoint(position)


def draw_menu(screen, title_font, button_font, cursor):
    shadow = title_font.render(TITLE, True, NEON)
    title = title_font.render(TITLE, True, "white")
    center = (SCREEN_WIDTH // 2, 200)
    screen.blit(shadow, shadow.get_rect(center=(center[0] + 4, center[1] + 4)))
    screen.blit(title, title.get_rect(center=center))

    hover = over_button(cursor)
    color = HOVER if hover else NEON
    rect = BUTTON.inflate(14, 10) if hover else BUTTON
    pygame.draw.rect(screen, (10, 14, 34), rect, border_radius=18)
    pygame.draw.rect(screen, color, rect, 5, border_radius=18)
    label = button_font.render("Jugar", True, color)
    screen.blit(label, label.get_rect(center=BUTTON.center))


def draw_cursor(screen, cursor):
    """Mini puntero en forma de flecha."""
    x, y = round(cursor[0]), round(cursor[1])
    arrow = [(x, y), (x, y + 30), (x + 8, y + 23), (x + 14, y + 35),
             (x + 21, y + 32), (x + 15, y + 20), (x + 25, y + 20)]
    pygame.draw.polygon(screen, "white", arrow)
    pygame.draw.polygon(screen, (10, 10, 20), arrow, 3)
