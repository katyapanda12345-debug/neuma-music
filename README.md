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
- Análisis en vivo desde el micrófono, iniciado solo con permiso explícito: estimación aproximada de acordes y BPM; no transcribe letras. El audio no se manda al servidor de NEUMA ni se guarda ahí; la métrica puede corregirse con pulsos tocados o manualmente. El BPM es orientativo y puede confundirse entre pulso y medio pulso.
- El lector permite editar la letra y quitar/corregir acordes; si una canción está en setlists, su tono elegido se actualiza en ellos. Al abrir canciones del setlist, se puede activar el avance automático, pausarlo y elegir 0.5×, 1× o 2×; intenta mantener la pantalla activa cuando el navegador ofrece esa función. Al importar texto, se puede conservar la disposición y tonalidad original de los acordes y bloquear la transposición para que no cambien.
- Importación de canciones pegando texto autorizado o identificando metadatos públicos (título y artista/canal) de enlaces de YouTube o Spotify. El analizador reconoce metadatos, acordes escritos en una línea aparte, etiquetas de secciones y acordes entre corchetes; deja una vista previa editable antes de guardar. NEUMA no descarga ni transcribe letras protegidas desde enlaces ni extrae acordes directamente del audio; se requiere material propio o con autorización.
- El análisis en vivo no identifica automáticamente el título ni guarda una canción nueva. Revisa los acordes detectados; agrega al repertorio solo contenido propio, autorizado o que tengas derecho a usar.
- Eventos con ensayos y setlist; cada canción se puede abrir en el lector con acordes, tono, cejilla y notación. Puestos editables para Banda, Voces, Multimedia y Bienvenida.
- Grupos comunitarios de Oración, Discipulado y Clases; conserva los grupos de servicio para asignar roles en eventos. Administración y editores pueden agregar cuentas ya registradas desde el grupo o crear allí una invitación directa; al aceptar ese enlace, la persona queda agregada automáticamente al grupo. También se pueden crear invitaciones generales desde Usuarios y permisos. El chat es persistente, muestra a los integrantes en su encabezado y admite archivos de hasta 1 GB sin tope de duración configurado por la interfaz; los límites reales dependen del dispositivo, proxy y almacenamiento. Esta versión simplifica Grupos y no muestra controles de videollamada.
- Proyección a pantalla completa para canciones y pasajes, navegación por diapositivas e imagen de fondo general, por canción o individual por diapositiva/texto. El selector está disponible directamente en cada elemento de la lista y en la pantalla proyectada; la letra se muestra más grande y permite ajustar el tamaño con A−/A+. Las imágenes quedan guardadas en el dispositivo del proyector.
- Tareas compartidas que administración y editores pueden eliminar.
- Biblia con NVI como opción predeterminada y Reina-Valera 1909 (RVR1909) integrada localmente desde una fuente marcada de dominio público/CC0. La imagen del versículo diario acepta archivos de origen de hasta 20 MB y los comprime en el navegador antes de guardarlos. Permite buscar palabras o referencias, copiar el texto y añadirlo a proyección. La RVR1960 no se incluye sin una licencia válida; para NVI se conserva la búsqueda externa y el pegado manual autorizado.
- Registro público de una iglesia nueva: quien se registra crea un espacio aislado y queda como administración; puede generar invitaciones para su equipo. Cada iglesia admite hasta 50 miembros.
- Invitaciones y roles de equipo: administración puede crear códigos de un solo uso para miembros o editores.
- Afinador cromático con micrófono y metrónomo integrado en Canciones; el metrónomo parte de los BPM/compás de la canción y admite marcar tempo.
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

La pantalla ya no transcribe letras. Muestra la secuencia armónica por compases, deja elegir una métrica (2/4, 3/4, 4/4 o 6/8) y calcula una estimación de BPM en el navegador. La detección es orientativa y depende del micrófono, de la mezcla y del ruido. El nivel de supresión de ruido y la ganancia automática se desactivan cuando el navegador permite configurar esas opciones, para no alterar tanto los armónicos; el hardware y el sistema operativo todavía pueden procesar el audio.

El micrófono se detiene al salir de la pantalla, cerrar sesión o pulsar **Detener escucha**. La página no contiene enlaces a GetSongBPM, WorshipCommons ni otros buscadores externos.

