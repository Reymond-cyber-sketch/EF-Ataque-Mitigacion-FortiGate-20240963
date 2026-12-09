# Examen final: ataque y mitigación

**Reymond Daniel Guerrero Cruz — 2024 0963**  
**Correo:** 20240963@itla.edu.do

## Propósito

Mostrar cómo una copia de un portal interno puede recibir credenciales de
prueba y cómo un filtro de URL en FortiGate impide volver a visitar esa copia,
conservando disponible el portal legítimo mediante HTTPS.

El escenario utiliza únicamente el laboratorio propio y una cuenta ficticia.
Se reutiliza la infraestructura de GNS3, con evidencias nuevas del examen del
9 de diciembre de 2026. Los equipos de la práctica anterior quedan fuera del
segmento activo de esta demostración.

## Topología

![Diagrama lógico del segmento activo](imagenes/00-topologia.png)

El PC Windows actúa como usuario. Llega al switch mediante VMnet1 y MGMTCloud.
FortiGate enruta entre la red del usuario y la red de servicios. Kali aloja
tanto el original HTTPS como su copia HTTP, en una misma IP y con nombres y
puertos diferentes, para mantener el escenario en dos equipos finales.

El diagrama es una representación lógica, no una captura de ejecución.
El switch integrado se identifica inicialmente como `SW-LAB`; la etiqueta de
la grabación es `SW-EF-20240963`. La nota de autoría de la topología debe mostrar
**Reymond Daniel Guerrero Cruz — 2024 0963**.

## Direccionamiento

| Equipo | Interfaz | Dirección | Función |
| --- | --- | --- | --- |
| PC Windows | VMnet1 | 10.24.96.10/25 | Usuario de prueba |
| PC Windows | VMnet1, adicional | 192.168.178.1/24 | Gestión de GNS3 VM |
| FGT-20240963 | port2 | 10.24.96.1/25 | Gateway de usuarios |
| FGT-20240963 | port2, secundaria | 192.168.178.2/24 | Administración |
| FGT-20240963 | port3 | 10.24.96.129/28 | Gateway de servicios |
| KALI-20240963-1 | eth0 | 10.24.96.130/28 | Ambos portales del laboratorio |
| GNS3 VM | eth0 | 192.168.178.128/24 | Virtualización y SSH |

La ruta del PC hacia `10.24.96.128/28` utiliza `10.24.96.1` como siguiente salto.
Los nombres `.test` se resuelven mediante el archivo local `hosts` del PC.
No se utiliza un filtro DNS para esta mitigación.

## Plataforma y configuración

- FortiGate del laboratorio: FortiOS 7.4.12.
- Switch Ethernet integrado de GNS3, configurado desde su ventana de puertos.
- Kali Linux en Docker: imagen local `ef-kali:20240963`.
- PC usuario: Windows con navegador y Wireshark.

La preparación del FortiGate se realizó por CLI. El archivo
[FGT-20240963.conf](configuraciones/FGT-20240963.conf) reúne los bloques
funcionales del examen para el equipo existente; no es una copia completa
de todos sus ajustes. Utiliza las políticas 1 y 2, y desactiva la política 3.
Los ajustes ajenos al examen no se exportan en este paquete.

[SW-LAB.txt](configuraciones/SW-LAB.txt) documenta los dos puertos activos del
switch integrado, que no ofrece un comando de exportación de configuración.
Las configuraciones de los equipos finales están separadas en sus carpetas.

## Ataque: copia de un portal propio

`portal_ef.py` escribe una página original y una copia del mismo contenido.
El usuario distingue ambos destinos mediante el dominio y el protocolo:

| Portal | Dirección | Transporte |
| --- | --- | --- |
| Legítimo | `https://portal-20240963.test/` | HTTPS, TCP 443 |
| Copia de prueba | `http://acceso-20240963.test/` | HTTP, TCP 80 |

La única cuenta admitida es `alumno20240963`, con clave ficticia
`Prueba-EF-20240963!`. Cuando esa cuenta se envía a la copia, el programa
muestra el registro en su consola y lo añade a
`/lab/ef_20240963/credenciales-prueba.jsonl`. No registra otras parejas de
credenciales. El portal legítimo permite la sesión de prueba por HTTPS.

### Antes: página de inicio de sesión

![Página original creada para el examen](imagenes/01-antes-portal-original.png)

Esta imagen muestra la página inicial. La comprobación del nombre y de HTTPS
se ve en la captura posterior, que conserva la barra del navegador.

