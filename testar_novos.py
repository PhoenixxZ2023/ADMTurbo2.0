"""Apenas em runner descartável do projeto."""
import os,runpy,subprocess,socket,time,traceback,secrets,json
from pathlib import Path
from http.client import HTTPConnection

if os.environ.get('ADM_CI')!='descartavel' or os.getuid()!=0:
    raise SystemExit('EXCLUSIVO DE MÁQUINA DESCARTÁVEL')
a=runpy.run_path('admturbo.py')
a['instalar']()
erros=[]
def conferir(nome,porta):
    udp=nome.startswith('udp-')
    for _ in range(60):
        if any(row.split()[1]==f'0100007F:{porta:04X}' for row in Path('/proc/net/'+('udp' if udp else 'tcp')).read_text().splitlines()[1:]):
            break
        time.sleep(.2)
    else:
        raise RuntimeError('PORTA LOCAL INDISPONÍVEL')
    if nome=='checkuser':
        token=(a['BASE']/nome/'config').read_text()
        def get(auth,status):
            c=HTTPConnection('127.0.0.1',porta,timeout=5)
            c.request('GET','/checkuser/adm_ensaio',headers={'Authorization':'Bearer '+auth})
            r=c.getresponse()
            assert r.status==status
            return json.loads(r.read())
        get('errado',401)
        get(token,404)
        a['criar']('adm_ensaio','1',secrets.token_hex(16))
        try:
            assert get(token,200)['estado']=='ATIVA'
            a['alterar']('adm_ensaio','6')
            assert get(token,200)['estado']=='BLOQUEADA'
        finally:
            a['alterar']('adm_ensaio','2')
        get(token,404)
    if nome=='socksPY':
        for req,expected in [(b'CONNECT localhost:21991 HTTP/1.1\r\n\r\n',b'HTTP/1.1 200'),(b'\x05\x01\x00\x05\x01\x00\x01\x7f\x00\x00\x01\x55\xe7',b'\x05\x00\x05\x00')]:
            with socket.create_connection(('127.0.0.1',porta),timeout=4) as s:
                s.sendall(req)
                with dest.accept()[0] as peer:
                    peer.sendall(b'PING')
                    data=b''
                    while not data.endswith(b'PING'):
                        chunk=s.recv(200)
                        assert chunk
                        data+=chunk
                    assert data.startswith(expected)
                    s.sendall(b'PONG')
                    assert peer.recv(4)==b'PONG'

dest=socket.socket()
dest.bind(('127.0.0.1',21991))
dest.listen()
dest.settimeout(5)
for nome,(_,porta) in a['NOVOS'].items():
    if nome=='udp-custom' and os.uname().machine=='aarch64':
        continue
    try:
        a['instalar_novo'](nome,porta,21991)
        try:
            a['operar'](nome,'start')
            conferir(nome,porta)
            assert a['estado_servico'](nome)=='ATIVO'
            print('APROVADO •',nome)
        finally:
            subprocess.run(['systemctl','stop',nome],check=True)
    except Exception:
        traceback.print_exc()
        erros.append(nome)
        subprocess.run(['systemctl','show',nome,'-p','Result','-p','ExecMainStatus'])
        import re
        lines=subprocess.check_output(['journalctl','-u',nome,'-n','5','-o','cat']).decode(errors='replace')
        for line in lines.splitlines():
            if re.search('failed|error|invalid|unknown|fatal|permission|cannot|panic',line,re.I):
                print(re.sub('[a-zA-Z0-9-]{22,}','***',line[:260]))
assert not erros,erros
