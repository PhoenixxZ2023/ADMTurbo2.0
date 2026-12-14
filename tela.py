"""Abre o menu original no contêiner descartável e traduz rótulos fixos."""
import os
import pty
import re
import sys
from pathlib import Path

BOLD=Path('negrito').exists()

def formatar(buf):
    buf = re.sub(rb'(?<!/)ADMRufu(?![.\w/])',b'ADMTURBO 2.0',buf)
    buf = buf.replace(b'IDIOMA / LANGUAGE',b'IDIOMA')
    buf=buf.replace(b'ATKEN and HASH',b'ATOKEN E HASH ')
    buf=buf.replace(b"System has not been booted with systemd as init system (PID 1). Can't operate.",
                    'VISUALIZAÇÃO ISOLADA • ESTADO DOS SERVIÇOS INDISPONÍVEL'.encode())
    buf=buf.replace(b'Failed to connect to bus: Host is down',b'N/D = SEM CONSULTA AO SYSTEMD DA VPS')
    buf=re.sub(rb'(^|[^A-Za-z]|\x1b\[[0-9;]*m)OFF(?![A-Za-z])',rb'\1N/D',buf)
    for label in (b'VENCIDA:',b'BLOQUEADA:',b'TOTAL:'):
        buf=buf.replace(label,b'  '+label)
    if BOLD:
        # Aplique o estilo só após o cálculo da largura pelo executável.
        buf=re.sub(rb'(\x1b\[[0-9;]*m)',lambda m:m[0]+b'\033[1m',buf)
        buf=b'\033[1m'+buf
    return buf

if __name__=='__main__':
    if not Path('/.dockerenv').is_file() or not Path('/run/adm-visual').exists():
        sys.exit('USE O VISUALIZADOR ISOLADO')
    os.environ['PATH']='/etc/ADMRufu2.0/sbin:/etc/ADMRufu2.0/bin:'+os.environ['PATH']
    pending=bytearray()
    def read(fd):
        import select
        data=os.read(fd,4096)
        if not data:
            return b''
        pending.extend(data)
        while len(pending)<16384 and select.select([fd],[],[],0.015)[0]:
            try:
                part=os.read(fd,4096)
            except OSError:
                break
            if not part:
                break
            pending.extend(part)
        result=formatar(bytes(pending))
        pending.clear()
        return result
    status=pty.spawn(['./sbin/menu'],master_read=read)
    sys.exit(os.waitstatus_to_exitcode(status))
