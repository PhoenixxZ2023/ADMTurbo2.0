"""Testes de instalação para o Docker e as máquinas descartáveis do CI."""
from pathlib import Path
import os
import runpy
import sys
import subprocess
from unittest.mock import patch

a=runpy.run_path('admturbo.py')
if sys.argv[1:]==['apt']:
    assert Path('/descartavel').is_file() and Path('/usr/sbin/policy-rc.d').exists()
    a['instalar']()
    for i,pkg in a['PACOTES'].items():
        with patch('builtins.input',return_value='s'):
            a['instalar_apt'](i)
        assert a['instalado'](pkg)
        a['instalar_apt'](i)
        print('APROVADO • APT',pkg)
    for cmd in [['/usr/sbin/sshd','-t'],['/usr/sbin/squid','-k','parse'],
                ['openvpn','--version'],['wg','--version'],['stunnel4','-version'],['dropbear','-V']]:
        subprocess.run(cmd,check=True)
elif sys.argv[1:]==['local']:
    assert os.environ.get('ADM_CI')=='descartavel' and os.geteuid()==0
    a['instalar']()
    for i,(nome,porta) in a['LOCAIS'].items():
        if i==18 and os.uname().machine=='aarch64':
            continue
        a['instalar_local'](i,porta,22,'dns.example.org')
        if i==5:
            nome='slowdns'
            assert len(a['chave_dns']())==64
        assert a['estado_servico'](nome)=='PARADO'
        try:
            a['operar'](nome,'start')
            import socket,time
            for _ in range(40):
                if i==5:
                    if any(row.split()[1]==f'0100007F:{porta:04X}' for row in Path('/proc/net/udp').read_text().splitlines()[1:]):
                        break
                    time.sleep(.2)
                    continue
                try:
                    with socket.create_connection(('127.0.0.1',porta),timeout=1):
                        break
                except OSError:
                    time.sleep(.2)
            else:
                raise RuntimeError(nome)
            assert a['estado_servico'](nome)=='ATIVO'
        finally:
            subprocess.run(['systemctl','stop',nome+'.service'],check=True)
        print('APROVADO • ESCUTA LOCAL',nome)
else:
    raise SystemExit('USE SOMENTE NO CI DESCARTÁVEL')
