"""Arma el catálogo liviano que usa la app (app/catalogo.json) a partir de los precios del robot,
y descarga las fotos de los productos que se pueden comparar en hojas de miniaturas (app/fotos/hojaN.jpg)."""
import io, json, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
NOMBRES = {"vea": "Vea", "changomas": "ChangoMás", "dia": "Día", "carrefour": "Carrefour", "cordiez": "Cordiez",
           "jumbo": "Jumbo", "disco": "Disco", "toledo": "Toledo", "josimar": "Josimar", "elnene": "El Nene",
           "libertad": "Libertad", "atomo": "Átomo", "dino": "Super Mami / Dino", "lacoope": "La Coope", "anonima": "La Anónima"}
BASE = ["vea", "changomas", "dia", "carrefour", "cordiez"]
# data/cadenas.json lo escribe el robot de avisos: cadenas con sucursales en las provincias donde hay usuarios
_extra = json.loads((RAIZ / "data" / "cadenas.json").read_text("utf-8")).get("cadenas", []) if (RAIZ / "data" / "cadenas.json").exists() else []
SUPERS = {c: NOMBRES[c] for c in BASE + [c for c in _extra if c in NOMBRES and c not in BASE]
          if (RAIZ / "data" / f"{c}.json").exists()}
LADO, COLS, POR_HOJA = 176, 5, 25


def foto(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (MiChanguito catalogo)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            im = Image.open(io.BytesIO(r.read())).convert("RGB")
        im.thumbnail((LADO, LADO))
        fondo = Image.new("RGB", (LADO, LADO), "white")
        fondo.paste(im, ((LADO - im.width) // 2, (LADO - im.height) // 2))
        return fondo
    except Exception:
        return None


def main():
    junt, act = {}, {}
    for clave in SUPERS:
        d = json.loads((RAIZ / "data" / f"{clave}.json").read_text("utf-8"))
        act[clave] = d["actualizado"]
        for ean, p in d["productos"].items():
            x = junt.setdefault(ean, {"n": p["nombre"], "b": p["marca"], "r": p["rubro"], "u": p.get("unidad", "unidad"), "f": p["foto"], "p": {}})
            oferta = next((o for o in p["ofertas"] if len(o) < 40), "")
            x["p"][clave] = [round(p["precio"], 2), round(p["precio_lista"], 2), oferta]
    prods = sorted(junt.items(), key=lambda kv: (-len(kv[1]["p"]), kv[1]["r"], kv[1]["n"]))
    comparables = [kv for kv in prods if len(kv[1]["p"]) >= 2]
    carpeta = RAIZ / "app" / "fotos"
    carpeta.mkdir(parents=True, exist_ok=True)
    for viejo in carpeta.glob("hoja*.jpg"):
        viejo.unlink()
    with ThreadPoolExecutor(16) as pool:
        imagenes = list(pool.map(lambda kv: foto(kv[1]["f"]) if kv[1]["f"] else None, comparables))
    pos = 0
    hoja = None
    for (ean, x), im in zip(comparables, imagenes):
        if im is None:
            continue
        h, i = divmod(pos, POR_HOJA)
        if i == 0:
            if hoja:
                hoja.save(carpeta / f"hoja{h - 1}.jpg", quality=74)
            hoja = Image.new("RGB", (LADO * COLS, LADO * (POR_HOJA // COLS)), "white")
        hoja.paste(im, ((i % COLS) * LADO, (i // COLS) * LADO))
        x["s"] = [h, i]
        pos += 1
    if hoja:
        hoja.save(carpeta / f"hoja{(pos - 1) // POR_HOJA}.jpg", quality=74)
    salida = {"actualizado": act, "supers": SUPERS, "lado": LADO, "cols": COLS,
              "productos": [dict(e=ean, **{k: v for k, v in x.items() if k != "f"}) for ean, x in prods]}
    from enriquecer import enriquecer; enriquecer(salida)
    import shutil; shutil.copy(RAIZ / "data" / "promos.json", RAIZ / "app" / "promos.json")
    (RAIZ / "app" / "catalogo.json").write_text(json.dumps(salida, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"{len(prods)} productos en el catálogo, {len(comparables)} comparables, {pos} con foto en {(pos + POR_HOJA - 1) // POR_HOJA} hojas")


if __name__ == "__main__":
    main()
