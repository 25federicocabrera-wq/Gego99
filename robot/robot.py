"""Robot de precios de Mi Changuito.

Lee las tiendas online públicas de cada súper (catálogo VTEX) y guarda, por súper,
nombre, marca, código de barras, foto, precio y ofertas en data/<super>.json.
Corre solo todos los días a las 8:30 con GitHub Actions (.github/workflows/robot.yml).
Para sumar un súper: agregarlo en SUPERS. Para sumar productos: agregar palabras en BUSQUEDAS.
"""
import json, os, re, time, urllib.error, urllib.parse, urllib.request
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
    # cadenas regionales y más chicas con tienda online (si alguna no responde, queda marcada con error)
    "cordiez": ("Cordiez", "https://www.cordiez.com.ar"),
    "toledo": ("Toledo", "https://www.toledodigital.com.ar"),
    "atomo": ("Átomo", "https://www.atomoconviene.com"),
    "dino": ("Super Mami / Dino", "https://www.dinoonline.com.ar"),
    "josimar": ("Josimar", "https://www.josimar.com.ar"),
    "elnene": ("El Nene", "https://www.grupoelnene.com.ar"),
    "lacoope": ("La Coope", "https://www.lacoopeencasa.coop"),
    "anonima": ("La Anónima", "https://supermercado.laanonimaonline.com"),
}
BUSQUEDAS = {
    "Verdulería": ["papa", "cebolla", "tomate", "lechuga", "zanahoria", "zapallo", "zapallito", "batata", "morrón",
                   "ajo", "acelga", "espinaca", "choclo", "pepino", "berenjena", "brócoli", "remolacha", "banana",
                   "manzana", "naranja", "mandarina", "limón", "pera", "uva", "frutilla", "palta", "kiwi",
                   "durazno", "ciruela", "sandía", "melón", "ananá"],
    "Carnicería": ["asado", "carne picada", "milanesa", "nalga", "cuadril", "peceto", "vacío", "matambre", "bife",
                   "osobuco", "roast beef", "paleta vacuna", "pollo", "pechuga", "pata muslo", "alitas", "cerdo",
                   "bondiola", "carré", "chorizo", "morcilla", "hamburguesa", "salchicha"],
    "Fiambrería": ["jamón cocido", "jamón crudo", "salame", "mortadela", "queso de máquina", "queso cremoso",
                   "queso rallado", "queso tybo", "paleta cocida", "salchichón", "lomo ahumado", "matambre arrollado"],
    "Pescadería": ["merluza", "filet de pescado", "langostinos", "salmón", "kanikama"],
    "Panadería": ["pan", "pan francés", "facturas", "prepizza", "tapas de empanadas", "tapas de tarta",
                  "grisines", "tostadas", "budín", "pan dulce"],
    "Congelados": ["helado", "papas congeladas", "pizza congelada", "empanadas congeladas", "nuggets",
                   "vegetales congelados", "medallones de pollo", "patitas de pollo"],
    "Lácteos": ["leche", "leche en polvo", "yogur", "manteca", "queso crema", "queso", "dulce de leche",
                "crema de leche", "postre", "flan", "huevos"],
    "Almacén": ["yerba", "café", "té", "mate cocido", "azúcar", "edulcorante", "arroz", "fideos", "harina",
                "premezcla", "aceite", "galletitas", "galletas de arroz", "pan lactal", "tomate triturado",
                "puré de tomate", "salsa", "arvejas", "choclo en lata", "garbanzos", "porotos", "lentejas",
                "atún", "caballa", "durazno en almíbar", "aceitunas", "mayonesa", "ketchup", "mostaza", "sal",
                "pimienta", "orégano", "condimento", "polenta", "avena", "cacao", "mermelada", "dulce de batata",
                "miel", "cereales", "caldo", "sopa", "vinagre", "alfajor", "chocolate", "golosinas", "snacks",
                "papas fritas", "maní", "pan rallado", "rebozador", "levadura", "bizcochuelo", "gelatina"],
    "Bebidas": ["gaseosa", "agua mineral", "agua saborizada", "jugo", "jugo en polvo", "cerveza", "vino",
                "fernet", "aperitivo", "sidra", "soda", "bebida isotónica", "energizante"],
    "Limpieza": ["detergente", "lavandina", "jabón en polvo", "jabón líquido ropa", "suavizante", "limpiador",
                 "limpiavidrios", "desengrasante", "desodorante de ambiente", "insecticida", "papel higiénico",
                 "rollo de cocina", "servilletas", "bolsas de residuos", "esponja", "trapo de piso"],
    "Perfumería": ["shampoo", "acondicionador", "jabón de tocador", "jabón líquido", "pasta dental",
                   "cepillo de dientes", "enjuague bucal", "desodorante", "crema corporal", "pañales",
                   "toallitas húmedas", "toallas femeninas", "protector solar", "afeitadora", "algodón"],
    "Mascotas": ["alimento para perros", "alimento para gatos", "piedras sanitarias"],
    "Juguetería": ["juguete", "muñeca", "peluche", "pelota", "autito", "juego de mesa", "rompecabezas", "masa para modelar",
                   "regalo", "cotillón", "globos", "velas de cumpleaños", "cuaderno", "lápices de colores"],
}
# rubro según la categoría que usa el propio súper (más confiable que la palabra buscada)
RUBROS = [("frutas", "Verdulería"), ("verdu", "Verdulería"), ("fiambre", "Fiambrería"), ("pescad", "Pescadería"),
          ("congelad", "Congelados"), ("carne", "Carnicería"), ("carnic", "Carnicería"), ("panader", "Panadería"),
          ("lácteo", "Lácteos"), ("lacteo", "Lácteos"), ("bebida", "Bebidas"), ("limpieza", "Limpieza"),
          ("perfumer", "Perfumería"), ("cuidado personal", "Perfumería"), ("bebé", "Perfumería"), ("mascota", "Mascotas"),
          ("almac", "Almacén"), ("desayuno", "Almacén"), ("queso", "Fiambrería"), ("leche", "Lácteos"),
          ("yogur", "Lácteos"), ("juguet", "Juguetería"), ("regal", "Juguetería"), ("librer", "Juguetería"), ("cotill", "Juguetería"), ("pasta", "Panadería"), ("masa", "Panadería"), ("farmacia", "Perfumería")]