### Ataque: petición con la cuenta de prueba

![POST HTTP y campos de prueba visibles en Wireshark](imagenes/02-ataque-post-credenciales.png)

En el paquete seleccionado, número 97, el PC `10.24.96.10` envía un
`POST /login` a `10.24.96.130:80`. Wireshark muestra los campos de la cuenta
de prueba en `HTML Form URL Encoded`. En HTTP estos campos son legibles
para quien capture ese tráfico. Los formularios son visualmente iguales;
el destino falso usa otro dominio y carece de HTTPS.

## Mitigación

La lista `EF-URL-20240963` bloquea `acceso-20240963.test`. El perfil
`EF-BLOQUEO-20240963` aplica esa lista a la política HTTP número 2, entre
`port2` y `port3`, con registro habilitado. El filtrado utiliza la lista local.

La política 1 permite HTTPS y ping hacia el segmento de servicios. No se
utiliza NAT entre las dos redes. El portal legítimo presenta un certificado
emitido por una CA del laboratorio, instalada como confianza en el usuario
Windows que realiza la demostración. HTTPS cifra el transporte y permite
comprobar la identidad del nombre frente a esa CA; un sitio falso también
podría usar HTTPS, por lo que el dominio continúa siendo importante.

La regla bloquea el nombre falso definido para el examen. No equivale a
detectar automáticamente todos los dominios de suplantación posibles.

### Después: copia bloqueada

![FortiGate bloqueando el dominio de la copia](imagenes/03-despues-sitio-falso-bloqueado.png)

El [log original del bloqueo](evidencias/fortigate-bloqueo.log) registra
`action="blocked"`, `subtype="webfilter"`, `eventtype="urlfilter"`,
`hostname="acceso-20240963.test"` y `policyid=2`. La causa es
`Local URLfilter Block`, aunque el encabezado genérico de la página mencione
Intrusion Prevention. El control demostrado es el filtro de URL.

### Después: portal legítimo disponible por HTTPS

![Portal legítimo por HTTPS después de aplicar el bloqueo](imagenes/04-despues-portal-legitimo-https.png)

El formulario legítimo continúa disponible mientras el dominio falso está
bloqueado. El log conserva la hora del FortiGate, `07:24:04` con zona `-0800`;
equivale a `11:24:04` en UTC-4 el 9 de diciembre de 2026.

## Resultados observados

| Prueba | Resultado | Evidencia |
| --- | --- | --- |
| POST HTTP de la cuenta de prueba | Usuario y clave ficticios legibles | Paquete 97 en Wireshark |
| Visita al dominio falso con filtro | Página de bloqueo | Captura del navegador y log FortiGate |
| Acceso al legítimo tras el bloqueo | Formulario disponible por HTTPS | Captura con URL y conexión HTTPS |

Las capturas y el log son evidencias del examen; no sustituyen la ejecución
en vivo. El paquete no incorpora un PCAP ni un registro JSONL reconstruidos.

## Organización

| Carpeta | Contenido |
| --- | --- |
| `configuraciones/` | FortiGate, switch, red de Kali y estado de red de Windows |
| `datos/` | Tabla de direccionamiento CSV |
| `diagramas/` | Fuente del diagrama lógico |
| `imagenes/` | Diagrama y capturas nuevas del antes, ataque y después |
| `evidencias/` | Log real y lectura de resultados |
| `scripts/` | Portal, Dockerfile, utilidades y cambios de filtro |
| `documentacion/` | Puesta en marcha y entrega |

## Ejecución y entrega

[Puesta en marcha](documentacion/puesta-en-marcha.md) describe los archivos y
las comprobaciones. El TXT del guion se entrega por separado para facilitar
la grabación. Se muestra el ataque y la recepción en directo antes de
bloquear, después el bloqueo y su log, y finalmente HTTPS legítimo.

Para incorporar los enlaces reales, ejecutar desde el repositorio:

```console
python scripts/finalizar-entrega.py
```

El programa coloca el enlace del video al inicio de este README y crea
`ReymondDanielGuerreroCruz_20240963_EF.txt` con la URL del repositorio y la URL
del video, en ese orden y en dos líneas. Se utilizan los enlaces definitivos
de GitHub y YouTube. El video debe ser público o no listado, con cara, voz,
fecha y hora visibles, y durar como máximo diez minutos.

## Referencia técnica

[Fortinet: Static URL filter](https://docs.fortinet.com/document/fortigate/7.4.8/administration-guide/371670/static-url-filter).
