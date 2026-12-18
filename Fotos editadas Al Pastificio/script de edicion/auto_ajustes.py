"""Propone ajustes base para una foto a partir de sus medidas (como un punto de
partida de Lightroom). Después se revisan a ojo y se corrigen foto por foto."""
import numpy as np
from PIL import Image, ImageOps

from lr import BANDAS, lum, peso_banda, rgb_a_hsv


def medir(img):
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((700, 700))
    a = np.asarray(img, dtype=np.float32) / 255
    L = lum(a)
    Y = 0.6 * L + 0.4 * a.max(2)
    H, S, V = rgb_a_hsv(a)
    m = {
        "medio": float(np.median(Y)),
        "p1": float(np.percentile(L, 1)),
        "p99": float(np.percentile(Y, 99)),
        "altas": float((Y > 0.90).mean()),
        "std": float(L.std()),
        "sat": float(S.mean()),
    }
    # tono de los blancos (platos, quesos): >1 = cálido, <1 = frío
    blancos = (L > 0.68) & (S < 0.22)
    if blancos.mean() > 0.005:
        w = a[blancos].mean(0)
        m["rb_blancos"] = float(w[0] / (w[2] + 1e-6))
        m["g_blancos"] = float(w[1] / ((w[0] + w[2]) / 2 + 1e-6))
    # cuánto hay de cada color, y cuánto está "al límite" (neón)
    for nombre, c in BANDAS.items():
        p = peso_banda(H, c) * (S > 0.15)
        m["hay_" + nombre] = float(p.mean())
        m["neon_" + nombre] = float((p * (S > 0.88) * (V > 0.55)).mean())
    return m


def proponer(img):
    m = medir(img)
    aj = {"textura": 12, "claridad": 8, "vineta": -8, "hsl": {}}
    # Exposición: solo si sobra o falta luz de verdad
    if m["medio"] > 0.60:
        aj["exposicion"] = -round(min((m["medio"] - 0.56) * 1.1, 0.30), 2)
    elif m["medio"] < 0.40:
        aj["exposicion"] = round(min((0.44 - m["medio"]) * 1.3, 0.35), 2)
    # Luces altas: más corrección cuanta más zona clara hay
    aj["luces"] = -int(np.clip(15 + m["altas"] * 120, 15, 50))
    aj["blancos"] = 10 if m["p99"] < 0.93 else 4
    # Negros: si están lavados, se afirman
    aj["negros"] = -int(np.clip(8 + m["p1"] * 300, 8, 25))
    aj["sombras"] = 6
    # Contraste: más si la foto es plana
    aj["contraste"] = int(np.clip(12 + (0.24 - m["std"]) * 120, 10, 30))
    # Intensidad: más si la foto está pálida, poco si ya es muy colorida
    aj["intensidad"] = int(np.clip(10 + (0.50 - m["sat"]) * 80, 4, 25))
    # Balance de blancos: blancos ligeramente cálidos (rb ~1.05) y sin verde/magenta
    if "rb_blancos" in m:
        aj["temp"] = int(np.clip((1.05 - m["rb_blancos"]) * 90, -15, 15))
        aj["tinte"] = int(np.clip((m["g_blancos"] - 1.0) * 150, -10, 10))
    # Colores al límite: se les da tono y profundidad en vez de apagarlos
    if m["neon_naranja"] + m["neon_rojo"] > 0.01:
        aj["hsl"]["naranja"] = (-8, 0, -6)
        aj["hsl"]["rojo"] = (-3, 6, -6)
    if m["neon_amarillo"] > 0.01:
        aj["hsl"]["amarillo"] = (-6, -12, 0)
    if m["hay_verde"] > 0.04:
        aj["hsl"]["verde"] = (6, 8, -6)
    return aj, m
