"""Robot de precios de Mi Changuito.

Lee las tiendas online públicas de cada súper (catálogo VTEX) y guarda, por súper,
nombre, marca, código de barras, foto, precio y ofertas en data/<super>.json.
Corre solo todos los días a las 8:30 con GitHub Actions (.github/workflows/robot.yml).
Para sumar un súper: agregarlo en SUPERS. Para sumar productos: agregar palabras en BUSQUEDAS.
"""
import json, re, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from pathlib import Path

SUPERS = {
    "vea": ("Vea", "https://www.vea.com.ar"),
    "dia": ("Día", "https://diaonline.supermercadosdia.com.ar"),
    "changomas": ("ChangoMás", "https://www.masonline.com.ar"),
    "jumbo": ("Jumbo", "https://www.jumbo.com.ar"),
    "disco": ("Disco", "https://www.disco.com.ar"),
    "carrefour": ("Carrefour", "https://www.carrefour.com.ar"),
    "libertad": ("Libertad", "https://www.hiperlibertad.com.ar"),
}
BUSQUEDAS = {
    "Lácteos": ["leche", "yogur", "manteca", "queso crema", "queso", "dulce de leche", "crema de leche", "postre", "huevos"],
    "Almacén": ["yerba", "café", "té", "mate cocido", "azúcar", "edulcorante", "arroz", "fideos", "harina", "aceite",
                "galletitas", "pan lactal", "tomate triturado", "puré de tomate", "arvejas", "atún", "mayonesa",
                "ketchup", "mostaza", "sal", "polenta", "lentejas", "cacao", "mermelada", "cereales", "caldo",
                "sopa", "vinagre", "alfajor", "chocolate", "snacks", "pan rallado", "levadura"],
    "Bebidas": ["gaseosa", "agua mineral", "agua saborizada", "jugo", "cerveza", "vino", "fernet", "soda", "bebida isotónica"],
    "Limpieza": ["detergente", "lavandina", "jabón en polvo", "jabón líquido ropa", "suavizante", "limpiador",
                 "desodorante de ambiente", "papel higiénico", "rollo de cocina", "servilletas", "bolsas de residuos", "esponja"],
    "Perfumería": ["shampoo", "acondicionador", "jabón de tocador", "pasta dental", "cepillo de dientes",
                   "desodorante", "pañales", "toallitas húmedas", "toallas femeninas", "protector solar", "afeitadora"],
}
OFERTA = re.compile(r"\d+\s*x\s*\d+|2do|segunda|\d+\s*%", re.I)
POR_PAGINA = 50
MAX_POR_BUSQUEDA = 100
CARPETA = Path(__file__).resolve().parent.parent / "data"
AR = timezone(timedelta(hours=-3))


def pedir(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (MiChanguito robot de precios)", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def leer_super(base):
    productos, fallas = {}, 0
    for rubro, palabras in BUSQUEDAS.items():
        for termino in palabras:
            for desde in range(0, MAX_POR_BUSQUEDA, POR_PAGINA):
                url = f"{base}/api/catalog_system/pub/products/search?ft={urllib.parse.quote(termino)}&_from={desde}&_to={desde + POR_PAGINA - 1}"
                try:
                    lista = pedir(url)
                except Exception:
                    fallas += 1
                    if fallas > 15:
                        raise
                    break
                finally:
                    time.sleep(1)  # leer despacio, sin saturar la página del súper
                if not lista:
                    break
                for prod in lista:
                    if not prod.get("items"):
                        continue
                    item = prod["items"][0]
                    ean = (item.get("ean") or "").strip()
                    oferta = (item.get("sellers") or [{}])[0].get("commertialOffer", {})
                    precio = oferta.get("Price") or 0
                    if not ean or not precio or not oferta.get("IsAvailable", True) or ean in productos:
                        continue
                    textos = [t.get("Name", "") for t in oferta.get("Teasers", []) + oferta.get("PromotionTeasers", [])]
                    textos += [n for n in prod.get("productClusters", {}).values() if OFERTA.search(n)]
                    fotos = item.get("images") or []
                    productos[ean] = {
                        "nombre": prod.get("productName", "").strip(),
                        "marca": prod.get("brand", "").strip(),
                        "rubro": rubro,
                        "categoria": (prod.get("categories") or [""])[0],
                        "foto": fotos[0]["imageUrl"] if fotos else "",
                        "precio": precio,
                        "precio_lista": max(oferta.get("PriceWithoutDiscount") or precio, precio),
                        "ofertas": sorted(set(t.strip() for t in textos if t.strip()))[:4],
                        "link": prod.get("link", ""),
                    }
                if len(lista) < POR_PAGINA:
                    break
    return productos


def procesar(clave):
    nombre, base = SUPERS[clave]
    archivo = CARPETA / f"{clave}.json"
    ahora = datetime.now(AR).strftime("%d/%m/%Y %H:%M")
    try:
        prods = leer_super(base)
        if not prods:
            raise RuntimeError("no devolvió productos")
        archivo.write_text(json.dumps({"super": nombre, "fuente": base, "actualizado": ahora, "productos": prods}, ensure_ascii=False, indent=1), "utf-8")
        return clave, {"super": nombre, "productos": len(prods), "actualizado": ahora, "estado": "ok"}
    except Exception as e:  # si un súper falla, queda su archivo de la vez anterior
        previo = json.loads(archivo.read_text("utf-8")) if archivo.exists() else None
        return clave, {"super": nombre, "productos": len(previo["productos"]) if previo else 0,
                       "actualizado": previo["actualizado"] if previo else None, "estado": f"error: {e}"}


def main():
    CARPETA.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=len(SUPERS)) as pool:
        resumen = dict(pool.map(procesar, SUPERS))
    for r in resumen.values():
        print(f"{r['super']}: {r['productos']} productos ({r['estado']})")
    (CARPETA / "resumen.json").write_text(json.dumps({"actualizado": datetime.now(AR).strftime("%d/%m/%Y %H:%M"), "supers": resumen}, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main()
