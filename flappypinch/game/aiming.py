"""Puntería: convierte la inclinación de la cabeza en el ángulo del pico.

Ángulo en grados, en pantalla: negativo = arriba, positivo = abajo.
"""
from flappypinch.constants import AIM_MAX_DEGREES, HEAD_DEADZONE


def tilt_to_angle(tilt: float) -> float:
    """-1 (cabeza a la izquierda) apunta arriba; 1 (derecha) apunta abajo."""
    size = min(1.0, abs(tilt))
    if size <= HEAD_DEADZONE:
        return 0.0
    # El ángulo crece desde cero al salir de la zona muerta, sin saltos.
    size = (size - HEAD_DEADZONE) / (1.0 - HEAD_DEADZONE)
    return AIM_MAX_DEGREES * size * (1 if tilt > 0 else -1)


def approach(current: float, target: float, step: float) -> float:
    """Acerca `current` a `target` sin pasarse."""
    return current + max(-step, min(step, target - current))
