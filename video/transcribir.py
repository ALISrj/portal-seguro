"""Transcribe los audios de video/voz con marcas de tiempo por frase (para sincronizar con el video)."""
import glob, json, os, subprocess, sys

import numpy as np
from faster_whisper import WhisperModel

AQUI = os.path.dirname(os.path.abspath(__file__))
modelo = WhisperModel("small", device="cpu", compute_type="int8")
res = {}
for ruta in sorted(glob.glob(os.path.join(AQUI, "voz", sys.argv[1] if len(sys.argv) > 1 else "*.m4a"))):
    crudo = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", ruta, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    segs, _ = modelo.transcribe(np.frombuffer(crudo, np.float32), language="es", word_timestamps=True, vad_filter=True)
    palabras = [(round(w.start, 2), round(w.end, 2), w.word.strip()) for s in segs for w in s.words]
    res[os.path.basename(ruta)] = palabras
    print("\n==", os.path.basename(ruta))
    frase, ini = [], None
    for a, b, p in palabras:
        if ini is None: ini = a
        frase.append(p)
        if p[-1:] in ".?!:":
            print(f"  {ini:6.2f}-{b:6.2f}  {' '.join(frase)}"); frase, ini = [], None
    if frase: print(f"  {ini:6.2f}-{palabras[-1][1]:6.2f}  {' '.join(frase)}")
json.dump(res, open(os.path.join(AQUI, "voz", "transcripcion.json"), "w"), ensure_ascii=False)
