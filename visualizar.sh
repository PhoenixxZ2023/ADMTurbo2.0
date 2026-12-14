#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
dir=$(realpath -e -- "${1:?INFORME A PASTA DO PAINEL}")
[[ -f $dir/SHA256SUMS && -x $dir/sbin/menu && ! -L $dir/sbin/menu ]] || exit 1
(cd "$dir" && sha256sum --quiet --strict -c SHA256SUMS)
docker build -q -t admturbo-visual:local - < Dockerfile.menu
exec docker run --rm -it --network none --read-only --cap-drop=ALL --pids-limit=56 \
  --memory=256m --cpus=1 --security-opt=no-new-privileges --log-driver=none \
  --tmpfs /tmp:rw,nosuid,nodev,noexec,size=8m --tmpfs /root/ADMRufu:rw,nosuid,nodev,noexec,size=4m \
  --mount "type=bind,src=$dir,dst=/etc/ADMRufu2.0,readonly" \
  admturbo-visual:local python3 -I -B tela.py
