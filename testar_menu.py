import os
import time
import pty
import re
import subprocess
import select
from pathlib import Path

def conferir():
    os.environ['TERM']='xterm'
    master,slave=pty.openpty()
    with subprocess.Popen(['bash','visualizar.sh',str(Path(os.environ['RUNNER_TEMP'])/'painel')],
                          stdin=slave,stdout=slave,stderr=slave) as p:
        os.close(slave)
        raw=b''
        phase=0
        until=time.monotonic()+95
        try:
            while time.monotonic()<until and len(raw)<1500000:
                if not select.select([master],[],[],1)[0]:
                    if p.poll() is not None:
                        break
                    continue
                try:
                    buf=os.read(master,8192)
                except OSError:
                    break
                if not buf:
                    break
                raw+=buf
                if phase==0 and len(raw)>100000:
                    raw=raw[-9000:]
                screen=re.sub(rb'\x1b\[[0-9;?]*[a-zA-Z]',b'',raw).decode(errors='replace')
                if 'length_error' in screen or 'Aborted' in screen:
                    raise RuntimeError('FALHA NO MÓDULO')
                if phase==0 and 'ESCOLHA UMA OPÇÃO' in screen:
                    assert 'GERENCIAR CONTAS' in screen and 'ADMTURBO 2.0' in screen
                    assert 'IDIOMA / LANGUAGE' not in screen
                    os.write(master,b'2\n')
                    phase=1
                elif phase==1 and 'GERENCIADOR DE PROTOCOLOS' in screen and 'VOLTAR' in screen:
                    assert 'HCR CUSTOM' in screen and 'BHTTP TUNNEL' in screen
                    assert 'ATOKEN E HASH' in screen and '[N/D]' in screen and '[OFF]' not in screen
                    assert 'Failed to connect to bus' not in screen
                    os.write(master,b'0\n')
                    phase=2
                elif phase==2 and screen.count('GERENCIAR CONTAS')>=2:
                    os.write(master,b'8\n')
                    phase=3
        finally:
            os.close(master)
            if p.poll() is None and phase!=3:
                p.kill()
            data=re.sub(rb'\x1b\[[0-9;?]*[a-zA-Z]',b'',raw).decode(errors='replace')
            for row in data.splitlines()[-85:]:
                print('TELA |', ''.join(c for c in row if c.isprintable())[:125])
            print('ETAPA',phase)
        try:
            rc=p.wait(timeout=8)
        except subprocess.TimeoutExpired:
            p.kill()
            raise
        assert phase==3 and rc==0, rc

if __name__=='__main__':
    conferir()
