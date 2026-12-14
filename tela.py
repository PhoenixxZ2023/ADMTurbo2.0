"""Abre o menu original no contêiner descartável e traduz rótulos fixos."""
import os
import pty
import re
import sys
from pathlib import Path

def formatar(buf):
    buf = re.sub(rb'(?<![/\w])ADMRufu(?![.\w/])',b'\033[1mADMTURBO 2.0\033[22m',buf)
    buf = buf.replace(b'IDIOMA / LANGUAGE',b'\033[1mIDIOMA\033[22m')
    for label in (b'VENCIDA:',b'BLOQUEADA:',b'TOTAL:'):
        buf=buf.replace(label,b'  '+label)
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