## Cambios recientes en el workspace (no publicados)

- **Archivos en el chat:** admite audios de duración libre y archivos/imágenes de hasta 1 GB. Se transmiten como flujo binario a disco, no como Base64 en la base de datos. Los audios usan solicitudes HTTP Range para permitir búsqueda durante la reproducción. Se requiere espacio de almacenamiento persistente y que el proxy permita cuerpos de hasta 1 GB; el código de la app no puede elevar límites impuestos por el proveedor o el proxy.
- **Imágenes (v31/v33):** en v31 se probó insertar imágenes dentro de letras; en v33 se retiró esa opción del editor de Canciones. Los fondos se seleccionan desde Proyección para las diapositivas; la imagen del versículo elegida en Biblia también aparece en Inicio.
- **Análisis en vivo:** se quitó el reconocimiento/transcripción de letras. El detector estima acordes y BPM y organiza cambios por compás; la métrica se elige entre 2/4, 3/4, 4/4 y 6/8. No garantiza exactitud universal: micrófono, ruido, afinación y mezcla influyen.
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

### Archivos de chat, imágenes y compás musical (v31)

- El chat envía archivos de manera binaria y gradual a `NEUMA_MEDIA_DIR`; el tope de aplicación predeterminado es 1 GiB por archivo (`NEUMA_MAX_MEDIA_BYTES`). La duración del audio ya no está limitada por la interfaz. La grabación directa usa el almacenamiento temporal del navegador y puede consumir mucha memoria; para audios muy largos conviene adjuntar un archivo de audio ya grabado.
- Para conservar archivos entre reinicios, `docker-compose.yml` monta `NEUMA_MEDIA_DIR=/data/media` sobre el volumen persistente `/data`. En otros despliegues configura una ruta persistente. Render Free no aporta almacenamiento persistente de archivos; los archivos locales pueden perderse cuando el servicio se recrea. Los límites/timesouts de proxies y las cuotas de disco también deben permitir cargas cercanas a 1 GiB.
- Imágenes de canciones pueden adjuntarse desde el editor y se representan dentro del lector/proyección con referencias `/api/media/…`, accesibles con la sesión del mismo equipo. Fondos de proyección generales/por diapositiva siguen guardándose localmente en el dispositivo como antes.
- El service worker usa `neuma-shell-v31`.

Los cambios v31 permanecen **sin publicar ni sincronizar**.


### Afinador, metrónomo y BPM (v32)

- En Canciones y en el lector se abre un panel de herramientas con afinador cromático (nota, frecuencia y cents) y metrónomo con tempo/compás de la canción, ajuste manual y tap tempo. El afinador solicita permiso de micrófono y se detiene al cerrar el panel o cerrar sesión.
- El detector de BPM en Micrófono analiza el flujo de espectro con muestreo más frecuente y refinamiento de la periodicidad. Como la música puede tener pulsos ambiguos (mitad/doble tiempo), añade ajuste manual y tap tempo para corregir canciones que el detector estime demasiado lentas; el cálculo automático sigue siendo orientativo. No se garantiza una mejora exacta del 30% para todas las canciones.
- La app no se publicó ni se sincronizó.


### Afinador y fondos (v33)

- Rediseño del afinador con una interfaz de aguja/cents, botones de modo para guitarra estándar (E2–E4), bajo de 5 cuerdas (B0–G2) y cromático. El detector ahora cubre también notas graves del bajo B0/E1.
- Se retiró del editor de canciones el control para adjuntar imágenes; los fondos de imagen se administran desde las diapositivas de proyección.
- El fondo seleccionado junto al versículo desde Biblia ahora se aplica explícitamente en la tarjeta del versículo de Inicio, con prioridad sobre el fondo de tema para que la foto sí se vea detrás del texto.
- Service worker `neuma-shell-v33`. Sin publicar ni sincronizar.


### Chat, precisión del micrófono y acceso sin conexión (v34)

