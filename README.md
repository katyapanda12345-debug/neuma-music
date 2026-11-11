# NEUMA · The Sound of Faith · Music · Worship · Faith

Aplicación web adaptable e instalable para coordinar la música y el servicio de una comunidad: repertorio, eventos, asignaciones, grupos, Biblia y proyección. La marca visible es NEUMA, con identidad visual de fondo negro, wordmark rojo y monograma N rojo; se conservan los nombres técnicos `neuma-music` y `NEUMA_*` en algunos archivos para no romper el servicio y las variables ya configuradas en Render.

## Ejecutar una vista local

```bash
python3 server.py
```

Abre `http://localhost:8000`. Por defecto, la vista local usa una cuenta de demostración:

- Correo: `admin@neuma.local`
- Contraseña: `NeumaDemo2026!`

La vista local es solo una demo; sus datos no se comparten con otros celulares. No uses esas credenciales en producción.

## Funciones

- Inicio con versículo y tareas compartidas, próximo evento/setlist y acceso a ajustes.
- Cancionero con búsqueda, favoritos, tono, BPM, cejilla personal, transposición (incluye acceso rápido para bajar dos semitonos), notación americana/latina, exportación a PDF y opción para eliminar canciones del repertorio (también las quita de setlists y proyección tras confirmación).
- Consulta musical sin reproducción: GetSongBPM para BPM, tonalidad y compás; además, buscador de WorshipCommons para canciones con acordes cuyas fichas indican licencia PD o WC. Las personas editoras pueden agregar a NEUMA una canción elegible con su enlace de fuente y etiqueta de licencia. Las fichas WC autorizan únicamente el uso necesario para culto; las PD requieren verificar los derechos de la versión concreta en México. No se pide micrófono ni se reproduce audio.
- El lector permite editar la letra y quitar/corregir acordes; si una canción está en setlists, su tono elegido se actualiza en ellos. Al abrir canciones del setlist, se puede activar el avance automático, pausarlo y elegir 0.5×, 1× o 2×; intenta mantener la pantalla activa cuando el navegador ofrece esa función. Al importar texto, se puede conservar la disposición y tonalidad original de los acordes y bloquear la transposición para que no cambien.
- Importación de canciones pegando texto autorizado o identificando metadatos públicos (título y artista/canal) de enlaces de YouTube o Spotify. El analizador reconoce metadatos, acordes escritos en una línea aparte, etiquetas de secciones y acordes entre corchetes; deja una vista previa editable antes de guardar. NEUMA no descarga ni transcribe letras protegidas desde enlaces ni extrae acordes directamente del audio; se requiere material propio o con autorización.
- La búsqueda general de canciones abre resultados externos y no extrae letras o acordes de otras páginas. La única importación desde un catálogo externo es la integración específica de WorshipCommons descrita abajo; está limitada a canciones con acordes y licencia `PD` o `WC`, y conserva la ficha fuente. Para cualquier otro material, pega solo contenido que tengas permiso de usar.
- Eventos con ensayos y setlist; cada canción se puede abrir en el lector con acordes, tono, cejilla y notación. Puestos editables para Banda, Voces, Multimedia y Bienvenida.
- Grupos comunitarios de Oración, Discipulado y Clases; conserva los grupos de servicio para asignar roles en eventos. Administración y editores pueden agregar cuentas ya registradas desde el grupo o crear allí una invitación directa; al aceptar ese enlace, la persona queda agregada automáticamente al grupo. También se pueden crear invitaciones generales desde Usuarios y permisos. El chat es persistente, muestra a los integrantes en su encabezado y solo integrantes del grupo y administración pueden enviar mensajes. Esta versión simplifica Grupos y no muestra controles de videollamada.
- Proyección a pantalla completa para canciones y pasajes, navegación por diapositivas e imagen de fondo general, por canción o individual por diapositiva/texto. El selector está disponible directamente en cada elemento de la lista y en la pantalla proyectada; la letra se muestra más grande y permite ajustar el tamaño con A−/A+. Las imágenes quedan guardadas en el dispositivo del proyector.
- Tareas compartidas que administración y editores pueden eliminar.
- Biblia con NVI como opción predeterminada y Reina-Valera 1909 (RVR1909) integrada localmente desde una fuente marcada de dominio público/CC0. La imagen del versículo diario acepta archivos de origen de hasta 20 MB y los comprime en el navegador antes de guardarlos. Permite buscar palabras o referencias, copiar el texto y añadirlo a proyección. La RVR1960 no se incluye sin una licencia válida; para NVI se conserva la búsqueda externa y el pegado manual autorizado.
- Invitaciones y roles de equipo para una comunidad de hasta 50 miembros.
- Tema claro/oscuro, navegación móvil y acceso a Configuración.
- Avisos persistentes dentro de la app. Las notificaciones del teléfono requieren HTTPS, VAPID y permiso por dispositivo; no se habilitan por el simple hecho de desplegar.
- Iconos y manifiesto PWA con identidad NEUMA.

## Publicación existente en Render + Neon

