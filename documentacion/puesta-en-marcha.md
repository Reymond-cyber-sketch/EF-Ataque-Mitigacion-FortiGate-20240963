# Puesta en marcha

**Reymond Daniel Guerrero Cruz — 2024 0963**

## Laboratorio existente

El laboratorio ya responde: se capturó el POST, el dominio falso quedó
bloqueado y el legítimo continuó por HTTPS. No se necesita reinstalar ni
volver a pegar la configuración completa para grabar.

1. Mantener encendidos FortiGate, el switch integrado y Kali. El PC Windows
   utiliza VMnet1 y MGMTCloud. Mantener fuera del recorrido los otros nodos.
2. Confirmar los dos puertos Access VLAN 99 del switch y el enlace directo
   de Kali a `port3`. El nombre del nodo se cambia en GNS3 a
   `SW-EF-20240963`; añadir la nota de nombre completo y matrícula.
3. Conservar simultáneamente `192.168.178.1/24` y `10.24.96.10/25` en VMnet1.
   La ruta `10.24.96.128/28` debe apuntar a `10.24.96.1`.
4. Mantener abierta la terminal donde corre el portal. Su cierre detiene
   el servidor. No ejecutar una segunda instancia si la primera responde.
5. Abrir la GUI del FortiGate en `https://10.24.96.1` con la cuenta admin del
   laboratorio. El certificado de administración es independiente del
   certificado del portal legítimo.

## Archivos para reproducir el escenario

- `configuraciones/FGT-20240963.conf`: bloques CLI del escenario del examen.
  Se aplican al equipo existente; no contienen el resto de sus ajustes.
- `configuraciones/SW-LAB.txt`: puertos del switch integrado de GNS3.
- `configuraciones/KALI-20240963-1/interfaces`: red estática del contenedor.
- `configuraciones/Windows/`: direcciones, ruta y resolución local.

## Imagen Kali y portal

La imagen local `ef-kali:20240963` ya contiene Python 3, OpenSSL y tcpdump.
Para construirla en una GNS3 VM con salida a los repositorios de Kali:

```sh
sudo docker build -t ef-kali:20240963 -f scripts/Dockerfile scripts
```

La plantilla GNS3 usa esa imagen, un adaptador, consola telnet y comando
inicial `/bin/bash -i`. Se configuran los directorios persistentes de GNS3
`/etc/network` y `/lab`. El Dockerfile usa Kali rolling, por lo que una
construcción posterior puede obtener paquetes más recientes.

Con Kali encendido, desde la carpeta de este repositorio en GNS3 VM:

```sh
bash scripts/instalar-portal-en-kali.sh
```

El script entrega el comando de inicio para el contenedor detectado. También
puede iniciarse desde la consola Kali, si el archivo ya está en `/lab`:

```sh
python3 -u /lab/portal_ef.py --data /lab/ef_20240963
```

En una segunda terminal de GNS3 VM, consultar la última recepción:

```sh
bash scripts/ver-credenciales-prueba.sh
```

## Resolución de nombres y certificado

En Windows, el archivo `C:\Windows\System32\drivers\etc\hosts` contiene:

```text
10.24.96.130 portal-20240963.test acceso-20240963.test
```

Los siguientes comandos de CMD descargan e instalan la CA local del portal;
ya se ejecutaron en el usuario que mostró la conexión HTTPS correcta:

```bat
curl.exe -f "http://portal-20240963.test/ca-laboratorio.crt" -o "C:\EF\ca-laboratorio.crt"
certutil -user -f -addstore Root "C:\EF\ca-laboratorio.crt"
```

La CA y las claves se generan en `ef_20240963/tls` en Kali. Las claves
privadas no forman parte de este repositorio. Si se regenera la CA, se debe
actualizar la confianza del usuario Windows antes de mostrar HTTPS.

## Grabación

Antes de grabar, permitir temporalmente la entrada del dominio falso en la
lista estática, manteniendo el resto de la configuración. En la grabación,
mostrar el envío de la cuenta ficticia, su recepción y el POST en Wireshark.
Luego cambiar esa misma entrada a Block, visitar otra vez el dominio falso,
mostrar el evento recién generado y abrir el legítimo por HTTPS.

El guion usa la GUI del FortiGate para ese cambio y para consultar el log.
Los archivos `.cli` permiten realizar los mismos cambios desde consola
durante la preparación. Terminar siempre con el dominio falso bloqueado.

## Publicación

Extraer el ZIP. Subir a la raíz del repositorio el contenido de la carpeta
del examen, con README.md al mismo nivel que configuraciones e imagenes.
Publicar el video en YouTube, como público o no listado. Ejecutar
`python scripts/finalizar-entrega.py` en Windows, introducir ambos enlaces
reales y subir el README actualizado. Entregar el TXT de dos líneas que se
crea en la raíz. El TXT del guion es una ayuda para grabar y no sustituye
el archivo de enlaces solicitado por el examen.