- **Eliminar mensajes:** cada integrante puede borrar sus propios mensajes; administración y editores pueden borrar cualquier mensaje de los grupos de su comunidad. La API valida permisos, y cuando el mensaje tenía un adjunto almacenado localmente intenta quitar también ese archivo.
- **Afinador:** el estimador de nota usa diferencia normalizada tipo YIN, que selecciona el período fundamental antes que algunos armónicos; se probó con tonos sintéticos de 30.87 a 659.3 Hz incluyendo tonos con armónicos. Afinar una cuerda a la vez sigue siendo importante.
- **BPM:** el cálculo correlaciona una envolvente de ataques remuestreada según marcas de tiempo reales, en vez de multiplicar el retardo por el último intervalo de muestreo. Esto reduce sensibilidad a la variación del temporizador del navegador. En pruebas con pulsos sintéticos periódicos de 40–180 BPM, las lecturas quedaron aproximadamente a 6 BPM o menos del valor de referencia; eso no representa una prueba sobre canciones reales. Ritmos sincopados y la ambigüedad entre pulso y medio/doble pulso todavía requieren confirmación o ajuste manual; no se promete una mejora porcentual general.
- **Sin conexión:** después de iniciar sesión online y abrir/cargar la aplicación, se conserva en este navegador un perfil de acceso local con nombre e identificador/rol, pero no la contraseña. Si no hay red, la copia guardada se abre en modo claramente marcado de solo lectura; el chat y los cambios compartidos no se envían ni se guardan. La afinación, el metrónomo y el análisis de micrófono se procesan en el dispositivo. El acceso offline solo está disponible en el navegador/dispositivo donde ya se inició sesión.
- **Biblia offline:** el service worker descarga el archivo local RVR1909 (1.2 MB comprimido); su lectura y búsqueda funcionan en el navegador sin conexión. También se mantienen los datos guardados en ese dispositivo, incluidos versículos y elementos de proyección. No se incluye el texto completo NVI offline. Requiere navegador actualizado compatible con `DecompressionStream` (por ejemplo Chrome reciente) y que la app se haya cargado online al menos una vez para instalar su caché.
- Service worker `neuma-shell-v34`. Estos cambios permanecen **sin publicar ni sincronizar**.


### Registro de una iglesia nueva (v35)

- En la pantalla de acceso hay dos opciones separadas: **Tengo un código de invitación** para unirse a una iglesia existente, o **Crear una iglesia nueva** para crear un espacio independiente sin código. El registro solicita nombre de la persona administradora, nombre de la iglesia, correo y contraseña de al menos 10 caracteres.
- La primera cuenta de la nueva iglesia recibe rol de administración y sesión iniciada. Se crean grupos iniciales vacíos y el versículo por defecto; no se copia el repertorio demo ni datos de otras iglesias.
- Para invitar al equipo: abre **Usuarios y permisos → Crear invitación**, elige Miembro o Editor y comparte el código de un solo uso. Los códigos vencen en 7 días; la iglesia admite hasta 50 cuentas.
- El registro público tiene un límite básico por dirección IP (10 intentos por hora, en memoria del proceso). No hay verificación de correo ni recuperación automática de contraseña en este flujo: usa un correo al que tengas acceso y conserva tus credenciales de forma segura.
- Service worker `neuma-shell-v35`. Esta actualización **no se publicó ni sincronizó**.


### Alineación de acordes y afinador de alta resolución (v36)

- Las canciones conservan espacios y columnas al guardar: se normalizan saltos de línea/espacios en blanco externos, pero ya no se recortan las sangrías de la primera o última línea.
- Las líneas de acordes y letra se presentan en una cuadrícula monoespaciada horizontal; así el reflujo del teléfono no desplaza los acordes. Si el texto de entrada trae espaciado explícito, se mantienen las columnas; si los acordes vienen separados por un solo espacio, NEUMA distribuye los cambios sobre las palabras como una guía, que conviene revisar antes de guardar.
- El afinador usa una ventana de audio más larga, análisis YIN y mediana de lecturas en escala de cents; muestra décimas de cent y descarta señales poco periódicas. Se probó con tonos sintéticos de 30.87 a 659.3 Hz (con armónicos y ruido leve); esto no garantiza igual resultado con cada micrófono, instrumento o habitación. Para máxima estabilidad, afina una cuerda aislada en un lugar silencioso.
- Service worker `neuma-shell-v36`. Sin publicar ni sincronizar.


### Notificaciones push ampliadas (v37)

