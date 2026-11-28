# PC4 Flappy Bird con pellizco

Aletea juntando el pulgar y el índice frente a la cámara. MediaPipe Hand Landmarker detecta la mano y cada pellizco produce un solo aleteo; hay que abrir los dedos antes del siguiente. La barra espaciadora también aletea.

## Cómo se juega

1. Pantalla inicial: mueve la mano para llevar el puntero hasta **Jugar** y pellizca para hacer clic. Fuera del botón, el pellizco no hace nada. Enter y el clic del mouse también sirven; en modo teclado, además la barra espaciadora.
2. Práctica sin choques: 5 aleteos (Enter la salta).
3. Cuenta regresiva y sesión de 5:00, dividida en cinco partes neón de un minuto. Cada parte está diseñada a mano y siempre es igual: aviso sin peligro, práctica corta, desafío y descanso con objetos.

   | Parte | Escena | Novedad |
   | --- | --- | --- |
   | 1. Arranque | Ciudad, azul | Pilares y primeros objetos |
   | 2. Cacería | Fábrica, rojo | Pilares móviles y enemigos |
   | 3. Vacío | Espacio, morado | Meteoritos |
   | 4. Inversión | Tormenta, verde | Sierras, gravedad invertida y velocidad |
   | 5. Núcleo | Rojo y negro | Jefe final con tres fases |

4. Cada pilar o sierra superado suma 1 punto. Tienes 5 corazones: chocar con un pilar, una sierra, un meteorito, un enemigo o el borde peligroso quita uno y da 1.5 segundos de inmunidad (el pájaro parpadea).
   - Sin corazones, pierdes hasta 10 puntos y reapareces tras 2 segundos con la salud completa. El cronómetro sigue, así la sesión siempre dura 5 minutos.
   - **Disparo:** el pájaro dispara solo, cada 0.45 segundos, con balas ilimitadas. Derrotar un enemigo suma 2 puntos. Pilares y sierras detienen las balas.
   - **Puntería:** inclina la cabeza a la izquierda para subir el pico y a la derecha para bajarlo (hasta 55°). Con la cabeza recta dispara al frente. Con teclado, usa las flechas arriba y abajo; el ángulo se mantiene al soltarlas.
   - **Curación** (corazón): recupera 1 corazón.
   - **Escudo** (azul): 6 segundos sin daño; atraviesas obstáculos y destruyes enemigos y meteoritos al tocarlos. Al terminar quedan 1.5 segundos de inmunidad.
   - **Portales:** amarillo invierte la gravedad (caes hacia arriba, el pellizco te empuja hacia abajo y el techo hace daño); azul la devuelve. Los portales naranja y celeste cambian la velocidad.
   - **Jefe** (parte 5): aparece a los 12 segundos y tiene 26 puntos de vida. Derrotarlo suma 50 puntos. Si pierdes todos los corazones, conserva el daño recibido.
5. Si la cámara no ve la mano, el juego y el cronómetro se pausan.
6. Al terminar se muestran los puntos, las veces sin corazones y si venciste al jefe. Tras 3 segundos, un pellizco vuelve al inicio.

La tecla M silencia o activa el sonido. Esc cierra el juego. El diseño de cada parte se edita en `flappypinch/game/parts.py` y los valores generales en `flappypinch/constants.py`.

## Estructura del proyecto

```text
FlappyPinch/
├── main.py              Arranque del juego
├── requirements.txt     Dependencias
├── flappypinch/         Código del juego
│   ├── constants.py     Valores ajustables
│   ├── vision/          gesture.py, webcam.py
│   ├── game/            game.py, parts.py, course.py, session.py, aiming.py
│   ├── entities/        bird.py, obstacles.py, objects.py, inventory.py, boss.py
│   ├── ui/              menu.py, background.py, effects.py
│   └── sound/           audio.py, synth.py
├── models/              Modelos de MediaPipe
├── audio/custom/        Canciones propias (no se suben a Git)
├── tools/               calibrar.py, grabar_video.py, cortar_audio.py
└── tests/               Pruebas automáticas
```

