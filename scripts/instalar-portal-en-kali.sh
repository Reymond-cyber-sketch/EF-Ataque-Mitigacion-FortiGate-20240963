#!/usr/bin/env bash
set -euo pipefail
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
mapfile -t contenedores < <(sudo docker ps --filter ancestor=ef-kali:20240963 --format '{{.ID}}')
if [ "${#contenedores[@]}" -ne 1 ]; then
    echo 'Debe existir exactamente un contenedor Kali encendido con la imagen ef-kali:20240963.' >&2
    exit 1
fi
kali_ef=${contenedores[0]}
sudo docker exec -i "$kali_ef" sh -ec 'mkdir -p /lab; cat > /lab/portal_ef.py; python3 -m py_compile /lab/portal_ef.py' < "$script_dir/portal_ef.py"
printf 'Archivo instalado. Para iniciar el portal en esta terminal:\n'
printf 'sudo docker exec -it %s python3 -u /lab/portal_ef.py --data /lab/ef_20240963\n' "$kali_ef"
