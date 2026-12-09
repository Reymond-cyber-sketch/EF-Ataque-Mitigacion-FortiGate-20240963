#!/usr/bin/env bash
set -euo pipefail
mapfile -t contenedores < <(sudo docker ps --filter ancestor=ef-kali:20240963 --format '{{.ID}}')
if [ "${#contenedores[@]}" -ne 1 ]; then
    echo 'Debe existir exactamente un contenedor Kali encendido con la imagen ef-kali:20240963.' >&2
    exit 1
fi
sudo docker exec "${contenedores[0]}" tail -n 1 /lab/ef_20240963/credenciales-prueba.jsonl
