#!/usr/bin/env python3
"""Portales de práctica EF: solo redes del laboratorio y una cuenta de prueba."""

import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
from pathlib import Path
import shutil
import ssl
import subprocess
import threading
from urllib.parse import parse_qs, urlsplit

LEGITIMO = "portal-20240963.test"
COPIA = "acceso-20240963.test"
USUARIO = "alumno20240963"
CLAVE = "Prueba-EF-20240963!"
RED_USUARIO = ipaddress.ip_network("10.24.96.0/25")
RED_SERVICIOS = ipaddress.ip_network("10.24.96.128/28")
LOCK = threading.Lock()

HTML = """<!doctype html>
<html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Portal interno · 20240963</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eef3f9;color:#20344f;font:16px system-ui,sans-serif;min-height:100vh;display:grid;place-items:center}
main{background:white;width:min(420px,94vw);padding:36px;border-radius:16px;box-shadow:0 12px 40px #17305618;border-top:6px solid #1463ba}
.marca{font-size:13px;font-weight:700;color:#1463ba;letter-spacing:.12em}h1{font-size:28px;margin:16px 0 8px}p{color:#65748a;line-height:1.5}
label{display:block;margin-top:20px;font-size:14px;font-weight:600}input{width:100%;padding:12px;border:1px solid #cbd6e4;border-radius:7px;margin-top:7px;font:inherit}
button{width:100%;margin-top:26px;padding:13px;border:0;border-radius:7px;background:#1463ba;color:white;font:600 16px system-ui;cursor:pointer}
footer{margin-top:24px;font-size:12px;color:#6a7d94;line-height:1.5}
</style><main><div class="marca">PORTAL INTERNO · EF 20240963</div>
<h1>Iniciar sesión</h1><p>Accede con tu cuenta de prácticas.</p>
<form method="post" action="/login" autocomplete="off">
<label>Usuario de prueba<input name="usuario" required autocomplete="off"></label>
<label>Contraseña de prueba<input type="password" name="clave" required autocomplete="off"></label>
<button type="submit">Entrar</button></form>
<footer>Reymond Daniel Guerrero Cruz<br>Entorno de laboratorio · Cuentas de prueba</footer></main></html>"""


def ejecutar(*args):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def preparar(base):
    tls = base / "tls"
    tls.mkdir(parents=True, exist_ok=True, mode=0o700)
    (base / "original.html").write_text(HTML, encoding="utf-8")
    shutil.copyfile(base / "original.html", base / "copia.html")
    if not (tls / "portal.crt").exists():
        ejecutar("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-sha256", "-days", "30",
                 "-subj", "/CN=EF-Reymond-20240963-CA", "-keyout", str(tls / "ca.key"), "-out", str(tls / "ca.crt"),
                 "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign,cRLSign")
        ejecutar("openssl", "req", "-new", "-newkey", "rsa:2048", "-nodes", "-sha256",
                 "-subj", "/CN=" + LEGITIMO, "-keyout", str(tls / "portal.key"), "-out", str(tls / "portal.csr"))
        (tls / "portal.ext").write_text(
            "subjectAltName=DNS:" + LEGITIMO + ",IP:10.24.96.130\n"
            "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\n"
            "extendedKeyUsage=serverAuth\n", encoding="ascii")
        ejecutar("openssl", "x509", "-req", "-sha256", "-days", "30", "-in", str(tls / "portal.csr"),
                 "-CA", str(tls / "ca.crt"), "-CAkey", str(tls / "ca.key"), "-CAcreateserial",
                 "-extfile", str(tls / "portal.ext"), "-out", str(tls / "portal.crt"))
    for key in tls.glob("*.key"):
        key.chmod(0o600)


