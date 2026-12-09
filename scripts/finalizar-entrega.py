#!/usr/bin/env python3
"""Añade los enlaces reales al README y crea el TXT de entrega del examen."""
from pathlib import Path
from urllib.parse import urlsplit

def pedir_url(mensaje, hosts):
    while True:
        valor = input(mensaje).strip()
        url = urlsplit(valor)
        host = (url.hostname or '').lower()
        if url.scheme == 'https' and host in hosts and url.path.strip('/'):
            return valor
        print('Escribe una URL HTTPS completa del servicio indicado.')

def main():
    raiz = Path(__file__).resolve().parent.parent
    repo = pedir_url('URL real del repositorio de GitHub: ', {'github.com', 'www.github.com'})
    video = pedir_url('URL real del video de YouTube: ', {'youtube.com', 'www.youtube.com', 'youtu.be', 'm.youtube.com'})
    readme = raiz / 'README.md'
    texto = readme.read_text(encoding='utf-8')
    if texto.startswith('[Ver demostración en YouTube]('):
        texto = texto.split('\n', 2)[2]
    readme.write_text('[Ver demostración en YouTube](' + video + ')\n\n' + texto, encoding='utf-8')
    salida = raiz / 'ReymondDanielGuerreroCruz_20240963_EF.txt'
    salida.write_text(repo + '\n' + video + '\n', encoding='utf-8')
    print('README actualizado y archivo de entrega creado:', salida.name)

if __name__ == '__main__':
    main()
