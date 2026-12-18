# Mi Changuito

App para comparar precios de supermercados en Argentina, con las ofertas de cada súper y los beneficios de las tarjetas y billeteras de cada persona.

- `app/` — la app (versión de prueba, se abre en el navegador).
- `robot/robot.py` — robot que lee las tiendas online de Vea, Día y ChangoMás y guarda los precios.
- `data/precios.json` — los precios que deja el robot (se actualiza solo).
- `.github/workflows/robot.yml` — hace que el robot corra todos los días a las 4:00.

Para correr el robot a mano: pestaña **Actions** → **Robot de precios** → **Run workflow**.
