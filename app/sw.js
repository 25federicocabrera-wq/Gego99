// Servicio mínimo para que Chrome ofrezca "Instalar app". Siempre busca la versión nueva en internet.
self.addEventListener('install',e=>self.skipWaiting());
self.addEventListener('activate',e=>self.clients.claim());
self.addEventListener('fetch',e=>{});
