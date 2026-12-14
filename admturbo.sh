#!/bin/bash
# Instalador independente do painel ADMTurbo. O arquivo Python é verificado antes da execução.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 077
if (( EUID != 0 )); then
    echo 'EXECUTE COMO ROOT.' >&2
    exit 1
fi
url=https://raw.githubusercontent.com/PhoenixxZ2023/ADMTurbo2.0/34b390197122f24308857cd8b9c4302427216db7/admturbo.py
sha=9b1373c9ed153da8b2e165dcc6087726e533afbef96859b9e773864daed472c2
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
