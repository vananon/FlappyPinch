"""Las cinco partes del nivel, diseñadas a mano.

Cada paso aparece por la derecha tras recorrer `dx` píxeles desde el anterior.
Para que sea justo (ver tests/test_parts.py): al menos 280 px entre pilares o
sierras, huecos de 200 px o más y saltos de altura de 160 px como máximo.
La altura de juego va de 0 (techo) a 540 (suelo).
"""
from typing import NamedTuple


class Step(NamedTuple):
    kind: str       # pillar, saw, meteor, enemy, item, gravity, speed
    dx: int         # px recorridos desde el paso anterior
    args: tuple     # pares (nombre, valor)


class Part(NamedTuple):
    name: str
    subtitle: str
    hint: str       # aviso al entrar a la parte
    speed: float    # px/s
    sky: tuple      # color del fondo
    accent: tuple   # color neón
    practice: tuple
    challenge: tuple
    rest: tuple
    head: bool = False
    wind: bool = False
    boss: bool = False


def pillar(dx, y, gap=230, amp=0, period=3.0):
    return Step("pillar", dx, (("y", y), ("gap", gap), ("amp", amp), ("period", period)))


def saw(dx, y, amp=0, period=2.5):
    return Step("saw", dx, (("y", y), ("amp", amp), ("period", period)))


def meteor(dx, y):
    return Step("meteor", dx, (("y", y),))


def enemy(dx, y):
    return Step("enemy", dx, (("y", y),))


def item(dx, name, y):
    return Step("item", dx, (("name", name), ("y", y)))


def gravity(dx, value):
    return Step("gravity", dx, (("value", value),))


def speed(dx, value):
    return Step("speed", dx, (("value", value),))


PARTS = (
    Part(
        "ARRANQUE", "Ciudad neón", "Pellizca para aletear", 160,
        (8, 14, 42), (40, 200, 255),
        practice=(pillar(0, 270, 260), pillar(380, 250, 260), item(190, "AMMO", 260),
                  pillar(190, 290, 250)),
        challenge=(pillar(360, 330, 235), item(180, "HEAL", 300), pillar(180, 240, 235),
                   pillar(340, 180, 230), pillar(340, 280, 225), item(170, "SHIELD", 290),
                   pillar(170, 340, 225), pillar(330, 230, 220)),
        rest=(item(0, "HEAL", 270), item(200, "AMMO", 220), item(200, "AMMO", 320)),
    ),
    Part(
        "CACERÍA", "Fábrica roja", "Alinéate con el enemigo y pellizca para disparar", 175,
        (38, 8, 12), (255, 80, 70),
        practice=(item(0, "AMMO", 270), enemy(300, 270), enemy(380, 240),
                  pillar(380, 270, 250, amp=30)),
        challenge=(pillar(360, 260, 235, amp=45), enemy(180, 220), item(100, "AMMO", 280),
                   pillar(100, 300, 235, amp=45), enemy(190, 330),
                   pillar(190, 220, 230, amp=55), item(180, "SHIELD", 240),
                   pillar(180, 290, 225, amp=55), enemy(150, 200), enemy(100, 380),
                   item(90, "AMMO", 270), pillar(100, 260, 225, amp=60, period=2.6)),
        rest=(item(0, "HEAL", 270), item(200, "AMMO", 240), item(200, "SHIELD", 300)),
    ),
    Part(
        "VACÍO", "Espacio profundo", "Inclina la cabeza para moverte (o usa las flechas)", 175,
        (14, 4, 34), (190, 110, 255),
        practice=(meteor(0, 120), meteor(340, 380), item(220, "AMMO", 270), meteor(260, 200)),
        challenge=(meteor(300, 100), meteor(240, 300), item(160, "HEAL", 220),
                   pillar(240, 270, 260), meteor(220, 90), meteor(200, 400),
                   pillar(240, 320, 250), item(160, "SHIELD", 300), meteor(160, 180),
                   enemy(200, 330), meteor(200, 60), meteor(190, 250),
                   item(150, "AMMO", 200), pillar(260, 240, 250)),
        rest=(item(0, "HEAL", 250), item(200, "AMMO", 300), item(200, "HEAL", 200)),
        head=True,
    ),
    Part(
        "INVERSIÓN", "Tormenta eléctrica", "El portal invierte la gravedad. ¡Cuidado con el viento!", 180,
        (4, 28, 18), (70, 255, 140),
        practice=(gravity(0, -1), item(360, "AMMO", 270), gravity(420, 1), saw(380, 430)),
        challenge=(saw(360, 110), item(180, "SHIELD", 300), saw(180, 430),
                   gravity(340, -1), saw(420, 120), pillar(380, 270, 240),
                   item(180, "HEAL", 270), gravity(180, 1), speed(240, 1.2),
                   saw(340, 270, amp=60), saw(360, 100), pillar(380, 300, 230),
                   speed(220, 1.0), item(160, "AMMO", 260), gravity(200, -1),
                   saw(400, 280, amp=70), pillar(380, 230, 235), gravity(360, 1)),
        rest=(item(0, "HEAL", 270), item(200, "SHIELD", 240), item(200, "AMMO", 300)),
        head=True, wind=True,
    ),
    Part(
        "NÚCLEO", "Corazón del sistema", "¡Jefe final! Alinéate y dispárale", 180,
        (20, 0, 4), (255, 40, 90),
        practice=(item(0, "AMMO", 270), item(260, "AMMO", 200), item(260, "SHIELD", 320)),
        challenge=(item(300, "AMMO", 150), meteor(260, 420), item(260, "AMMO", 380),
                   meteor(240, 90), item(240, "HEAL", 270), item(300, "AMMO", 260),
                   meteor(220, 300), item(240, "SHIELD", 200)),
        rest=(item(0, "HEAL", 270), item(200, "HEAL", 240), item(200, "HEAL", 300)),
        head=True, boss=True,
    ),
)
