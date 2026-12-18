"""Edita una tanda de fotos, cada una con sus propios ajustes.

Uso: python -I editar_tanda.py <nombre_tanda> <archivo1> [archivo2 ...]
  (archivos relativos a media/, p. ej. "fotos platos/sopa-tomate.jpeg")
Los ajustes de cada foto = propuesta automática + correcciones manuales
guardadas en ajustes_manual.json. Todo queda registrado en ajustes.json.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auto_ajustes import proponer  # noqa: E402
from lr import revelar  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
MEDIA = r"C:\Users\micha\Desktop\Alpastificioweb\media"
DESTINO = r"C:\Users\micha\Desktop\Fotos editadas Al Pastificio"
BURRATA_ORIGINAL = r"C:\Users\micha\AppData\Local\Temp\claude\155715f65897d66a\d180e044-40f7-4e15-a2f2-b7248ef8f853\images\5.jpg"
FUENTE_ESPECIAL = {"queso-burrata.jpeg": BURRATA_ORIGINAL, "entradas.jpeg": BURRATA_ORIGINAL}


def cargar(p):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def fusionar(base, manual):
    aj = dict(base)
    for k, v in manual.items():
        if k == "hsl":
            h = dict(aj.get("hsl", {}))
            h.update({c: tuple(x) for c, x in v.items()})
            aj["hsl"] = h
        else:
            aj[k] = v
    return aj


def main():
    tanda, archivos = sys.argv[1], sys.argv[2:]
    manual = cargar(os.path.join(AQUI, "ajustes_manual.json"))
    registro_p = os.path.join(AQUI, "ajustes.json")
    registro = cargar(registro_p)
    hoja = []
    for rel in archivos:
        sub, nombre = os.path.split(rel)
        fuente = FUENTE_ESPECIAL.get(nombre, os.path.join(MEDIA, rel))
        antes = ImageOps.exif_transpose(Image.open(fuente)).convert("RGB")
        base, med = proponer(antes)
        aj = fusionar(base, manual.get(nombre, {}))
        despues = revelar(antes, aj, lado_max=1600)
        out_dir = os.path.join(DESTINO, sub)
        os.makedirs(out_dir, exist_ok=True)
        despues.save(os.path.join(out_dir, nombre), quality=92, optimize=True, progressive=True, subsampling=0)
        registro[rel] = aj
        # comparación individual
        alto = 800
        a = antes.resize((round(antes.width * alto / antes.height), alto), Image.LANCZOS)
        b = despues.resize((round(despues.width * alto / despues.height), alto), Image.LANCZOS)
        c = Image.new("RGB", (a.width + b.width + 12, alto), "white")
        c.paste(a, (0, 0)); c.paste(b, (a.width + 12, 0))
        comp_dir = os.path.join(DESTINO, "comparacion antes y despues")
        os.makedirs(comp_dir, exist_ok=True)
        c.save(os.path.join(comp_dir, ("categoria - " if sub == "categorias" else "") + nombre), quality=86)
        hoja.append((nombre, a, b))
        print(f"ok {nombre:34s} medio={med['medio']:.2f} sat={med['sat']:.2f} ->", {k: v for k, v in aj.items() if k != 'hsl'}, aj.get("hsl"))
    json.dump(registro, open(registro_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # hojas de revisión (4 pares por hoja)
    T = 360
    for k in range(0, len(hoja), 4):
        trozo = hoja[k:k + 4]
        s = Image.new("RGB", (2 * (2 * T + 10) + 20, 2 * (T + 22)), "white")
        d = ImageDraw.Draw(s)
        for i, (n, a, b) in enumerate(trozo):
            x = (i % 2) * (2 * T + 30); y = (i // 2) * (T + 22)
            s.paste(ImageOps.fit(a, (T, T)), (x, y)); s.paste(ImageOps.fit(b, (T, T)), (x + T + 6, y))
            d.text((x, y + T + 4), n, fill="black")
        s.save(os.path.join(AQUI, f"rev_{tanda}_{k // 4}.jpg"), quality=88)


if __name__ == "__main__":
    main()
