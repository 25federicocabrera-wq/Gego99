"""Borra de data/promos.json las promociones que ya vencieron (fecha 'hasta' anterior a hoy)."""
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent.parent / "data" / "promos.json"
hoy = datetime.now(timezone(timedelta(hours=-3))).date().isoformat()
datos = json.loads(ARCHIVO.read_text("utf-8"))
antes = len(datos["promos"])
datos["promos"] = [p for p in datos["promos"] if p["hasta"] >= hoy]
ARCHIVO.write_text(json.dumps(datos, ensure_ascii=False, indent=1), "utf-8")
print(f"Promos vigentes: {len(datos['promos'])} (se borraron {antes - len(datos['promos'])} vencidas)")
