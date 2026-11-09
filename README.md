# NEUMA MUSIC · prototipo web instalable

App web responsiva (PWA) para celular y computadora. Incluye inicio, repertorio de canciones, invitaciones y miembros, calendario básico y persistencia SQLite del espacio de equipo.

## Ejecutar

```bash
python3 server.py
```

Abre `http://localhost:8000`. Para producción usa el despliegue Docker descrito abajo, con HTTPS y volumen persistente.

## Cuenta administradora de demostración

- Correo: `admin@neuma.local`
- Contraseña: `NeumaDemo2026!`

## Funciones ya implementadas

- Interfaz adaptable a móvil; navegación inferior y acceso de computadora.
- Inicio con versículo compartido por el equipo; la administradora puede cambiar texto, referencia e imagen. Tareas compartidas, asignación opcional y estado completado sincronizado.
- Cuenta del equipo de demostración; altas por código de invitación de un solo uso (7 días), límite de 50 miembros y roles Miembro/Editor.
- Cancionero con búsqueda web externa, favoritos, tono/cejilla, notación americana o latina y exportación mediante el diálogo de impresión del navegador a PDF.
- Grupos persistentes con categoría y miembros: Oración, Discipulado, Clases y Servicio (Banda, Voces, Multimedia, Bienvenida).
- Eventos persistentes con fecha/hora, ensayos relacionados, setlist y asignación de personas por puesto en cuatro grupos: Banda, Voces, Multimedia y Bienvenida. Los puestos se pueden editar por evento.
- Biblia NVI: búsqueda externa por palabra/referencia y navegación por libro, capítulo y versículo; texto pegado por el usuario se puede añadir a proyección.
- Proyección compartida: agregar canciones y pasajes, reordenar/quitar elementos y mostrar un modo de pantalla completa.
- Instalación como PWA y caché básica del shell de la app.

## Límites del prototipo

No es un servicio productivo desplegado. Las invitaciones se comparten manualmente; aún faltan verificación/recuperación por correo, edición y baja de miembros, pruebas de concurrencia, respaldos, monitorización y despliegue persistente. La vista local sin servidor no comparte datos entre teléfonos. Para uso real por 50 personas hace falta alojar `server.py` y la base SQLite en un servidor estable y con HTTPS.

La búsqueda web de canciones abre resultados externos, pero no extrae letras automáticamente. La Biblia NVI abre la fuente externa de consulta y permite agregar una referencia y texto que proporcione el usuario; la app no descarga ni redistribuye el texto NVI por sí sola. El PDF usa la función imprimir/guardar como PDF del navegador.

## Despliegue estable, sesiones y avisos push

Las sesiones ahora se guardan en SQLite (hash del token, vencimiento configurable) y sobreviven reinicios si se conserva el volumen de datos. La app también incluye suscripción Push API por dispositivo, eliminación de suscripción y manejo de clics desde el service worker. El envío requiere HTTPS, permiso de notificaciones, las claves VAPID y el paquete `pywebpush` (incluido en `requirements.txt`).

Preparación en un servidor con Docker, un nombre DNS público y puertos 80/443 disponibles. No es obligatorio comprar un dominio: puedes usar un subdominio gratuito (por ejemplo, uno de DuckDNS) y apuntarlo a la IP pública del servidor. Caddy puede emitir HTTPS automáticamente para ese nombre DNS, siempre que la IP y los puertos estén bien configurados.

```bash
chmod +x generate_vapid_keys.sh
./generate_vapid_keys.sh
# Edita .env: APP_DOMAIN, NEUMA_ADMIN_EMAIL, NEUMA_ADMIN_PASSWORD (secreto largo) y NEUMA_CHURCH_NAME.
docker compose up --build -d
```

