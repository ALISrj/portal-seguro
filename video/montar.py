"""Monta las voces sobre el video. Uso: .venv/bin/python video/montar.py [salida.mp4]

Cada entrada de CORTES es (archivo, inicio en el audio, fin en el audio, segundo del video donde empieza).
Los tiempos del audio salen de video/transcribir.py; los del video, de los cambios de pantalla.
"""
import os
import subprocess
import sys
import wave

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.join(AQUI, "portal_demo_sin_voz.mp4")
SALIDA = os.path.join(AQUI, sys.argv[1] if len(sys.argv) > 1 else "portal_demo_con_voz.mp4")

CORTES = [
    # Alex: grabo viendo el video y dijo "ya" al darle play en el inicio de cada bloque;
    # se quita el "ya" y el resto conserva su posicion respecto a esa marca.
    ("alex_bloque1.m4a", 3.08, 29.03, 1.37),
    ("alex_bloque2.m4a", 2.38, 39.36, 29.15),
    ("alex_bloque3.m4a", 2.21, 53.7, 73.17),
    ("alex_bloque4.m4a", 1.98, 39.02, 133.13),
    ("alex_bloque9.m4a", 1.7, 11.01, 355.2),
    # Bloque 5 (2:56): inyeccion SQL, fuerza bruta, sexto intento
    ("sebastian_bloque5.m4a", 0.00, 17.80, 177.5),
    ("sebastian_bloque5.m4a", 17.95, 22.85, 196.0),
    ("sebastian_bloque5.m4a", 22.90, 37.50, 209.0),
    # Bloque 6 (3:44): cookie, cierre de sesion
    ("sebastian_bloque6.m4a", 0.00, 12.65, 226.5),
    ("sebastian_bloque6.m4a", 12.70, 25.90, 240.5),
    # Bloque 7 (4:16): validacion del formulario, bitacora, desbloqueo
    ("sebastian_bloque7.m4a", 0.00, 3.50, 257.0),
    ("sebastian_bloque7.m4a", 3.55, 11.85, 261.5),
    ("sebastian_bloque7.m4a", 11.90, 19.65, 270.0),
    ("sebastian_bloque7.m4a", 19.70, 35.08, 281.0),
    ("sebastian_bloque7.m4a", 35.10, 41.30, 297.5),
    # Bloque 8 (5:15): git log, git diff, pytest
    ("sebastian_bloque8.m4a", 0.00, 13.20, 316.0),
    ("sebastian_bloque8.m4a", 13.25, 27.00, 329.5),
    ("sebastian_bloque8.m4a", 27.00, 35.90, 343.3),
    # Bloque 9 (5:55): cierre de Sebastian, despues de la frase de Alex
    ("sebastian_bloque9.m4a", 0.00, 9.70, 365.0),
]

FS = 48000


def leer(ruta):
    """Decodifica a mono 48 kHz, quita graves de fondo y normaliza el volumen a -16 LUFS."""
    crudo = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", ruta, "-af",
                            "highpass=f=80,loudnorm=I=-16:TP=-1.5:LRA=11", "-ac", "1", "-ar", str(FS),
                            "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(crudo, np.float32)


dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", VIDEO],
                           capture_output=True, text=True, check=True).stdout)
pista = np.zeros(int(dur * FS), np.float32)
audios = {}
for archivo, ini, fin, en in CORTES:
    if archivo not in audios:
        audios[archivo] = leer(os.path.join(AQUI, "voz", archivo))
    trozo = audios[archivo][int(ini * FS):int(fin * FS)].copy()
    rampa = int(0.04 * FS)
    trozo[:rampa] *= np.linspace(0, 1, rampa); trozo[-rampa:] *= np.linspace(1, 0, rampa)
    a = int(en * FS)
    trozo = trozo[:max(0, len(pista) - a)]
    pista[a:a + len(trozo)] += trozo
    print(f"  {archivo:26} {ini:6.2f}-{fin:6.2f}  ->  {en:6.1f} a {en + len(trozo) / FS:6.1f} s")
wav = os.path.join(AQUI, "voz", "_pista.wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(FS)
    w.writeframes((np.clip(pista, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-y", "-nostdin", "-loglevel", "error", "-i", VIDEO, "-i", wav, "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-movflags", "+faststart", SALIDA], check=True)
os.remove(wav)
print("listo:", SALIDA)
