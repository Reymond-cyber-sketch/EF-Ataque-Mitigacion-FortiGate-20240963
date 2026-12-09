# Arquitectura y funcionamiento

**Reymond Daniel Guerrero Cruz — 2024 0963**

## Segmentación y recorrido del tráfico

La red de usuarios es `10.24.96.0/25` y la red de servicios es
`10.24.96.128/28`. FortiGate tiene una interfaz directamente conectada a cada
una. El PC Windows usa una ruta estática hacia la red de servicios a través
de `10.24.96.1`; Kali utiliza `10.24.96.129` como gateway.

El recorrido de una petición del navegador es:

PC Windows → VMnet1 → MGMTCloud → SW-LAB → FortiGate port2 → port3 → Kali eth0.

Los puertos Ethernet1 y Ethernet2 del switch pertenecen a la VLAN 99 en modo
Access. El enlace entre FortiGate port3 y Kali es directo.

## Administración

| Servicio | Dirección |
| --- | --- |
| GUI FortiGate, red de usuarios | https://10.24.96.1 |
| GUI FortiGate, red de gestión | https://192.168.178.2 |
| GNS3 VM | 192.168.178.128 |

VMnet1 mantiene las direcciones `10.24.96.10/25` y `192.168.178.1/24` en el
PC Windows. La primera identifica al usuario de la prueba y la segunda
proporciona conectividad de administración hacia GNS3 VM.

## Contenedor Kali

La imagen local `ef-kali:20240963` está definida por `scripts/Dockerfile`,
basada en Kali rolling, e incluye Python 3, OpenSSL, tcpdump, iproute2,
iputils-ping, curl y certificados CA. El directorio de trabajo es `/lab` y
el comando inicial del contenedor es `/bin/bash -i`.

| Parámetro de red | Valor |
| --- | --- |
| Interfaz | eth0 |
| Dirección | 10.24.96.130 |
| Máscara | 255.255.255.240 |
| Gateway | 10.24.96.129 |

## Servicio del portal

`portal_ef.py` utiliza la biblioteca estándar de Python y OpenSSL para
publicar dos servicios simultáneos:

- HTTP, TCP 80: copia del portal en `acceso-20240963.test`.
- HTTPS, TCP 443: original en `portal-20240963.test`.

La ejecución del servicio utiliza:

```sh
python3 -u /lab/portal_ef.py --data /lab/ef_20240963
```

El programa genera `original.html` y `copia.html` con el mismo contenido.
Valida el nombre de destino del encabezado Host y limita las solicitudes a
la red de usuarios del laboratorio o a loopback. La cuenta admitida es
`alumno20240963`, con clave ficticia `Prueba-EF-20240963!`.

El servicio HTTP almacena la recepción de esa cuenta en formato JSONL:

| Campo | Contenido |
| --- | --- |
| fecha_utc | Instante de recepción en UTC |
| ip_victima | Dirección del cliente |
| metodo | POST |
| host | acceso-20240963.test |
| ruta | /login |
| usuario | Cuenta ficticia del laboratorio |
| clave_prueba | Clave ficticia del laboratorio |

El servicio HTTPS responde a la cuenta admitida con una confirmación de
sesión legítima. La captura HTTP analizada corresponde al paquete 97.

## Resolución local y certificados

Ambos nombres `.test` resuelven a `10.24.96.130` mediante el archivo hosts
del PC. La CA local firma el certificado del portal HTTPS; el certificado
contiene el nombre `portal-20240963.test` y la IP `10.24.96.130` como SAN.
La vigencia generada es de 30 días y la versión mínima de TLS es 1.2.

El certificado público de la CA se sirve en `/ca-laboratorio.crt` usando el
nombre del portal legítimo. La confianza se establece en el almacén de
certificados del usuario Windows. El certificado de administración del
FortiGate pertenece a un servicio diferente del portal del laboratorio.

## Filtrado y registros

La configuración funcional del FortiGate está expresada en bloques CLI en
`configuraciones/FGT-20240963.conf`. La política 1 permite HTTPS y ping desde
port2 hacia port3. La política 2 permite HTTP bajo el perfil de filtro web
`EF-BLOQUEO-20240963`. La política 3 está deshabilitada.

La lista `EF-URL-20240963`, tabla 20, aplica Block al nombre de la copia.
El perfil utiliza inspección flow y la lista local. El registro en memoria
contiene el evento `urlfilter` con acción `blocked` para el acceso HTTP
desde `10.24.96.10` hacia `10.24.96.130`.