Para jugar bastan `main.py`, `requirements.txt`, `flappypinch/` y `models/`. Las carpetas `tools/` y `tests/` son de apoyo. Las herramientas se ejecutan desde la raíz, por ejemplo `python -m tools.calibrar`.

Modo sin cámara, solo con la barra espaciadora: `main.py --sin-camara`.

## Sonido

Cada etapa tiene su propia música: inicio y práctica, las cinco partes y la pantalla final. También hay efectos para choques, objetos, portales, enemigos derrotados y la caída del jefe. La música se pausa junto con el juego.

La música y los efectos son originales y se generan por código (`flappypinch/sound/synth.py`), sin archivos de terceros. Para usar audios propios, colócalos en `audio/custom/` con los nombres que indica `audio/custom/LEEME.txt`; Git los ignora. Usa solo audios que tengas permiso de usar.

Para jugar sin sonido: `main.py --sin-sonido`. Los volúmenes se ajustan en `flappypinch/constants.py`.

### Canciones propias por parte

`tools/cortar_audio.py` recorta un minuto de cada canción y lo guarda en `audio/custom/`:

```powershell
.\.venv\Scripts\python.exe -m tools.cortar_audio "C:\ruta\a\tus\canciones"
```

| Parte | Canción | Desde |
| --- | --- | --- |
| 1 | DJVI_-_Back_On_Track.ogg | 0:38 |
| 2 | DJVI_-_Back_On_Track.ogg | 1:48 |
| 3 | ToE.ogg | 0:18 |
| 4 | ToE.ogg | 2:48 |
| 5 | Deadlocked.ogg | 1:56 (la subida coincide con el jefe) |

Las canciones y los recortes **no se suben a Git**: cada computadora debe ejecutar el comando con sus propios archivos. Sin ellos suena la música generada.

## Control con la cabeza

La cabeza **solo apunta**: no mueve el pájaro. El pellizco sigue siendo el aleteo.

`flappypinch/vision/gesture.py` usa MediaPipe Face Landmarker (`models/face_landmarker.task`) sobre la misma imagen en espejo que recibe la mano. Calcula el ángulo entre el punto 10 (frente) y el 152 (mentón), en píxeles, y lo envía en `GestureState.head_tilt`:

| `head_tilt` | Significado | El pico |
| --- | --- | --- |
| `-1.0` | Cabeza inclinada 20° a la izquierda | Sube 55° |
| `0.0` | Cabeza recta | Al frente |
| `1.0` | Cabeza inclinada 20° a la derecha | Baja 55° |
| `None` | No se detecta el rostro | Vuelve al frente |

El juego aplica la zona muerta, el ángulo máximo y el suavizado. La vista previa muestra una línea celeste de la frente al mentón. La pausa depende solo de la mano. Para cambiar la sensibilidad, ajusta `HEAD_FULL_TILT_DEGREES` en `flappypinch/constants.py`.

La cara y la mano deben verse a la vez, sin que la mano tape el rostro.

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

Para usar el celular con **Camo**: instala Camo en el celular y en la PC, conéctalos (de preferencia por USB, que tiene menos retraso) y abre Camo Studio. Camo aparece como una cámara más; prueba los índices 0, 1, 2… con `python -m tools.calibrar` hasta ver la imagen del celular. Anota el índice de la computadora de la presentación.

Si aparece «Cámara no disponible», revisa los permisos de cámara de Windows y cierra otras aplicaciones que la estén usando (Zoom, Teams, la app Cámara).

## Calibrar el pellizco

```powershell
.\.venv\Scripts\python.exe -m tools.calibrar --camara 0
```

La ventana muestra la mano con sus puntos, la medida del pellizco en vivo y los dos umbrales. La línea entre pulgar e índice es amarilla cuando se puede aletear y roja cuando hay que abrir los dedos. R reinicia el contador de aleteos; Q o Esc sale.

