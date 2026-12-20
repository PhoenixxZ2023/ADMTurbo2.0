"""Verifica a seleção e os pedidos enviados ao systemd sem modificar a máquina."""
import contextlib
import io
from pathlib import Path
import importlib.util
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('painel',Path(__file__).with_name('admturbo.py'))
a=importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
amostras=('ssh','dropbear','python.8080','stunnel@tls','slowdns','ws-epro','udp-custom',
          'udp-hysteria','badvpn-udpgw.7300','squid','openvpn-server@exemplo','checkuser',
          'aToken','filebrowser','v2ray@perfil','sshGo','wg-quick@wg1','hcr','btun')
ativos=set(amostras)
pedidos=[]


def simular(*args,**kw):
    unit=args[-1].removesuffix('.service')
    assert args[0]=='/usr/bin/systemctl'
    if args[1]=='list-unit-files':
        return '\n'.join(u+'.service enabled' for u in amostras+('sshGo','python','nada','v2ray@'))
    if args[1]=='list-units':
        return 'xray@perfil2.service loaded active running\npython.8081.service loaded active running'
    if args[1]=='show':
        if 'ExecStart' in args:
            return '{ path=/usr/local/lib/bilola-server ; argv[]=bilola-server ; }'
        return f'Id={unit}.service\nLoadState=loaded\nActiveState='+('active' if unit in ativos else 'inactive')
    pedidos.append((unit,args[1]))
    if args[1]=='stop':
        ativos.discard(unit)
    else:
        ativos.add(unit)
    return ''


def recusa(unit,verb):
    try:
        a.operar(unit,verb)
    except a.Falha:
        return
    raise AssertionError((unit,verb))


with patch.object(a.Path,'is_dir',return_value=True),patch.object(a.Path,'glob',return_value=[]),patch.object(a,'executar',side_effect=simular):
    grupos,ok=a.inventario()
    assert ok and len(grupos)==len(a.MODULOS)==20
    assert set(grupos[15])=={'v2ray@perfil','xray@perfil2'}
    assert set(grupos[3])=={'python.8080','python.8081'}
    for i,unit in enumerate(amostras,1):
        assert unit in grupos[i] and a.modulo_de(unit)==i
        if i==1:
            with patch.object(a,'verificar_ssh',return_value=[]) as validacao:
                a.operar('ssh','reload')
                validacao.assert_called_once()
            with patch.object(a,'verificar_ssh',side_effect=a.Falha('INVÁLIDA')):
                recusa('ssh','reload')
            continue
        for op in ('stop','start','restart'):
            a.operar(unit,op)
    for u in ('ssh','sshd','python','python.0','python.65536','python.22.sh','wg-quick@../../x',
              'v2ray@','crond','ssh@teste','btun;echo','v2ray@a/b','-x',''):
        recusa(u,'stop')
    recusa('squid','reload')
    recusa('stunnel4','enable')
    with patch.object(a,'executar',return_value='LoadState=loaded\nActiveState=active\nId=btun.service'):
        recusa('btun','restart')
    with patch.object(a,'executar',return_value='LoadState=loaded\nActiveState=active\nId=ssh.service'):
        recusa('squid','stop')
    assert len(pedidos)==55
    with patch('builtins.input',side_effect=['15','2','2','','0']),contextlib.redirect_stdout(io.StringIO()):
        a.servicos()
    assert len(pedidos)==55
print('APROVADO • 20 MÓDULOS, 55 AÇÕES SIMULADAS, PERFIS E CANCELAMENTO')

for i,(nome,porta) in a.LOCAIS.items():
    spec=a.definir(i,porta,22,'dns.example.org')
    assert b'DynamicUser=yes' in spec and b'0.0.0.0' not in spec
    assert ('127.0.0.1:'+str(porta)).encode() in spec
    for p in (0,80,-1,65536,'80\nUser=root'):
        try:
            a.definir(i,p,22,'dns.example.org')
        except a.Falha:
            continue
        raise AssertionError(p)
for d in ('','a','a.123','x.abc\nUser=root','-x.com','x..test','a.com %i'):
    try:
        a.definir(5,15353,22,d)
    except a.Falha:
        continue
    raise AssertionError(d)
with patch('builtins.input',return_value=''),patch.object(a,'instalar_local') as local:
    for i in a.LOCAIS:
        a.oferecer(i)
    local.assert_not_called()
with patch('platform.machine',return_value='x86_64'),patch('urllib.request.build_opener') as op:
    op.return_value.open.return_value.__enter__.return_value.read.return_value=b'invalido'
    try:
        a.obter('hcr-server')
    except a.Falha as exc:
        assert 'SHA-256' in str(exc)
    else:
        raise AssertionError('ACEITOU CONTEÚDO ADULTERADO')
print('APROVADO • PORTAS, DOMÍNIO, CANCELAMENTO E INTEGRIDADE')

with patch.object(a,'oferecer_novo') as oferecer:
    for numero,alvo in [(3,'socksPY'),(7,'udp-custom'),(8,'udp-hysteria'),(12,'checkuser'),(20,'admturbo-ssh-xhttp')]:
        a.oferecer(numero)
        oferecer.assert_called_with(alvo)
    for opcao,alvo in [('1','v2ray'),('2','xray')]:
        with patch.object(a,'escolher',return_value=opcao):
            a.oferecer(15)
        oferecer.assert_called_with(alvo)
    for servidor,segundo,opcao in [('v2ray','xray','92'),('xray','v2ray','91')]:
        grupos={i:{} for i in range(1,21)}
        grupos[15]={servidor:'ATIVO'}
        with patch.object(a,'inventario',return_value=(grupos,True)),patch('builtins.input',side_effect=['15',opcao,'','0']),contextlib.redirect_stdout(io.StringIO()):
            a.servicos()
        oferecer.assert_called_with(segundo)
    assert oferecer.call_count==9
for nome in ('socksPY','checkuser'):
    compile(a.programa(nome),nome,'exec')
for nome,porta in [('ssh',1080),('socksPY',22),('v2ray',65536),('checkuser',True)]:
    try:
        a.instalar_novo(nome,porta)
    except a.Falha as e:
        assert 'PORTA INVÁLIDA' in str(e)
    else:
        raise AssertionError(nome)
print('APROVADO • SEIS INSTALADORES E COEXISTÊNCIA DOS DOIS NÚCLEOS')
