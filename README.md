# PC4 Flappy Bird con pellizco

Aletea juntando el pulgar y el índice frente a la cámara. MediaPipe Hand Landmarker detecta la mano y cada pellizco produce un solo aleteo; hay que abrir los dedos antes del siguiente. La barra espaciadora también aletea.

> El proyecto parte de la demo del profesor (Demo_Cohetes). Mientras el juego está en desarrollo, `main.py` todavía ejecuta esa demo.

## Instalación en Windows 11

Instala Python 3.12 de 64 bits. Abre PowerShell en la carpeta que contiene `main.py` y ejecuta, uno por uno:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

En las siguientes sesiones basta con el último comando.

El modelo `models/hand_landmarker.task` ya viene incluido. Si falta, descárgalo así:

```powershell
curl.exe -L -o models\hand_landmarker.task https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task
```

## Elegir la cámara (webcam o Camo)

La cámara predeterminada es la de índice 0. Con varias cámaras, añade `--camara <índice>`:

```powershell
.\.venv\Scripts\python.exe main.py --camara 1
```

Para usar el celular con **Camo**: instala Camo en el celular y en la PC, conéctalos (de preferencia por USB, que tiene menos retraso) y abre Camo Studio. Camo aparece como una cámara más; prueba los índices 0, 1, 2… con `calibrar.py` hasta ver la imagen del celular. Anota el índice de la computadora de la presentación.

Si aparece «Cámara no disponible», revisa los permisos de cámara de Windows y cierra otras aplicaciones que la estén usando (Zoom, Teams, la app Cámara).

## Calibrar el pellizco

```powershell
.\.venv\Scripts\python.exe calibrar.py --camara 0
```

La ventana muestra la mano con sus puntos, la medida del pellizco en vivo y los dos umbrales. La línea entre pulgar e índice es amarilla cuando se puede aletear y roja cuando hay que abrir los dedos. R reinicia el contador de aleteos; Q o Esc sale.

Para probar otros umbrales sin cambiar el código: `calibrar.py --on 0.22 --off 0.38`. Cuando encuentres buenos valores, cámbialos en `constants.py` (`PINCH_ON`, `PINCH_OFF`).

**Prueba de aceptación:** 30 pellizcos seguidos deben dar 30 aleteos, y mantener los dedos juntos debe dar solo uno.

## Cómo funciona la detección

1. `webcam.py` captura en un hilo y guarda solo la imagen más reciente.
2. `gesture.py` la pone en espejo, la pasa a RGB y la envía a Hand Landmarker en modo VIDEO, en otro hilo, para que el juego no espere al modelo.
3. La medida del pellizco es la distancia entre la punta del pulgar (punto 4) y la del índice (8), dividida entre el tamaño de la palma (de la muñeca, 0, a la base del dedo medio, 9), todo en píxeles. Así no depende de lo cerca que esté la mano.
4. Dos umbrales evitan aleteos repetidos: por debajo de `PINCH_ON` (0.25) hay un aleteo, y solo se puede volver a aletear tras pasar por encima de `PINCH_OFF` (0.40).
5. Si la mano desaparece, hay que volver a abrir los dedos antes de aletear. Si no llegan imágenes durante 500 ms, se informa la mano como no visible y el juego se pausa.

Interfaz para el juego:

```python
from gesture import GestureController

with GestureController(camera_index) as controller:
    state = controller.poll()  # None si no hay imagen nueva
    if state is not None:
        state.flap          # True solo en la imagen donde empieza el pellizco
        state.hand_visible
        state.preview       # imagen RGB (numpy) con los puntos dibujados, o None
    controller.camera_available  # False si la cámara no abrió o se desconectó
```

## Pruebas automáticas

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest
```

Las pruebas de `tests/test_gesture.py` no usan la cámara ni el modelo.
