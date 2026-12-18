# Mi Changuito

App para comparar precios de supermercados en Argentina, con las ofertas de cada súper y los beneficios de las tarjetas y billeteras de cada persona.

- `app/` — la app (versión de prueba, se abre en el navegador).
- `robot/robot.py` — robot que lee las tiendas online de Vea, Día, ChangoMás, Jumbo, Disco, Carrefour y Libertad y guarda los precios.
- `data/` — un archivo de precios por súper y `resumen.json` (se actualizan solos).
- `.github/workflows/robot.yml` — hace que el robot corra todos los días a las 8:30.

Para correr el robot a mano: pestaña **Actions** → **Robot de precios** → **Run workflow**.
- `robot/sucursales.py` — robot que junta la ubicación de los súper de toda Argentina (OpenStreetMap), una vez por semana.
- `data/promos.json` — promos bancarias con su vigencia; las vencidas se borran solas cada día.
- `robot/catalogo.py` — arma `app/catalogo.json` y las fotos en miniatura que usa la app (corre después del robot de precios).
