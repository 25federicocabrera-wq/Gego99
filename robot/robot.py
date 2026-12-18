"""Robot de precios de Mi Changuito.

Lee las tiendas online públicas de cada súper (catálogo VTEX) y guarda
nombre, marca, código de barras, foto, precio y ofertas en data/precios.json.
Corre solo todos los días con GitHub Actions (.github/workflows/robot.yml).
"""
import json, re, time, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

SUPERS = {
    "vea": {"nombre": "Vea", "url": "https://www.vea.com.ar"},
    "dia": {"nombre": "Día", "url": "https://diaonline.supermercadosdia.com.ar"},
    "changomas": {"nombre": "ChangoMás", "url": "https://www.masonline.com.ar"},
}
# Primera categoría: lácteos. Para sumar más, agregar palabras acá.
BUSQUEDAS = ["leche", "yogur", "manteca", "queso crema", "queso", "dulce de leche", "crema de leche"]
CATEGORIAS_OK = ["lácteos", "lacteos", "leches", "quesos", "dulce de leche", "cremas", "yogur"]
OFERTA = re.compile(r"\d+\s*x\s*\d+|2do|segunda|\d+\s*%", re.I)
POR_PAGINA = 50
MAX_POR_BUSQUEDA = 200
ARCHIVO = Path(__file__).resolve().parent.parent / "data" / "precios.json"
AR = timezone(timedelta(hours=-3))


def pedir(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (MiChanguito robot de precios)", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def es_lacteo(prod):
    cats = " ".join(prod.get("categories", [])).lower()
    return any(c in cats for c in CATEGORIAS_OK)


def leer_super(clave, base):
    productos = {}
    for termino in BUSQUEDAS:
        for desde in range(0, MAX_POR_BUSQUEDA, POR_PAGINA):
            url = f"{base}/api/catalog_system/pub/products/search?ft={urllib.parse.quote(termino)}&_from={desde}&_to={desde + POR_PAGINA - 1}"
            lista = pedir(url)
            time.sleep(1)  # leer despacio, sin saturar la página del súper
            if not lista:
                break
            for prod in lista:
                if not es_lacteo(prod) or not prod.get("items"):
                    continue
                item = prod["items"][0]
                ean = (item.get("ean") or "").strip()
                vendedor = (item.get("sellers") or [{}])[0]
                oferta = vendedor.get("commertialOffer", {})
                precio = oferta.get("Price") or 0
                if not ean or not precio or not oferta.get("IsAvailable", True):
                    continue
                lista_precio = oferta.get("PriceWithoutDiscount") or precio
                textos = [t.get("Name", "") for t in oferta.get("Teasers", []) + oferta.get("PromotionTeasers", [])]
                textos += [n for n in prod.get("productClusters", {}).values() if OFERTA.search(n)]
                fotos = item.get("images") or []
                productos[ean] = {
                    "nombre": prod.get("productName", "").strip(),
                    "marca": prod.get("brand", "").strip(),
                    "foto": fotos[0]["imageUrl"] if fotos else "",
                    "categoria": (prod.get("categories") or [""])[0],
                    "precio": precio,
                    "precio_lista": max(lista_precio, precio),
                    "ofertas": sorted(set(t.strip() for t in textos if t.strip()))[:4],
                    "link": prod.get("link", ""),
                }
            if len(lista) < POR_PAGINA:
                break
    return productos


def main():
    anterior = json.loads(ARCHIVO.read_text("utf-8")) if ARCHIVO.exists() else {"supers": {}}
    salida = {"actualizado": datetime.now(AR).strftime("%d/%m/%Y %H:%M"), "supers": {}}
    for clave, s in SUPERS.items():
        try:
            prods = leer_super(clave, s["url"])
            salida["supers"][clave] = {"nombre": s["nombre"], "fuente": s["url"], "actualizado": salida["actualizado"], "productos": prods}
            print(f"{s['nombre']}: {len(prods)} productos")
        except Exception as e:  # si un súper falla, se conservan sus datos de ayer
            print(f"{s['nombre']}: ERROR {e}. Se mantienen los datos anteriores.")
            if clave in anterior.get("supers", {}):
                salida["supers"][clave] = anterior["supers"][clave]
    ARCHIVO.parent.mkdir(exist_ok=True)
    ARCHIVO.write_text(json.dumps(salida, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main()