Apunta el DNS del dominio o subdominio gratuito a la IP pública del servidor y coloca ese nombre exacto en `APP_DOMAIN`. Caddy solicita/renueva HTTPS automáticamente; el volumen `neuma_data` persiste la base SQLite y `caddy_data` conserva los certificados. Mantén `.env` y `secrets/vapid-private.pem` privados. El modo de producción de la plantilla no usa las credenciales demo; el servidor exige reemplazar la contraseña de ejemplo. No uses solo la IP como `APP_DOMAIN`: para HTTPS y Push se necesita un nombre DNS público. Para avisos del teléfono, cada integrante debe abrir Configuración en HTTPS y activar notificaciones en su propio dispositivo. En el entorno de vista previa sin VAPID configurado, se usan la campana y los avisos dentro de la app; Push del dispositivo indica que falta configuración.

Este repositorio queda preparado para desplegarse, pero no se ha publicado en un hosting. No se requiere comprar dominio: Render asigna una URL pública HTTPS; aún se necesita configurar hosting y almacenamiento de datos.

- Grupos comunitarios por categoría: Oración, Discipulado y Clases; se conserva Servicio para los equipos usados en asignaciones de eventos.
- Chat persistente por grupo con actualizaciones periódicas y acceso limitado a administradores/editores o integrantes agregados al grupo.
- Videollamada por grupo con sala Jitsi Meet de enlace único. La llamada ocurre en un servicio externo; comparte el enlace solo con los integrantes y confirma sus condiciones de privacidad antes de usarlo con la congregación.
- Inicio simplificado: servicio del próximo domingo y su setlist, tareas compartidas y reuniones nocturnas de discipulado/oración; el resto queda en su sección de navegación. Configuración está fija en el menú lateral principal.

- Inicio incluye nuevamente el versículo del día, el setlist del próximo domingo y las tareas compartidas; ya no muestra reuniones nocturnas.
- Notificaciones dentro de la app cuando te agregan a un grupo, te envían el enlace de una videollamada, te asignan un rol o una tarea. La campana actualiza los avisos mientras la app está abierta.

## Alternativa sin pago mensual para piloto: Render + Neon

La opción preparada para probar la app sin contratar un VPS ni comprar dominio usa el servicio web gratuito de Render y PostgreSQL gratuito de Neon. Render asigna una URL `onrender.com` con HTTPS. **No apuntes esta configuración a SQLite**: el disco local de Render gratuito es efímero y la base podría desaparecer al reiniciar o desplegar.

1. Crea un proyecto en Neon Free y copia la cadena de conexión **pooled** de PostgreSQL. Neon publica 1 GB de base por proyecto y 100 CU-horas mensuales; su cómputo gratuito se suspende tras 5 minutos inactivo.
2. Sube estos archivos a un repositorio privado en GitHub. No incluyas `.env`, `secrets/`, contraseñas ni claves privadas.
3. En Render, crea un Blueprint desde ese repositorio. Render leerá `render.yaml` y solicitará `DATABASE_URL`, `NEUMA_ADMIN_NAME`, `NEUMA_ADMIN_EMAIL`, `NEUMA_ADMIN_PASSWORD` y `NEUMA_CHURCH_NAME` como variables privadas.
4. En `DATABASE_URL`, pega la cadena pooled de Neon. Usa una contraseña de administración nueva, larga y única.
5. Espera el despliegue y prueba primero la cuenta administradora, canciones y una asignación. Cada reinicio conservará la información en PostgreSQL, no en el disco temporal de Render.

El servicio gratuito de Render puede dormir tras 15 minutos sin visitas y tardar alrededor de un minuto en despertar. Los límites gratuitos de Neon pueden suspender la base hasta el siguiente periodo si se agota la cuota. Por eso esta ruta sirve para un piloto y pruebas, pero no ofrece la disponibilidad garantizada de un servidor pagado. Mantén respaldos externos de la base. Las notificaciones push del teléfono siguen requiriendo configurar VAPID; sin esas claves solo funcionan las notificaciones dentro de la app.

El servidor admite `DATABASE_URL` para PostgreSQL y conserva SQLite para la vista previa local. No se ha desplegado aún: faltan las cuentas/proyecto de Neon y Render y probar la conexión real con la cadena de Neon.