- NEUMA registra notificaciones para grupos, asignaciones de puestos y tareas asignadas; desde v37 también avisa a los miembros del grupo (y a administración/editores) cuando alguien manda texto, audio o adjuntos. Se excluye a quien envía el mensaje.
- Las notificaciones dentro de la app se guardan en la base. Las del teléfono requieren desplegar con `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY` y `VAPID_SUBJECT`, instalar `pywebpush` (ya está en `requirements.txt`), HTTPS y permiso de notificaciones en cada dispositivo. `render.yaml` declara esas tres variables como secretos no sincronizados.
- Para generar claves en un equipo propio: ejecuta `./generate_vapid_keys.sh` en una copia del proyecto con OpenSSL. Conserva privada la clave PEM (`secrets/vapid-private.pem`); en Render agrega `VAPID_PUBLIC_KEY` y `VAPID_SUBJECT` y el valor PEM como `VAPID_PRIVATE_KEY` (nunca la pegues en chats ni en GitHub). Después de desplegar, entra en NEUMA → Configuración → **Activar notificaciones en este teléfono** y acepta el permiso en Android/Chrome. Repite la activación en cada dispositivo/cuenta que deba recibir avisos.
- La app no se desplegó ni sincronizó. Service worker `neuma-shell-v37`.


### Pasos detallados para activar push en Render (v38)

1. Actualiza el servicio con estos archivos y despliega. `requirements.txt` incluye `pywebpush`; el servidor no pedirá permiso al teléfono hasta que el despliegue confirme claves VAPID disponibles.
2. En una computadora con el proyecto descargado, abre una terminal en la carpeta raíz y ejecuta `./generate_vapid_keys.sh` (en Windows, Git Bash con OpenSSL). Se crea `secrets/vapid-private.pem` y se actualiza `.env`. No incluyas `secrets/` ni `.env` en GitHub.
3. En Render abre el servicio `neuma-music` → **Environment** y agrega/actualiza: `VAPID_PUBLIC_KEY` con el valor público del `.env`; `VAPID_SUBJECT` con `mailto:TU_CORREO`; y `VAPID_PRIVATE_KEY` con la clave privada. Para copiar la privada como una sola línea con `\n` literales (el servidor los convierte en saltos de línea), ejecuta en la carpeta del proyecto: `python -c "from pathlib import Path; print(Path('secrets/vapid-private.pem').read_text().replace('\n', r'\n'))"`. Pega esa salida solo en el campo secreto de Render. **Nunca la compartas por chat ni la subas a Git.**
4. Guarda los cambios de Environment y espera que Render vuelva a quedar **Live**. En Android abre el sitio con HTTPS, inicia sesión, ve a **Configuración** y pulsa **Activar notificaciones en este teléfono**. Acepta el aviso del navegador.
5. En Chrome Android, si antes se negó el permiso, entra a Información del sitio → Permisos → Notificaciones → Permitir (o Chrome → Configuración → Configuración de sitios → Notificaciones). También revisa que Android no tenga las notificaciones del sitio bloqueadas.

El archivo descargable no incluye claves privadas: deben generarse en un dispositivo de confianza y pegarse directamente en el panel protegido de Render.


### Estado push por dispositivo (v39)

- Configuración ahora consulta la suscripción del navegador/dispositivo actual, en vez de considerar como activa cualquier suscripción de la cuenta. Así, activar avisos en la computadora ya no debe ocultar que falta activarlos en Android.
- En el teléfono abre NEUMA en Chrome, inicia sesión y activa las notificaciones desde **Configuración**; permite el aviso de Chrome y habilita las notificaciones de NEUMA/Chrome en Android. La suscripción es independiente por dispositivo.
- Este cambio local aún no se publicó ni sincronizó. Service worker `neuma-shell-v39`.


### Alineación estable de acordes (v40)

- Se eliminó el espaciado tipográfico extra heredado en la cuadrícula de acordes y en la letra monoespaciada. El espaciado acumulativo provocaba que los acordes se desfasaran progresivamente respecto de las palabras, en especial en líneas largas.
- Esta versión corrige la presentación de acordes y la identificación de push por dispositivo de v39. No incluye la integración futura de Cloudflare R2; conserva el límite de archivos de chat que ya tenga el servidor desplegado.
- Service worker `neuma-shell-v40`; no se publica ni sincroniza automáticamente.