El proyecto se publicó anteriormente en Render y la URL pública existente es `https://neuma-music.onrender.com/`. El nombre de servicio se conserva para no crear otro servicio ni cambiar la URL. La versión NEUMA y las reparaciones incluidas en este paquete **todavía deben subirse al repositorio GitHub vinculado a Render** para que se desplieguen. No crees un Blueprint ni una base Neon nuevos.

Para actualizar el despliegue existente:

1. Sustituye en la rama `main` del repositorio los archivos por los de este paquete, incluyendo `server.py`, `neuma-music.html`, `sw.js`, `manifest.webmanifest`, `icon.svg`, `icon-192.png`, `icon-512.png`, `neuma-brand.jpg`, `Dockerfile` y los archivos `rv1909.json.gz` y `LICENSE-RVR1909.md` en la raíz del repositorio (no dentro de una carpeta).
2. Conserva `render.yaml` y las variables privadas existentes de Render, en especial `DATABASE_URL` y las credenciales de administración. No pegues secretos en GitHub ni en el chat.
3. Render debe iniciar un nuevo despliegue desde el mismo repositorio. Espera a que figure **Live** y después abre la URL pública. En una URL gratuita puede tardar hasta cerca de un minuto en despertar tras inactividad.
4. Comprueba acceso, navegación, Canciones y el guardado de una canción de prueba. El primer acceso debe mostrar el formulario; si el servidor aún está despertando, espera y vuelve a intentar iniciar sesión.

Los nombres `NEUMA_ADMIN_*`, `NEUMA_CHURCH_NAME`, `NEUMA_DEMO_MODE` y `NEUMA_*` son nombres heredados de configuración. No los renombres al cambiar la marca de la interfaz.

## Render + Neon: límites del plan gratuito

Render asigna HTTPS y una URL `onrender.com`; el servicio gratuito puede dormir tras inactividad y su disco local es efímero. La información del despliegue debe guardarse en Neon por medio de `DATABASE_URL`, no en SQLite local. Neon Free publica límites de almacenamiento y cómputo; si se alcanzan, la base puede suspender consultas o escrituras. Esta configuración es adecuada para piloto y pruebas, no equivale a disponibilidad garantizada ni a respaldos automáticos. Mantén respaldos independientes.

El código conserva SQLite para la demo local y admite PostgreSQL mediante `DATABASE_URL`. El guardado y la migración de la nueva columna de referencia se probaron localmente con SQLite. No se ejecutó desde este entorno una conexión real al proyecto Neon del usuario; tras el despliegue, verifica la lectura y el guardado en Render.

## Despliegue alternativo con Docker

En un servidor con dominio o subdominio DNS público y HTTPS, genera VAPID y configura `.env` con credenciales nuevas y seguras. No subas `.env`, `secrets/`, claves VAPID privadas ni bases de datos al repositorio.

```bash
chmod +x generate_vapid_keys.sh
./generate_vapid_keys.sh
# Edita .env con APP_DOMAIN y las variables NEUMA_* heredadas.
docker compose up --build -d
```

El proyecto requiere HTTPS para instalación PWA y avisos del teléfono. La base y los certificados deben vivir en volúmenes persistentes. Consulta también `render.yaml` para la configuración del servicio Render ya elegido.

## Consulta musical y catálogo con licencias (sin reproducción)

La pantalla **Consulta musical** mantiene el buscador público de [GetSongBPM](https://getsongbpm.com/search) para metadatos básicos: BPM, tonalidad y compás. Su [API oficial](https://getsongbpm.com/api) requiere una clave para integrar esos metadatos directamente; NEUMA no solicita micrófono ni reproduce audio.

La misma pantalla incorpora una búsqueda aparte en [WorshipCommons](https://worshipcommons.org/songs). NEUMA consulta su catálogo público y muestra únicamente canciones con acordes y licencia individual `PD` o `WC`; las personas editoras pueden importar letra y acordes ChordPro al repertorio compartido, conservando el enlace a la ficha original y anotando la licencia en el campo de artista. El catálogo se cachea en memoria del servidor durante 15 minutos; la consulta del detalle se realiza a la API pública de ChurchApps.

**Límites de permisos:** `WC` (Free for worship) permite el uso relacionado con un culto —incluidos ensayo, impresión, proyección y transmisión del servicio—, no cualquier uso. `PD` es una clasificación de dominio público de WorshipCommons para EE. UU. y el propio sitio advierte que puede variar por país; antes de importar o usarla en México hay que revisar los derechos de esa versión y sus capas (letra, traducción y acordes). La etiqueta y el enlace se conservan en la canción para facilitar esa revisión. El catálogo no garantiza que todas las canciones estén disponibles, en español o con acordes.

La importación no analiza audio ni extrae contenido de YouTube o Spotify. Solo trae ChordPro de una ficha de WorshipCommons que figura como `PD` o `WC` y tiene acordes. El análisis experimental por micrófono/Spotify, el reproductor y sus controles inactivos se retiraron de esta pantalla.