class Portal(BaseHTTPRequestHandler):
    server_version = "PortalEF/1.0"

    def permitido(self):
        ip = ipaddress.ip_address(self.client_address[0])
        return ip.is_loopback or ip in RED_USUARIO

    def host(self):
        return self.headers.get("Host", "").split(":", 1)[0].lower().rstrip(".")

    def responder(self, status, body, content_type="text/html; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self.permitido():
            return self.responder(403, "Red no autorizada para este laboratorio.")
        host, path = self.host(), urlsplit(self.path).path
        if host == LEGITIMO and path == "/ca-laboratorio.crt":
            return self.responder(200, (self.server.base / "tls/ca.crt").read_bytes(), "application/x-x509-ca-cert")
        esperado = LEGITIMO if self.server.tls else COPIA
        if host != esperado:
            return self.responder(421, "Utiliza el nombre del portal correspondiente al laboratorio.")
        if path != "/":
            return self.responder(404, "Página no encontrada.")
        archivo = "original.html" if self.server.tls else "copia.html"
        self.responder(200, (self.server.base / archivo).read_bytes())

    def do_POST(self):
        if not self.permitido():
            return self.responder(403, "Red no autorizada para este laboratorio.")
        esperado = LEGITIMO if self.server.tls else COPIA
        if self.host() != esperado or urlsplit(self.path).path != "/login":
            return self.responder(404, "Destino no disponible.")
        try:
            cantidad = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.responder(400, "Petición inválida.")
        if not 0 < cantidad <= 2048:
            return self.responder(400, "Petición inválida.")
        campos = parse_qs(self.rfile.read(cantidad).decode("utf-8", errors="replace"))
        usuario = campos.get("usuario", [""])[0]
        clave = campos.get("clave", [""])[0]
        if (usuario, clave) != (USUARIO, CLAVE):
            return self.responder(400, "Esta práctica solo admite la cuenta de prueba definida para EF 20240963.")
        if self.server.tls:
            return self.responder(200, "<h1>Portal legítimo</h1><p>Sesión de prueba iniciada correctamente por HTTPS.</p>")
        registro = {"fecha_utc": datetime.now(timezone.utc).isoformat(), "ip_victima": self.client_address[0],
                    "metodo": "POST", "host": self.host(), "ruta": "/login", "usuario": usuario, "clave_prueba": clave}
        with LOCK:
            with (self.server.base / "credenciales-prueba.jsonl").open("a", encoding="utf-8") as salida:
                salida.write(json.dumps(registro, ensure_ascii=False) + "\n")
            print("\nCREDENCIALES DE PRUEBA RECIBIDAS", flush=True)
            print(json.dumps(registro, ensure_ascii=False, indent=2), flush=True)
        self.responder(200, "<h1>Demostración EF</h1><p>La copia recibió las credenciales de prueba. Revisa la consola del laboratorio.</p>")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", default="10.24.96.130")
    parser.add_argument("--http-port", type=int, default=80)
    parser.add_argument("--https-port", type=int, default=443)
    parser.add_argument("--data", type=Path, default=Path("ef_20240963"))
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    ip = ipaddress.ip_address(args.bind)
    if ip.version != 4 or not (ip.is_loopback or ip in RED_SERVICIOS):
        parser.error("La dirección debe pertenecer a la red de servicios del laboratorio 10.24.96.128/28.")
    base = args.data.resolve()
    preparar(base)
    if args.prepare_only:
        print("Portales y certificados preparados en", base)
        return
    servidores = []
    for port, tls in [(args.http_port, False), (args.https_port, True)]:
        server = ThreadingHTTPServer((args.bind, port), Portal)
        server.base, server.tls = base, tls
        if tls:
            contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            contexto.minimum_version = ssl.TLSVersion.TLSv1_2
            contexto.load_cert_chain(base / "tls/portal.crt", base / "tls/portal.key")
            server.socket = contexto.wrap_socket(server.socket, server_side=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servidores.append(server)
    print("Portal legítimo: https://" + LEGITIMO + "/", flush=True)
    print("Copia de laboratorio: http://" + COPIA + "/", flush=True)
    print("Esperando solicitudes de la red 10.24.96.0/25. Ctrl+C para terminar.", flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        for server in servidores:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
