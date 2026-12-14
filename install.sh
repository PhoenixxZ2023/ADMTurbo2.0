#!/bin/bash
# Esta revisão não chama o instalador ELF legado.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
case "${1:-}" in
  --verificar)
    sha256sum --strict --quiet -c SHA256SUMS
    printf '\033[1mBINÁRIOS CONFERIDOS COM O INVENTÁRIO LOCAL.\033[0m\n'
    python3 -I -B testar_idioma.py
    ;;
  --idioma)
    shift
    python3 -I -B traduzir.py locale "$@"
    ;;
  *)
    printf '\033[1m%s\033[0m\n' 'ADMTURBO 2.0 • REVISÃO DE SEGURANÇA' \
      'O INSTALADOR LEGADO NÃO SERÁ EXECUTADO.' \
      'CONFERIR ARQUIVOS E TRADUÇÕES • bash install.sh --verificar' \
      'GERAR CATÁLOGOS NO PROJETO • bash install.sh --idioma' >&2
    exit 2
    ;;
esac