FUERA = ("hogar", "electro", "tiempo libre", "aire libre", "automotor", "indumentaria", "bazar", "jardín")


def rubro_de(categoria, por_defecto):
    """Devuelve el rubro según la categoría del súper, o None si no es de supermercado (electro, hogar, etc.)."""
    partes = [p.lower() for p in categoria.strip("/").split("/") if p]
    if not partes:
        return por_defecto
    if any(f in partes[0] for f in FUERA):
        return None
    for nivel in partes[:2]:  # raíz y, si es genérica (ej. "Frescos"), el segundo nivel
        for clave, rubro in RUBROS:
            if clave in nivel:
                return rubro
    if "bebe" in partes[0] or "bebé" in partes[0]:
        return "Perfumería"
    return por_defecto


OFERTA = re.compile(r"\d+\s*x\s*\d+|2do|segunda|\d+\s*%", re.I)
POR_PAGINA = 50
MAX_POR_BUSQUEDA = 100
CARPETA = Path(__file__).resolve().parent.parent / "data"
AR = timezone(timedelta(hours=-3))


def pedir(url):
    """Pide una página; si el súper dice 'esperá' (429) o falla un momento, espera y reintenta."""
    espera = [20, 60, 120, 240]
    for intento in range(len(espera) + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (MiChanguito robot de precios)", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or intento == len(espera):
                raise
            time.sleep(espera[intento])


def guardar(productos, prod, rubro_defecto):
    if not prod.get("items"):
        return
    item = prod["items"][0]
    ean = (item.get("ean") or "").strip()
    oferta = (item.get("sellers") or [{}])[0].get("commertialOffer", {})
    precio = oferta.get("Price") or 0
    if not ean or not precio or not oferta.get("IsAvailable", True) or ean in productos:
        return
    rubro = rubro_de((prod.get("categories") or [""])[0], rubro_defecto)
    if rubro is None:
        return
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
        "unidad": "kg" if (item.get("measurementUnit") or "").lower() in ("kg", "kgs", "kilo") else "unidad",
        "precio_lista": max(oferta.get("PriceWithoutDiscount") or precio, precio),
        "ofertas": sorted(set(t.strip() for t in textos if t.strip()))[:4],
        "link": prod.get("link", ""),
    }


