"""Apenas em runner descartável do projeto."""
import os,runpy,subprocess,socket,time,traceback,secrets,json
from pathlib import Path
from http.client import HTTPConnection

if os.environ.get('ADM_CI')!='descartavel' or os.getuid()!=0:
    raise SystemExit('EXCLUSIVO DE MÁQUINA DESCARTÁVEL')
a=runpy.run_path('admturbo.py')
a['instalar']()
erros=[]
def testar_trafego(nome,porta):
    pasta=a['BASE']/nome
    cfg=json.loads((pasta/'config').read_bytes())
    params=[]
    if nome=='udp-hysteria':
        cliente={'server':f'127.0.0.1:{porta}','auth':cfg['auth']['password'],
                 'tls':{'ca':'cert','sni':'localhost'},
                 'tcpForwarding':[{'listen':'127.0.0.1:21992','remote':'127.0.0.1:21991'}]}
        params=['-p',f'LoadCredential=cert:{pasta}/cert']
        args=['client','-c','cliente.yaml','--disable-update-check']
    else:
        user=cfg['inbounds'][0]['settings']['clients'][0]
        if nome=='xray':
            user['encryption']='none'
        cliente={'inbounds':[{'listen':'127.0.0.1','port':21992,'protocol':'dokodemo-door',
                 'settings':{'address':'127.0.0.1','port':21991,'network':'tcp'}}],
                 'outbounds':[{'protocol':cfg['inbounds'][0]['protocol'],'settings':{
                 'vnext':[{'address':'127.0.0.1','port':porta,'users':[user]}]}}]}
        args=['run','-c','cliente.json','-format','json']
    if nome=='xray':
        cliente['inbounds']=[{'listen':'127.0.0.1','port':21992,'protocol':'socks','settings':{'auth':'noauth'}}]
    a['gravar'](pasta/'teste',json.dumps(cliente).encode())
    unit='ensaio-'+nome
    try:
        subprocess.run(['systemd-run','--unit='+unit,'--collect','-p','DynamicUser=yes',
                    '-p','NoNewPrivileges=yes','-p','IPAddressDeny=any','-p','IPAddressAllow=localhost',
                    '-p',f'LoadCredential={args[2]}:{pasta}/teste',
                    *params,'/usr/bin/env','-C',f'/run/credentials/{unit}.service',str(a['LIB']/nome),*args],check=True)
        if nome=='xray':
            # O destino de saída do VLESS deve ser público. Preserva as regras do Xray.
            url=('https://raw.githubusercontent.com/PhoenixxZ2023/ADMTurbo2.0/'
                 '34b390197122f24308857cd8b9c4302427216db7/admturbo.py')
            recebido=subprocess.check_output(['curl','-q','-fsS','--retry','3',
                      '--retry-connrefused','--max-time','25','--noproxy','',
                      '--socks5-hostname','127.0.0.1:21992',url],env=a['AMBIENTE'],timeout=110)
            assert a['sha'](recebido)=='9b1373c9ed153da8b2e165dcc6087726e533afbef96859b9e773864daed472c2'
            print('APROVADO • XRAY VLESS, HTTPS E SHA-256 DO ARQUIVO PÚBLICO')
            return
        for k in range(50):
            try:
                s=socket.create_connection(('127.0.0.1',21992),timeout=6)
                break
            except ConnectionRefusedError:
                time.sleep(.1)
        else:
            raise RuntimeError('CLIENTE NÃO INICIOU')
        with s:
            s.sendall(b'ADMTURBO')
            with dest.accept()[0] as peer:
                peer.settimeout(5)
                assert peer.recv(8,socket.MSG_WAITALL)==b'ADMTURBO'
                peer.sendall(b'RETORNO')
                assert s.recv(7,socket.MSG_WAITALL)==b'RETORNO'
        print('APROVADO • TRÁFEGO BIDIRECIONAL',nome)
    except Exception:
        import re
        for u in [unit,nome]:
            log=subprocess.check_output(['journalctl','-u',u,'-n','16','-o','cat']).decode(errors='replace')
            print(re.sub('[a-zA-Z0-9-]{22,}','***',log)[-1800:])
        raise
    finally:
        subprocess.run(['systemctl','stop',unit])
        (pasta/'teste').unlink()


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
    if nome=='admturbo-ssh-xhttp':
        continue  # Execução e sessão SSH exercitadas em testar_ssh_xhttp.py.
    if nome=='udp-custom' and os.uname().machine=='aarch64':
        continue
    try:
        a['instalar_novo'](nome,porta,21991)
        try:
            a['operar'](nome,'start')
            conferir(nome,porta)
            if nome in ('udp-hysteria','v2ray','xray'):
                testar_trafego(nome,porta)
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
                print(re.sub('[a-zA-Z0-9-]{22,}','***',line[:650]))
assert not erros,erros
