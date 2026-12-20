"""Cada 30 minutos: mira cuántos usuarios hay por ciudad (solo el conteo, nunca los nombres).
Si hay usuarios nuevos, avisa al dueño por notificación (ntfy) con ciudad y provincia,
y anota en data/cadenas.json las cadenas con sucursales en las provincias donde hay usuarios."""
import json, os, unicodedata, urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SB, SBK, TOPIC = os.environ["SB"], os.environ["SBK"], os.environ["NTFY"]
norm = lambda t: unicodedata.normalize("NFD", (t or "").lower()).encode("ascii", "ignore").decode().strip()

req = urllib.request.Request(SB + "/rest/v1/rpc/zonas", data=b"{}", method="POST",
      headers={"apikey": SBK, "Authorization": "Bearer " + SBK, "Content-Type": "application/json"})
zonas = json.load(urllib.request.urlopen(req, timeout=30))

suc = json.loads((RAIZ / "data" / "sucursales.json").read_text("utf-8"))
if isinstance(suc, dict): suc = suc.get("sucursales", [])
prov_de_ciudad = {norm(s.get("ciudad")): s.get("provincia") for s in suc if s.get("ciudad") and s.get("provincia")}
for z in zonas:  # si escribió la ciudad a mano, buscamos su provincia
    if not z.get("provincia") and z.get("ciudad"):
        z["provincia"] = prov_de_ciudad.get(norm(z["ciudad"]))

arch = RAIZ / "data" / "zonas.json"
antes = json.loads(arch.read_text("utf-8")) if arch.exists() else {"total": 0, "zonas": []}
clave = lambda z: (z.get("ciudad"), z.get("provincia"))
viejo = {}
for z in antes["zonas"]:
    viejo[clave(z)] = viejo.get(clave(z), 0) + z["usuarios"]
nuevo = {}
for z in zonas:
    nuevo[clave(z)] = nuevo.get(clave(z), 0) + z["usuarios"]
total = sum(nuevo.values())
altas = [(k, n - viejo.get(k, 0)) for k, n in nuevo.items() if n > viejo.get(k, 0)]

if altas and total > antes.get("total", 0):
    lineas = [f"{d} en {k[0] or 'ciudad sin dato'}" + (f" ({k[1]})" if k[1] else "") for k, d in altas]
    msg = ("🎉 Nuevo usuario en Mi Changuito: " if sum(d for _, d in altas) == 1 else "🎉 Nuevos usuarios en Mi Changuito: ") \
          + ", ".join(lineas) + f". Total: {total}."
    urllib.request.urlopen(urllib.request.Request("https://ntfy.sh/" + TOPIC, data=msg.encode("utf-8"),
                           headers={"Title": "Mi Changuito", "Tags": "shopping_cart"}), timeout=30)
    print(msg)

provs = {norm(k[1]) for k in nuevo if k[1]}
cadenas = sorted({s["cadena"] for s in suc if s.get("cadena") and norm(s.get("provincia")) in provs})
(RAIZ / "data" / "cadenas.json").write_text(json.dumps({"provincias": sorted(provs), "cadenas": cadenas}, ensure_ascii=False, indent=1), "utf-8")
arch.write_text(json.dumps({"total": total, "zonas": sorted(zonas, key=lambda z: -z["usuarios"])}, ensure_ascii=False, indent=1), "utf-8")
print("total", total, "provincias", sorted(provs), "cadenas", cadenas)