def hojas(base):
    """Todas las categorías finales (góndolas) del súper, salvo las que no son de supermercado."""
    arbol = pedir(f"{base}/api/catalog_system/pub/category/tree/3")
    salida = []

    def bajar(nodo, ruta, raiz):
        ruta = ruta + [str(nodo["id"])]
        hijos = nodo.get("children") or []
        if not hijos:
            salida.append(("/" + "/".join(ruta) + "/", raiz))
        for h in hijos:
            bajar(h, ruta, raiz)

    for r in arbol:
        if any(f in r.get("name", "").lower() for f in FUERA):
            continue
        bajar(r, [], r.get("name", ""))
    return salida


def leer_por_gondolas(base):
    productos, fallas = {}, 0
    lista_hojas = hojas(base)
    print(f"  {base}: {len(lista_hojas)} góndolas")
    for ruta, raiz in lista_hojas:
        for desde in range(0, 2500, POR_PAGINA):
            url = f"{base}/api/catalog_system/pub/products/search?fq=C:{ruta}&_from={desde}&_to={desde + POR_PAGINA - 1}"
            try:
                lista = pedir(url)
            except Exception as e:
                fallas += 1
                if fallas <= 3:
                    print(f"  falla en {url}: {e}")
                if fallas > 40:
                    raise
                break
            finally:
                time.sleep(1.5)  # leer despacio, sin saturar la página del súper
            for prod in lista or []:
                guardar(productos, prod, rubro_de("/" + raiz + "/", "Almacén") or "Almacén")
            if not lista or len(lista) < POR_PAGINA:
                break
    return productos


def leer_por_palabras(base, gondolas=None):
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
                    time.sleep(1)
                for prod in lista or []:
                    guardar(productos, prod, rubro)
                    if gondolas is not None and prod.get("categoriesIds"):
                        gondolas[prod["categoriesIds"][0]] = (prod.get("categories") or ["/Almacén/"])[0]
                if not lista or len(lista) < POR_PAGINA:
                    break
    return productos


LIMITE_MIN = 150  # tiempo máximo por súper; si se pasa, se guarda lo que ya leyó


def recorrer(base, productos, gondolas, inicio):
    """Recorre completas las góndolas (categorías) descubiertas, de a 50 productos."""
    fallas = 0
    for ruta, nombre in gondolas.items():
        if time.time() - inicio > LIMITE_MIN * 60:
            print(f"  {base}: se llegó al tiempo máximo, se guarda lo leído")
            return
        for desde in range(0, 2500, POR_PAGINA):
            url = f"{base}/api/catalog_system/pub/products/search?fq=C:{ruta}&_from={desde}&_to={desde + POR_PAGINA - 1}"
            try:
                lista = pedir(url)
            except Exception as e:
                fallas += 1
                if fallas <= 3:
                    print(f"  falla en {url}: {e}")
                if fallas > 60:
                    return
                break
            finally:
                time.sleep(1.5)  # leer despacio, sin saturar la página del súper
            for prod in lista or []:
                guardar(productos, prod, rubro_de(nombre, "Almacén") or "Almacén")
            if not lista or len(lista) < POR_PAGINA:
                break


def leer_super(base):
    """1) busca por palabras y anota las góndolas donde aparecen productos; 2) recorre esas góndolas completas."""
    gondolas, inicio = {}, time.time()
    productos = leer_por_palabras(base, gondolas)
    antes = len(productos)
    recorrer(base, productos, gondolas, inicio)
    print(f"  {base}: {antes} por palabras + {len(productos) - antes} recorriendo {len(gondolas)} góndolas")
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
    claves = [c for c in SUPERS if not os.environ.get("SOLO") or c == os.environ["SOLO"]]
    with ThreadPoolExecutor(max_workers=len(claves)) as pool:
        resumen = dict(pool.map(procesar, claves))
    for r in resumen.values():
        print(f"{r['super']}: {r['productos']} productos ({r['estado']})")
    (CARPETA / "resumen.json").write_text(json.dumps({"actualizado": datetime.now(AR).strftime("%d/%m/%Y %H:%M"), "supers": resumen}, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main()
