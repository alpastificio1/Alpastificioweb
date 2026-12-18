import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lr import lum, revelar  # noqa: E402

SRC = r"C:\Users\micha\AppData\Local\Temp\claude\155715f65897d66a\d180e044-40f7-4e15-a2f2-b7248ef8f853\images\5.jpg"
DEST = r"C:\Users\micha\Desktop\Fotos editadas Al Pastificio\prueba burrata"
SP = os.path.dirname(os.path.abspath(__file__))

# Ajustes elegidos mirando esta foto:
# - luz sobrante solo en luces (pan, burrata, aceite) -> Luces/Blancos abajo
# - le falta profundidad (aspecto plano del celular) -> Contraste y Negros
# - tomates "fosforescentes" naranja -> más rojos y profundos, no menos color
# - aceite amarillo neón -> amarillo algo más dorado
# - rúcula -> verde más rico
AJUSTES = {
    "temp": 4, "tinte": 2,
    "exposicion": -0.08,
    "contraste": 25,
    "luces": -30, "sombras": 6, "blancos": 10, "negros": -16,
    "textura": 14, "claridad": 10,
    "intensidad": 12, "saturacion": 0,
    "hsl": {
        "rojo": (-4, 8, -6),
        "naranja": (-10, 4, -6),
        "amarillo": (-8, -14, 0),
        "verde": (8, 10, -8),
    },
    "vineta": -10,
}


def medir(im):
    a = np.asarray(im, dtype=np.float32) / 255
    mx, mn = a.max(2), a.min(2)
    return np.median(lum(a)), ((mx - mn) / (mx + 1e-6)).mean(), (mx >= 0.995).mean() * 100


orig = ImageOps.exif_transpose(Image.open(SRC)).convert("RGB")
out = revelar(Image.open(SRC), AJUSTES)
for viejo in ("1 suave.jpg", "2 media.jpg", "3 marcada.jpg"):
    p = os.path.join(DEST, viejo)
    if os.path.exists(p):
        os.remove(p)
out.save(os.path.join(DEST, "editada.jpg"), quality=95, subsampling=0)
for n, im in (("original", orig), ("editada", out)):
    m, s, c = medir(im)
    print(f"{n:9s} brillo medio {m:.3f}  saturación {s:.3f}  zonas quemadas {c:.2f}%")

W, H = 600, 800
s = Image.new("RGB", (2 * W + 12, H), "white")
s.paste(orig.resize((W, H), Image.LANCZOS), (0, 0))
s.paste(out.resize((W, H), Image.LANCZOS), (W + 12, 0))
s.save(os.path.join(DEST, "comparacion.jpg"), quality=90)
s.save(os.path.join(SP, "burrata_comp.jpg"), quality=90)
crop = (500, 850, 1300, 1550)
d = Image.new("RGB", (2 * 500 + 12, 440), "white")
d.paste(orig.crop(crop).resize((500, 440), Image.LANCZOS), (0, 0))
d.paste(out.crop(crop).resize((500, 440), Image.LANCZOS), (512, 0))
d.save(os.path.join(SP, "burrata_det.jpg"), quality=90)
