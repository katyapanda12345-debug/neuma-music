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
- Análisis en vivo desde el micrófono, iniciado solo con permiso explícito: estimación aproximada de acordes y transcripción provisional mediante reconocimiento de voz del navegador. El audio no se manda al servidor de NEUMA ni se guarda ahí; la transcripción queda temporalmente en la pantalla y se puede copiar. El reconocimiento de voz depende del navegador, puede requerir internet y puede enviar audio al proveedor del navegador; el canto puede transcribirse con errores.
- El lector permite editar la letra y quitar/corregir acordes; si una canción está en setlists, su tono elegido se actualiza en ellos. Al abrir canciones del setlist, se puede activar el avance automático, pausarlo y elegir 0.5×, 1× o 2×; intenta mantener la pantalla activa cuando el navegador ofrece esa función. Al importar texto, se puede conservar la disposición y tonalidad original de los acordes y bloquear la transposición para que no cambien.
- Importación de canciones pegando texto autorizado o identificando metadatos públicos (título y artista/canal) de enlaces de YouTube o Spotify. El analizador reconoce metadatos, acordes escritos en una línea aparte, etiquetas de secciones y acordes entre corchetes; deja una vista previa editable antes de guardar. NEUMA no descarga ni transcribe letras protegidas desde enlaces ni extrae acordes directamente del audio; se requiere material propio o con autorización.
- El análisis en vivo no identifica automáticamente el título ni guarda una canción nueva. Revisa los acordes y la transcripción; agrega al repertorio solo contenido propio, autorizado o que tengas derecho a usar.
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

## Análisis musical en vivo por micrófono

La pantalla **Micrófono** usa el micrófono del dispositivo solo después de que la persona pulse **Iniciar escucha** y conceda permiso. El análisis de espectro para estimar acordes se procesa en el navegador; NEUMA no recibe ni guarda el audio. Las estimaciones son aproximadas y pueden confundirse con melodías, ruido o varios instrumentos.

La transcripción usa la API de reconocimiento de voz que ofrezca el navegador (por ejemplo, Chrome/Edge en versiones compatibles), configurada para español de México. Puede requerir internet y el proveedor del navegador podría procesar el audio; transcribir canto con música de fondo no es fiable. Si el navegador no ofrece esa API, el análisis de acordes puede seguir funcionando sin transcripción. El texto solo permanece en la pantalla actual hasta que se cierre o se cambie de sección; no se guarda automáticamente en el repertorio. Se puede copiar manualmente, pero solo se debe almacenar o compartir si existe autorización para ello.

El micrófono se detiene al salir de la pantalla, cerrar sesión o pulsar **Detener escucha**. La página no contiene enlaces a GetSongBPM, WorshipCommons ni otros buscadores externos.

## Cambios recientes en el workspace (no publicados)

- **Notas de voz en grupos:** las personas integrantes pueden grabar audios de hasta 90 segundos (máximo 1.5 MB) y reproducirlos en el chat. Se guardan en la base de datos del servidor y el audio se entrega solo a integrantes del grupo. Se requiere permiso de micrófono y navegador con HTTPS/MediaRecorder.
- **Análisis en vivo:** la detección ahora promedia el espectro y compara formas de acordes mayores, menores, séptimos, suspendidos y disminuidos; muestra cambios estables como secuencia. Sigue siendo una estimación auditiva, no una transcripción musical certificada. Letra y acordes reconocidos pueden revisarse y guardarse en el repertorio; el formulario pide confirmar autorización para compartir el material.
- **Fondos:** se incorporaron tres fondos tenues minimalistas (pizarra, arena y verde humo) como opciones con muestra visual antes de aplicarlas a la tarjeta del versículo, la proyección general, cada elemento o cada canción. La tarjeta del versículo ya no utiliza el degradado rojo. Los recursos se incluyen en el service worker y Dockerfile.

No se ha publicado ni sincronizado ningún cambio con Render/GitHub. Revisa licencias y permisos antes de guardar o compartir letras y acordes.

### Correcciones para acordes y audios (v27)

- El lector de canciones coloca cada acorde sobre su posición de entrada usando una línea monoespaciada y conserva el espacio original; en pantallas pequeñas, la línea ancha se desplaza horizontalmente en vez de reacomodar los acordes sobre otra palabra.
- En **Micrófono / Acordes y transcripción**, una persona editora puede abrir “Guardar acordes o canción” aun sin iniciar el micrófono. Basta con ingresar título y progresión; letra y audio son opcionales. El contenido se guarda en el repertorio compartido mediante la API de canciones.
- El chat de grupo admite tanto grabar una nota de voz como adjuntar un archivo de audio compatible desde el teléfono (máximo 90 segundos y 1.5 MB), además de reproducir los audios recibidos.

### Biblia, fondos y análisis (v28)

- Se quitaron los controles de fondo del lector de **Canciones**; la personalización de fondos queda en **Proyección** y en la tarjeta del versículo diario.
- En **Biblia** se agregó un panel para seleccionar el texto consultado como versículo diario, guardar la referencia y elegir un fondo predeterminado o una imagen propia. Los resultados RVR1909 cargan el texto directamente y permiten usarlo como versículo con un toque. NVI continúa sujeto a la licencia: se consulta fuera de la app y solo se guarda texto que el usuario tenga autorización de usar.
- Se corrigió el API para aceptar las rutas de los fondos predeterminados del versículo; antes rechazaba esas rutas aunque la interfaz las ofrecía.
- El análisis armónico ahora pondera contenido de bajos y armónicos, prueba más formas (incluidas séptimas y suspendidas) y exige varias lecturas estables. Las etiquetas indican coincidencia espectral, no porcentaje de exactitud. No es posible garantizar 90% de acierto universal con un micrófono y una mezcla de varios instrumentos.

### Tonalidad y alineación de canciones (v29)

- El lector alinea acordes y letra con una cuadrícula monoespaciada; cada acorde se posiciona directamente por celdas (`ch`) y en móvil la línea se desplaza en vez de reacomodarse. Así se evita depender de una multiplicación CSS que algunos navegadores móviles no interpretan igual.
- Los formularios de canción ofrecen tonalidades mayores y menores (por ejemplo, B y Bm). La app sugiere la tonalidad por los acordes y, en el flujo de micrófono, también por el cromagrama/bajos del audio; la persona puede corregirla. Es una sugerencia, no una garantía de exactitud musical.

### Lector fijo y alta simplificada (v30)

- Las líneas con acordes se renderizan como dos filas de una cuadrícula monoespaciada: acordes arriba y letra abajo. Cada acorde ocupa una columna fija; no se usa `left: calc(n * 1ch)` ni un ajuste dependiente de `ch` para sus posiciones. La línea ancha puede desplazarse horizontalmente en móvil sin reacomodar acordes.
- El formulario único de alta por el botón `+` conserva por defecto la disposición/tonalidad original y permite pegar acordes y letra. Se retiraron el botón de importar separado y el botón de exportar PDF del lector, para dejar una sola acción de alta.
