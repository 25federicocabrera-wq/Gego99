"""Mira qué trae la base oficial SEPA (Precios Claros) de hoy, sin guardar nada."""
import io, zipfile, csv, collections, datetime, urllib.request, sys
BASE = "https://datos.produccion.gob.ar/dataset/6f47ec76-d1ce-4e34-a7e1-621fe9b1d0b5/resource/"
DIAS = {0:("0a9069a9-06e8-4f98-874d-da5578693290","lunes"),1:("9dc06241-cc83-44f4-8e25-c9b1636b8bc8","martes"),
        2:("1e92cd42-4f94-4071-a165-62c4cb2ce23c","miercoles"),3:("d076720f-a7f0-4af8-b1d6-1b99d5a90c14","jueves"),
        4:("91bc072a-4726-44a1-85ec-4a8467aad27e","viernes"),5:("b3c3da5d-213d-41e7-8d74-f23fda0a3c30","sabado"),
        6:("f8e75128-515a-436e-bf8d-5c63a62f2005","domingo")}
hoy = (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).weekday()
rid, dia = DIAS[hoy]
url = f"{BASE}{rid}/download/sepa_{dia}.zip"
print("Bajando", url, flush=True)
req = urllib.request.Request(url, headers={"User-Agent": "MiChanguito/1.0 (datos abiertos)"})
data = urllib.request.urlopen(req, timeout=600).read()
print("Tamaño MB:", len(data)//1_000_000, flush=True)
z = zipfile.ZipFile(io.BytesIO(data))
print("Archivos adentro:", len(z.namelist()), z.namelist()[:5])
prov = collections.Counter(); cerca = collections.Counter(); banderas = collections.Counter()
vistos = False; total_precios = 0
def leer(zz, nombre):
    txt = zz.read(nombre).decode("utf-8", "replace")
    return list(csv.reader(io.StringIO(txt), delimiter="|"))
for n in z.namelist():
    if not n.endswith(".zip"): continue
    try:
        sub = zipfile.ZipFile(io.BytesIO(z.read(n)))
    except Exception as e:
        print("no abre", n, e); continue
    nombres = sub.namelist()
    com = [x for x in nombres if x.endswith("comercio.csv")]
    suc = [x for x in nombres if x.endswith("sucursales.csv")]
    pro = [x for x in nombres if x.endswith("productos.csv")]
    if not vistos:
        for f in com+suc+pro:
            filas = leer(sub, f); print("==", f, "\n", filas[0], "\n", filas[1] if len(filas)>1 else "")
        vistos = True
    nombre_com = ""
    if com:
        filas = leer(sub, com[0])
        if len(filas)>1:
            h = filas[0]; r = dict(zip(h, filas[1])); nombre_com = r.get("comercio_razon_social","") + " / " + r.get("comercio_bandera_nombre","")
    if suc:
        filas = leer(sub, suc[0]); h = filas[0]
        for f in filas[1:]:
            r = dict(zip(h, f)); p = r.get("sucursales_provincia",""); prov[p]+=1
            loc = (r.get("sucursales_localidad","") or "").upper()
            if p in ("AR-X","X") or "CORDOBA" in p.upper():
                if any(k in loc for k in ("RIO TERCERO","RÍO TERCERO","ALMAFUERTE","TANCACHA","HERNANDO","EMBALSE")):
                    cerca[(loc, nombre_com, r.get("sucursales_nombre",""))]+=1
                banderas[nombre_com]+=1
    if pro:
        total_precios += zip and sum(1 for _ in sub.open(pro[0]))
print("\nPrecios totales (filas):", total_precios)
print("\nSucursales por provincia:", prov.most_common(30))
print("\nCadenas con sucursal en Córdoba:", banderas.most_common(60))
print("\nCerca de Río Tercero:"); [print(" ", k, v) for k, v in cerca.most_common(60)]