Para probar otros umbrales sin cambiar el código: `python -m tools.calibrar --on 0.22 --off 0.38`. Cuando encuentres buenos valores, cámbialos en `flappypinch/constants.py` (`PINCH_ON`, `PINCH_OFF`).

**Prueba de aceptación:** 30 pellizcos seguidos deben dar 30 aleteos, y mantener los dedos juntos debe dar solo uno.

## Cómo funciona la detección

1. `flappypinch/vision/webcam.py` captura en un hilo y guarda solo la imagen más reciente.
2. `flappypinch/vision/gesture.py` la pone en espejo, la pasa a RGB y la envía a Hand Landmarker en modo VIDEO, en otro hilo, para que el juego no espere al modelo.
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

## Pruebas

Instala pytest una vez: `.\.venv\Scripts\python.exe -m pip install pytest`.

| Nivel | Archivo | Qué prueba | Cámara |
| --- | --- | --- | --- |
| 1. Unitarias | `tests/test_gesture.py` | Medida del pellizco, umbrales, mano ausente, límite de 500 ms | No (simulada) |
| 1. Unitarias | `tests/test_world.py`, `tests/test_session.py`, `tests/test_game.py`, `tests/test_objects.py`, `tests/test_parts.py`, `tests/test_head_and_boss.py`, `tests/test_visuals.py` | Física, colisiones, puntaje, cronómetro, niveles, estados y pausa | No (simulada) |
| 2. Con video | `tests/test_videos.py` | El modelo real de MediaPipe sobre videos con aleteos conocidos | No (video grabado) |
| 3. Manuales | `python -m tools.calibrar --prueba ...` | Prueba en vivo con distintas cámaras y luces | Sí |

```powershell
.\.venv\Scripts\python.exe -m pytest                # todo
.\.venv\Scripts\python.exe -m pytest -m "not video" # solo unitarias (rápidas)
.\.venv\Scripts\python.exe -m pytest -m video -v -s # solo videos, con detalle
```

### Grabar los videos de prueba (nivel 2)

`tools/grabar_video.py` da 3 segundos de cuenta regresiva y graba 20 segundos. Guarda `tests/videos/<nombre>.mp4` y un `.json` con los aleteos esperados. Casos recomendados:

```powershell
.\.venv\Scripts\python.exe -m tools.grabar_video pellizcos_10 --aleteos 10 --nota "10 pellizcos normales"
.\.venv\Scripts\python.exe -m tools.grabar_video mantener --aleteos 1 --nota "abrir, juntar y mantener 10 s"
.\.venv\Scripts\python.exe -m tools.grabar_video sin_pellizco --aleteos 0 --nota "mano abierta moviéndose"
.\.venv\Scripts\python.exe -m tools.grabar_video reaparece_cerrada --aleteos 1 --nota "entra cerrada, abre y pellizca 1 vez"
.\.venv\Scripts\python.exe -m tools.grabar_video cerca_lejos --aleteos 6 --nota "3 pellizcos cerca y 3 lejos"
```

Si te equivocas al contar mientras grabas, corrige `aleteos_esperados` en el `.json` o vuelve a grabar con `--sobrescribir`. Q cancela la grabación.

### Pruebas manuales (nivel 3)

Con `--prueba`, `tools/calibrar.py` añade una fila a `resultados_pruebas.csv` al salir con Q (fecha, cámara, luz, umbrales, aleteos esperados y contados, OK o FALLA):

```powershell
.\.venv\Scripts\python.exe -m tools.calibrar --prueba "30 pellizcos" --esperados 30 --luz Aula
.\.venv\Scripts\python.exe -m tools.calibrar --prueba "Dedos juntos 5 s" --esperados 1 --luz Aula
.\.venv\Scripts\python.exe -m tools.calibrar --prueba "30 pellizcos" --esperados 30 --luz "Poca luz"
.\.venv\Scripts\python.exe -m tools.calibrar --camara 1 --dispositivo "Camo USB" --prueba "30 pellizcos" --esperados 30 --luz Aula
```

El CSV se abre en Excel y sirve como tabla de resultados para el informe.
