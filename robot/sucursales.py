"""Robot de sucursales de Mi Changuito.

Junta la ubicación de los supermercados y mayoristas de toda Argentina desde OpenStreetMap
(datos abiertos, licencia ODbL) y los guarda en data/sucursales.json, para que la app
muestre los súper cercanos a cada usuario. Corre una vez por semana.
"""
import json, time, unicodedata, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

PROVINCIAS = {"A": "Salta", "B": "Buenos Aires", "C": "CABA", "D": "San Luis", "E": "Entre Ríos", "F": "La Rioja",
              "G": "Santiago del Estero", "H": "Chaco", "J": "San Juan", "K": "Catamarca", "L": "La Pampa",
              "M": "Mendoza", "N": "Misiones", "P": "Formosa", "Q": "Neuquén", "R": "Río Negro", "S": "Santa Fe",
              "T": "Tucumán", "U": "Chubut", "V": "Tierra del Fuego", "W": "Corrientes", "X": "Córdoba",
              "Y": "Jujuy", "Z": "Santa Cruz"}
CONSULTA = """[out:json][timeout:300];
area["ISO3166-2"="AR-{cod}"]->.p;
(nwr["shop"~"^(supermarket|wholesale)$"](area.p););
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
        if f" {palabra} " in n:
            return clave
    return None


def consultar(cod):
    datos = urllib.parse.urlencode({"data": CONSULTA.replace("{cod}", cod)}).encode()
    servidores = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
                  "https://overpass.private.coffee/api/interpreter"]
    for intento in range(6):  # si un servidor está saturado, se prueba otro después de esperar
        url = servidores[intento % len(servidores)]
        try:
            req = urllib.request.Request(url, data=datos, headers={"User-Agent": "MiChanguito/0.1 (robot de sucursales)"})
            with urllib.request.urlopen(req, timeout=400) as r:
                return json.loads(r.read().decode("utf-8"))["elements"]
        except Exception as e:
            print(f"  {url}: {e}. Reintento en 30 segundos.")
            time.sleep(30)
    return None


def main():
    anterior = json.loads(SALIDA.read_text("utf-8"))["sucursales"] if SALIDA.exists() else []
    sucursales = []
    for cod, prov in PROVINCIAS.items():
        elementos = consultar(cod)
        if elementos is None:  # si una provincia falla, quedan sus datos de la vez anterior
            viejas = [s for s in anterior if s.get("provincia") == prov]
            sucursales += viejas
            print(f"{prov}: sin respuesta, se mantienen {len(viejas)} súper anteriores")
            continue
        n = 0
        for e in elementos:
            t = e.get("tags", {})
            lat = e.get("lat") or e.get("center", {}).get("lat")
            lon = e.get("lon") or e.get("center", {}).get("lon")
            nombre = t.get("brand") or t.get("name") or ""
            if not lat or not nombre:
                continue
            calle = " ".join(x for x in [t.get("addr:street", ""), t.get("addr:housenumber", "")] if x)
            sucursales.append({"nombre": t.get("name") or nombre,
                               "cadena": cadena_de(nombre) or cadena_de(t.get("name", "")),
                               "tipo": "mayorista" if t.get("shop") == "wholesale" else "supermercado",
                               "lat": round(lat, 6), "lon": round(lon, 6), "direccion": calle,
                               "ciudad": t.get("addr:city", ""), "provincia": prov})
            n += 1
        print(f"{prov}: {n} súper")
        time.sleep(10)  # pausa entre provincias para no saturar el servidor
    ahora = datetime.now(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y %H:%M")
    SALIDA.write_text(json.dumps({"actualizado": ahora, "fuente": "OpenStreetMap (ODbL)", "sucursales": sucursales},
                                 ensure_ascii=False, separators=(",", ":")), "utf-8")
    con = sum(1 for s in sucursales if s["cadena"])
    print(f"Total: {len(sucursales)} súper en todo el país ({con} de cadenas conocidas)")


if __name__ == "__main__":
    main()
