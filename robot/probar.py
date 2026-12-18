"""Prueba rápida: ¿se pueden leer los precios de estas páginas? (una consulta por sitio)."""
import json, urllib.request

CANDIDATOS = {
    "Diarco": ["https://www.diarco.com.ar", "https://diarco.com.ar"],
    "Makro": ["https://www.makro.com.ar", "https://tienda.makro.com.ar"],
    "Maxiconsumo": ["https://maxiconsumo.com", "https://www.maxiconsumo.com"],
    "Vital": ["https://www.vital.com.ar", "https://www.mayoristavital.com.ar"],
    "Yaguar": ["https://www.yaguar.com.ar", "https://shop.yaguar.com.ar"],
    "Nini": ["https://www.nini.com.ar", "https://nini.com.ar"],
    "Punto Mayorista": ["https://www.puntomayorista.com.ar", "https://puntomayorista.com.ar"],
    "La Loma": ["https://www.laloma.com.ar"],
    "Carrefour Maxi": ["https://www.carrefourmaxi.com.ar"],
    "Mayorista Masivos": ["https://www.masivos.com.ar", "https://masivos.com.ar"],
}


def probar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (MiChanguito prueba)", "Accept": "application/json,text/html"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.status, r.read(400000)


for nombre, urls in CANDIDATOS.items():
    resultado = "no responde"
    for base in urls:
        try:
            st, cuerpo = probar(f"{base}/api/catalog_system/pub/products/search?ft=aceite&_from=0&_to=4")
            datos = json.loads(cuerpo)
            if isinstance(datos, list) and datos and datos[0].get("items"):
                p = datos[0]
                precio = p["items"][0]["sellers"][0]["commertialOffer"].get("Price")
                resultado = f"SE PUEDE LEER (tienda VTEX) en {base}: ej. {p['productName']} ${precio}"
                break
            resultado = f"{base}: responde pero sin productos públicos"
        except Exception as e:
            try:
                st, cuerpo = probar(base)
                txt = cuerpo.decode("utf-8", "ignore").lower()
                pistas = [k for k in ("vtex", "magento", "woocommerce", "shopify", "tiendanube", "precio", "iniciar sesi", "cuit") if k in txt]
                resultado = f"{base}: página {st}, otra tecnología ({', '.join(pistas) or 'sin pistas'})"
            except Exception as e2:
                resultado = f"{base}: {e2}"
    print(f"{nombre}: {resultado}")
