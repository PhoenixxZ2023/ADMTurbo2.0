#!/bin/bash
# Instalador independente do painel ADMTurbo. O arquivo Python é verificado antes da execução.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 077
if (( EUID != 0 )); then
    echo 'EXECUTE COMO ROOT.' >&2
    exit 1
fi
url=https://raw.githubusercontent.com/PhoenixxZ2023/ADMTurbo2.0/d4a0618955a1c8af8ed1a8cd32f6bc3a766a9f84/admturbo.py
sha=d81ab92bac22b5b920b8217ebb457e634eb20cc6354807bed334a090e8dbe6c3
arquivo=$(mktemp /tmp/admturbo.XXXXXXXX)
trap 'rm -f -- "$arquivo"' EXIT
if command -v curl >/dev/null; then
    curl -q -fsSL --proto '=https' --retry 2 --max-time 60 -o "$arquivo" "$url"
elif command -v wget >/dev/null; then
    wget --https-only --tries=3 --timeout=30 -qO "$arquivo" "$url"
else
    echo 'INSTALE CURL OU WGET.' >&2
    exit 1
fi
printf '%s  %s\n' "$sha" "$arquivo" | sha256sum -c -
/usr/bin/python3 -I -B "$arquivo" --instalar
printf '\033[1mABRA O PAINEL COM O COMANDO admturbo\033[0m\n'
