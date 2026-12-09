# Ataque y mitigación de un portal falso

**Reymond Daniel Guerrero Cruz — 2024 0963**  
**Link del video demostrativo:** https://www.youtube.com/watch?v=Ew9KCkROQRY

**Fecha de las pruebas:** 9 de diciembre de 2026

## Propósito

Analizar la exposición de credenciales de prueba al utilizar una copia de
un portal interno por HTTP y aplicar un filtro de URL en FortiGate para
bloquear ese destino, conservando el portal legítimo disponible mediante
HTTPS. Las pruebas corresponden a equipos propios en una red de laboratorio
y utilizan una cuenta ficticia.

## Topología

![Topología lógica del laboratorio](imagenes/00-topologia.png)

El PC Windows se conecta a FortiGate a través de VMnet1, MGMTCloud y el switch
Ethernet integrado de GNS3. FortiGate separa la red de usuarios de la red de
servicios. Kali aloja el portal original HTTPS y la copia HTTP en una misma
dirección IP, con nombres y puertos diferentes.

| Componente | Plataforma | Función |
| --- | --- | --- |
| FGT-20240963 | FortiOS 7.4.12 | Enrutamiento, políticas y filtro de URL |
| SW-LAB | Switch Ethernet integrado de GNS3 | Segmento Access VLAN 99 |
| KALI-20240963-1 | Kali Linux en Docker | Servicios HTTP y HTTPS del laboratorio |
| PC usuario | Windows | Navegador y análisis de tráfico con Wireshark |
| GNS3 VM | VMware | Virtualización y administración del laboratorio |

## Direccionamiento

| Equipo | Interfaz | Dirección | Función |
| --- | --- | --- | --- |
| PC Windows | VMnet1 | 10.24.96.10/25 | Usuario de prueba |
| PC Windows | VMnet1, adicional | 192.168.178.1/24 | Gestión de GNS3 VM |
| FGT-20240963 | port2 | 10.24.96.1/25 | Gateway de usuarios |
| FGT-20240963 | port2, secundaria | 192.168.178.2/24 | Administración |
| FGT-20240963 | port3 | 10.24.96.129/28 | Gateway de servicios |
| KALI-20240963-1 | eth0 | 10.24.96.130/28 | Portales del laboratorio |
| GNS3 VM | eth0 | 192.168.178.128/24 | Servidor de virtualización |

La ruta del PC hacia `10.24.96.128/28` utiliza `10.24.96.1` como siguiente salto.
Los nombres de los portales se resuelven mediante el archivo `hosts` de Windows:

```text
10.24.96.130 portal-20240963.test acceso-20240963.test
```

## Portal original y copia

El programa [portal_ef.py](scripts/portal_ef.py) genera la página original y
una copia con el mismo contenido visual. Ambos formularios utilizan
`POST /login`, pero sus destinos tienen diferente nombre y transporte.

| Portal | Dirección | Transporte |
| --- | --- | --- |
| Legítimo | `https://portal-20240963.test/` | HTTPS, TCP 443 |
| Copia de prueba | `http://acceso-20240963.test/` | HTTP, TCP 80 |

La cuenta ficticia admitida es `alumno20240963`, con clave de prueba
`Prueba-EF-20240963!`. El código del servicio HTTP registra esa pareja en la
consola y en `/lab/ef_20240963/credenciales-prueba.jsonl` cuando recibe el
formulario. El servicio HTTPS devuelve la respuesta de sesión legítima.

### Antes: portal original

![Página original del laboratorio](imagenes/01-antes-portal-original.png)

### Ataque: petición HTTP con credenciales de prueba

![Petición POST con los campos de prueba visibles](imagenes/02-ataque-post-credenciales.png)

El paquete 97 muestra una petición `POST /login` desde `10.24.96.10` hacia
`10.24.96.130:80`, con el encabezado `Host: acceso-20240963.test`. La sección
`HTML Form URL Encoded` contiene el usuario y la clave ficticios en texto
legible. El formulario utiliza HTTP y sus campos no están cifrados durante
el transporte.

La copia y el original comparten apariencia, pero el sitio falso utiliza
`acceso-20240963.test` por HTTP, mientras el legítimo utiliza
`portal-20240963.test` por HTTPS.

## Mitigación

La lista estática `EF-URL-20240963` contiene una entrada Simple con acción
Block para `acceso-20240963.test`. El perfil `EF-BLOQUEO-20240963` aplica esa
lista al tráfico de la política HTTP número 2.

| Política | Entrada → salida | Servicios | Control |
| --- | --- | --- | --- |
| 1: EF-HTTPS-PING | port2 → port3 | HTTPS y PING | Acceso al segmento de servicios |
| 2: EF-HTTP | port2 → port3 | HTTP | Perfil EF-BLOQUEO-20240963 |

Ambas políticas operan sin NAT y con registro habilitado. El bloqueo se basa
en la lista local de URL. La política HTTPS conserva el acceso al portal
legítimo, cuyo certificado está emitido por una CA del laboratorio instalada
en el almacén de confianza del usuario Windows.

El filtro de URL restringe el destino falso definido para la prueba. HTTPS
cifra el transporte y permite validar el nombre del portal frente a la CA
de confianza. La presencia de HTTPS por sí sola no garantiza que un sitio
sea legítimo; la verificación del dominio sigue siendo necesaria.

### Después: sitio falso bloqueado

![Bloqueo del sitio falso por FortiGate](imagenes/03-despues-sitio-falso-bloqueado.png)

El [evento de FortiGate](evidencias/fortigate-bloqueo.log) identifica el
control como `webfilter`, con evento `urlfilter`, acción `blocked` y origen
de bloqueo `Local URLfilter Block`.

| Campo del evento | Valor |
| --- | --- |
| Origen | 10.24.96.10 |
| Destino | 10.24.96.130:80 |
| Host | acceso-20240963.test |
| Política | 2 |
| Perfil | EF-BLOQUEO-20240963 |
| Acción | blocked |

La hora del evento es `2026-12-09 07:24:04 -0800`, equivalente a
`2026-12-09 11:24:04 -0400`.

### Después: portal legítimo por HTTPS

![Portal legítimo disponible mediante HTTPS](imagenes/04-despues-portal-legitimo-https.png)

El navegador muestra `https://portal-20240963.test` y el formulario legítimo
permanece disponible después del bloqueo del dominio falso.

## Resultados

| Prueba | Resultado | Evidencia |
| --- | --- | --- |
| Envío de la cuenta ficticia por HTTP | Campos legibles en la captura | POST, paquete 97 |
| Visita al sitio falso después del filtro | Acceso bloqueado | Página de bloqueo y evento webfilter |
| Acceso al sitio legítimo después del filtro | Formulario disponible por HTTPS | Captura del navegador |

## Archivos

| Carpeta | Contenido |
| --- | --- |
| `configuraciones/` | Configuración funcional de FortiGate, puertos del switch y red de los equipos finales |
| `datos/` | Tabla de direccionamiento |
| `diagramas/` | Fuente del diagrama lógico |
| `imagenes/` | Topología y capturas del antes, ataque y después |
| `evidencias/` | Evento de bloqueo, análisis de resultados y sumas SHA-256 |
| `scripts/` | Portal, Dockerfile y utilidades del laboratorio |
| `documentacion/` | Arquitectura y funcionamiento de los servicios |

## Referencia técnica

[Fortinet: Static URL filter](https://docs.fortinet.com/document/fortigate/7.4.8/administration-guide/371670/static-url-filter).
