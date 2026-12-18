"""Robot de sucursales de Mi Changuito.

Junta la ubicación de los supermercados y mayoristas de toda Argentina desde OpenStreetMap
(datos abiertos, licencia ODbL) y los guarda en data/sucursales.json, para que la app
muestre los súper cercanos a cada usuario. Corre una vez por semana.
"""
import json, unicodedata, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

CONSULTA = """[out:json][timeout:600];
area["ISO3166-1"="AR"][admin_level=2]->.ar;
(nwr["shop"~"^(supermarket|wholesale)$"](area.ar););
out center tags;"""
# palabra que aparece en el nombre o marca -> clave del súper en el robot de precios
CADENAS = [("changomas", "changomas"), ("chango mas", "changomas"), ("carrefour", "carrefour"), ("jumbo", "jumbo"),
           ("disco", "disco"), ("vea", "vea"), ("dia", "dia"), ("coto", "coto"), ("la anonima", "anonima"),
           ("libertad", "libertad"), ("cordiez", "cordiez"), ("toledo", "toledo"), ("atomo", "atomo"),
           ("super mami", "dino"), ("josimar", "josimar"), ("el nene", "elnene"), ("cooperativa obrera", "lacoope"),
           ("la coope", "lacoope"), ("luconi", "luconi"), ("caracol", "caracol"), ("makro", "makro"),
           ("diarco", "diarco"), ("vital", "vital"), ("maxiconsumo", "maxiconsumo"), ("yaguar", "yaguar")]
SALIDA = Path(__file__).resolve().parent.parent / "data" / "sucursales.json"


def limpio(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def cadena_de(nombre):
    n = f" {limpio(nombre)} "
    for palabra, clave in CADENAS:
        if f" {palabra} " in n or n.strip().startswith(palabra):
            return clave
    return None


def main():
    datos = urllib.parse.urlencode({"data": CONSULTA}).encode()
    req = urllib.request.Request("https://overpass-api.de/api/interpreter", data=datos,
                                 headers={"User-Agent": "MiChanguito/0.1 (robot de sucursales)"})
    with urllib.request.urlopen(req, timeout=900) as r:
        elementos = json.loads(r.read().decode("utf-8"))["elements"]
    sucursales = []
    for e in elementos:
        t = e.get("tags", {})
        lat = e.get("lat") or e.get("center", {}).get("lat")
        lon = e.get("lon") or e.get("center", {}).get("lon")
        nombre = t.get("brand") or t.get("name") or ""
        if not lat or not nombre:
            continue
        calle = " ".join(x for x in [t.get("addr:street", ""), t.get("addr:housenumber", "")] if x)
        sucursales.append({
            "nombre": t.get("name") or nombre,
            "cadena": cadena_de(nombre) or cadena_de(t.get("name", "")),
            "tipo": "mayorista" if t.get("shop") == "wholesale" else "supermercado",
            "lat": round(lat, 6), "lon": round(lon, 6),
            "direccion": calle, "ciudad": t.get("addr:city", ""),
        })
    ahora = datetime.now(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y %H:%M")
    SALIDA.write_text(json.dumps({"actualizado": ahora, "fuente": "OpenStreetMap (ODbL)", "sucursales": sucursales},
                                 ensure_ascii=False, separators=(",", ":")), "utf-8")
    con = sum(1 for s in sucursales if s["cadena"])
    print(f"{len(sucursales)} súper en todo el país ({con} de cadenas conocidas)")


if __name__ == "__main__":
    main()
