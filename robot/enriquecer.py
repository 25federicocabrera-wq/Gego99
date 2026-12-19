"""Agrega al catálogo de la app: tipo de producto, historial de precios y sucursales cercanas.
Se corre al final de catalogo.py, y también solo (python robot/enriquecer.py)."""
import json, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CADENAS_APP = {"vea", "changomas", "dia", "carrefour", "cordiez"}


def tipos():
    """EAN -> último tramo de la categoría de la tienda (ej. 'Yerba', 'Leches')."""
    t = {}
    for f in (RAIZ / "data").glob("*.json"):
        try:
            d = json.loads(f.read_text("utf-8"))
        except Exception:
            continue
        for ean, p in (d.get("productos") or {}).items() if isinstance(d, dict) else []:
            cat = [x for x in str(p.get("categoria") or "").split("/") if x]
            if cat and ean not in t:
                t[ean] = cat[-1]
    return t


def historial(productos):
    """Guarda el precio más bajo de cada día (solo cambios) y devuelve la variación del último mes."""
    ruta = RAIZ / "data" / "historial.json"
    try:
        h = json.loads(ruta.read_text("utf-8"))
    except Exception:
        h = {}
    hoy = (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).date()
    dia = (hoy - datetime.date(2026, 1, 1)).days
    var = {}
    for p in productos:
        if len(p["p"]) < 2:
            continue
        precio = round(min(v[0] for v in p["p"].values()))
        serie = h.setdefault(p["e"], [])
        if not serie or serie[-1][1] != precio:
            if serie and serie[-1][0] == dia:
                serie[-1][1] = precio
            else:
                serie.append([dia, precio])
        serie[:] = [x for x in serie if x[0] >= dia - 120] or serie[-1:]
        # precio de hace ~30 días (el último registrado antes de esa fecha)
        viejo = [x for x in serie if x[0] <= dia - 30]
        if viejo and serie[0][0] <= dia - 7:
            antes = viejo[-1][1]
        elif serie[0][0] <= dia - 7:
            antes = serie[0][1]
        else:
            continue
        if antes:
            cambio = round((precio - antes) / antes * 100)
            if abs(cambio) >= 3:
                var[p["e"]] = cambio
    ruta.write_text(json.dumps(h, separators=(",", ":")), "utf-8")
    return var


def sucursales():
    try:
        d = json.loads((RAIZ / "data" / "sucursales.json").read_text("utf-8"))
    except Exception:
        return
    out = [[s["cadena"], round(s["lat"], 5), round(s["lon"], 5), s.get("direccion") or "", s.get("ciudad") or ""]
           for s in d.get("sucursales", []) if s.get("cadena") in CADENAS_APP and s.get("lat") and s.get("lon")]
    (RAIZ / "app" / "sucursales.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"{len(out)} sucursales para la app")


def enriquecer(salida):
    t = tipos()
    for p in salida["productos"]:
        if p["e"] in t:
            p["c"] = t[p["e"]]
    var = historial(salida["productos"])
    for p in salida["productos"]:
        if p["e"] in var:
            p["h"] = var[p["e"]]
    sucursales()
    print(f"tipos: {sum('c' in p for p in salida['productos'])}, con variación de precio: {len(var)}")
    return salida


if __name__ == "__main__":
    ruta = RAIZ / "app" / "catalogo.json"
    salida = json.loads(ruta.read_text("utf-8"))
    enriquecer(salida)
    ruta.write_text(json.dumps(salida, ensure_ascii=False, separators=(",", ":")), "utf-8")
