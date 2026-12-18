"""Editor con controles al estilo Lightroom (Revelar).

Cada foto recibe su propio diccionario de ajustes, en las mismas escalas que
Lightroom (-100..100, exposición en pasos):
  temp, tinte, exposicion, contraste, luces, sombras, blancos, negros,
  textura, claridad, intensidad, saturacion,
  hsl = {"rojo": (tono, sat, lum), "naranja": ..., "amarillo": ..., "verde": ...,
         "aguamarina": ..., "azul": ..., "morado": ..., "magenta": ...},
  vineta
"""
import numpy as np
from PIL import Image, ImageFilter, ImageOps

BANDAS = {"rojo": 0, "naranja": 30, "amarillo": 60, "verde": 120,
          "aguamarina": 180, "azul": 230, "morado": 275, "magenta": 320}


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def a_lineal(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def a_srgb(c):
    c = np.clip(c, 0, None)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def desenfoque(L, radio):
    h, w = L.shape
    im = Image.fromarray(L.astype(np.float32), mode="F")
    peq = im.resize((max(2, int(w / radio)), max(2, int(h / radio))), Image.BOX)
    return np.asarray(peq.resize((w, h), Image.BICUBIC), dtype=np.float32)


def rgb_a_hsv(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(2), a.min(2)
    d = mx - mn + 1e-8
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    h = np.where(mx - mn < 1e-6, 0, h)
    s = np.where(mx > 0, (mx - mn) / (mx + 1e-8), 0)
    return h, s, mx


def hsv_a_rgb(h, s, v):
    h = (h % 360) / 60
    i = np.floor(h).astype(int) % 6
    f = h - np.floor(h)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    sel = [i == k for k in range(6)]
    r = np.select(sel, [v, q, p, p, t, v])
    g = np.select(sel, [t, v, v, q, p, p])
    b = np.select(sel, [p, p, t, v, v, q])
    return np.stack([r, g, b], -1)


def peso_banda(h, centro, ancho=32):
    d = np.abs(((h - centro + 180) % 360) - 180)
    return smooth(1 - d / ancho)


def revelar(img, aj, lado_max=None):
    img = ImageOps.exif_transpose(img).convert("RGB")
    if lado_max and max(img.size) > lado_max:
        img.thumbnail((lado_max, lado_max), Image.LANCZOS)
    a = np.asarray(img, dtype=np.float32) / 255
    h, w = a.shape[:2]
    g = aj.get

    # --- Balance de blancos (en luz lineal) ---
    lin = a_lineal(a)
    t, ti = g("temp", 0) / 100, g("tinte", 0) / 100
    lin = lin * np.array([1 + 0.18 * t + 0.04 * ti, 1 - 0.10 * ti, 1 - 0.22 * t + 0.04 * ti])
    # --- Exposición ---
    lin = lin * 2 ** g("exposicion", 0)
    a = a_srgb(lin)

    # --- Luces / sombras / blancos / negros (por zonas de luminancia, suavizadas) ---
    Y = np.clip(0.6 * lum(a) + 0.4 * a.max(2), 0, 1.5)
    Yb = 0.6 * Y + 0.4 * desenfoque(Y, max(w, h) * 0.01)     # máscara suave, sin halos
    m_luces = smooth((Yb - 0.45) / 0.45)
    m_sombras = 1 - smooth(Yb / 0.5)
    m_blancos = smooth((Yb - 0.75) / 0.25)
    m_negros = 1 - smooth(Yb / 0.22)
    dY = (g("luces", 0) / 100 * 0.30 * m_luces * Y
          + g("sombras", 0) / 100 * 0.25 * m_sombras * (1 - Y) * 0.8
          + g("blancos", 0) / 100 * 0.15 * m_blancos
          + g("negros", 0) / 100 * 0.10 * m_negros)
    Y2 = np.clip(Y + dY, 0, 1.2)
    a = a * ((Y2 + 1e-4) / (Y + 1e-4))[..., None]
    a = a / np.maximum(a.max(2, keepdims=True), 1.0)

    # --- Contraste (curva por canal: como Lightroom, aviva el color) ---
    c = g("contraste", 0) / 100
    if c:
        x = a - 0.5
        a = np.clip(0.5 + x + 0.9 * c * x * (1 - 4 * x * x), 0, 1)   # negro y blanco fijos

    # --- Claridad y textura (contraste local) ---
    L = lum(a)
    for clave, radio, k in (("claridad", 0.02, 0.45), ("textura", 0.004, 0.35)):
        v = g(clave, 0) / 100
        if v:
            base = desenfoque(L, max(w, h) * radio)
            medios = np.clip(1 - np.abs(L - 0.5) * 1.6, 0, 1) if clave == "claridad" else 1
            L2 = L + k * v * (L - base) * medios
            a = a * ((np.clip(L2, 0, 1) + 1e-4) / (L + 1e-4))[..., None]
            a = a / np.maximum(a.max(2, keepdims=True), 1.0)
            L = lum(a)

    # --- HSL por color ---
    H, S, V = rgb_a_hsv(np.clip(a, 0, 1))
    dH = np.zeros_like(H); fS = np.ones_like(S); fV = np.ones_like(V)
    for nombre, (th, ts, tl) in g("hsl", {}).items():
        p = peso_banda(H, BANDAS[nombre], g("ancho_hsl", 32)) * smooth(S / g("umbral_hsl", 0.12))
        dH += p * th * 0.30
        fS *= 1 + p * ts / 100
        fV *= 1 + p * tl / 100 * 0.45
    H = H + dH
    # --- Intensidad (protege lo ya saturado y tonos de piel) y saturación ---
    vib = g("intensidad", 0) / 100
    fS *= 1 + vib * 0.6 * (1 - S) ** 1.4
    fS *= 1 + g("saturacion", 0) / 100 * 0.8
    S = np.clip(S * fS, 0, 1)
    V = np.clip(V * fV, 0, 1)
    a = hsv_a_rgb(H, S, V)

    # --- Viñeta ---
    vn = g("vineta", 0) / 100
    if vn:
        yy, xx = np.mgrid[0:h, 0:w]
        r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
        a = a * (1 + vn * 0.5 * smooth((r - 0.55) / 0.85))[..., None]

    out = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    return out.filter(ImageFilter.UnsharpMask(radius=1.0, percent=25, threshold=3))
