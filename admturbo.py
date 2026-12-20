#!/usr/bin/python3 -I
"""ADMTurbo 2.1 • Administração local sem dependências Python externas."""
import contextlib
import json
from datetime import datetime, timedelta, timezone
import fcntl
import getpass
import grp
import hashlib
import os
import platform
from pathlib import Path
import pwd
import re
import shutil
import stat
import subprocess
import sys
import tempfile

VERSAO = '2.1.4'
BASE = Path('/var/lib/admturbo')
CONTAS = BASE/'contas'
VERSOES = BASE/'versoes'
COMANDO = Path('/usr/local/sbin/admturbo')
ANTERIOR = BASE/'anterior'
AMBIENTE = {'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C.UTF-8',
            'SYSTEMD_PAGER':'cat','SYSTEMD_COLORS':'0'}
MARCA = 'ADMTurbo-2'
# Ordem da tela "Gerenciador de protocolos" da suíte original.
MODULOS = (
    ('AJUSTES SSH', ('ssh','sshd')),
    ('DROPBEAR', ('dropbear',)),
    ('SOCKS PYTHON', ('socksPY','sockspy')),
    ('STUNNEL (SSL)', ('stunnel4','stunnel')),
    ('SLOWDNS', ('slowdns',)),
    ('WS-EPRO', ('ws-epro',)),
    ('UDP-CUSTOM', ('udp-custom',)),
    ('UDP-HYSTERIA', ('udp-hysteria',)),
    ('BADVPN-UDPGW', ('badvpn-udpgw',)),
    ('SQUID', ('squid',)),
    ('OPENVPN', ('openvpn@server','openvpn-server@server')),
    ('CHECKUSER ONLINE', ('checkuser',)),
    ('ATOKEN E HASH', ('aToken','atoken')),
    ('FILEBROWSER', ('filebrowser',)),
    ('V2RAY / XRAY', ('v2ray','xray')),
    ('SSHGO', ('sshGo','sshGO','sshgo')),
    ('WIREGUARD', ('wg-quick@wg0',)),
    ('HCR CUSTOM', ('hcr','hcr-server')),
    ('BHTTP TUNNEL', ('btun','bilola-server','bhttp')),
    ('SSH_XHTTP (TLS)', ('admturbo-ssh-xhttp',)),
)
PERFIS = {4:('stunnel',),11:('openvpn','openvpn-server','openvpn-client'),
          15:('v2ray','xray'),17:('wg-quick',)}
CONFIGS = {'stunnel':'/etc/stunnel','openvpn':'/etc/openvpn',
           'openvpn-server':'/etc/openvpn/server','openvpn-client':'/etc/openvpn/client',
           'wg-quick':'/etc/wireguard'}
EXTRAS = (('FAIL2BAN','fail2ban'),)
API = (('APIACCESS','apiAccess'),('TELEGRAM','bottelegram'),('WHATSAPP','botWhatsapp'))


class Falha(Exception):
    pass


def exigir(cond, msg):
    if not cond:
        raise Falha(msg)


def executar(*args, entrada=None, timeout=40):
    result = subprocess.run(args, cwd='/', env=AMBIENTE, input=entrada,
                            stdin=subprocess.DEVNULL if entrada is None else None,
                            capture_output=True, timeout=timeout)
    exigir(result.returncode == 0, f'FALHA EM {Path(args[0]).name} • CÓDIGO {result.returncode}')
    return result.stdout.decode(errors='replace').strip()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def seguro(path, pasta=False):
    for p in (path,*path.parents):
        info=p.lstat()
        tipo=stat.S_ISDIR if p!=path or pasta else stat.S_ISREG
        exigir(tipo(info.st_mode) and info.st_uid==0 and not info.st_mode & 0o022,
               f'CAMINHO INSEGURO • {p}')


def criar_pasta(path,modo=0o700):
    seguro(path.parent,True)
    try:
        path.mkdir(mode=modo)
    except FileExistsError:
        pass
    else:
        path.chmod(modo)
    seguro(path,True)


def gravar(path,data,modo=0o600):
    seguro(path.parent,True)
    if os.path.lexists(path):
        seguro(path)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        name=Path(tmp.name)
        try:
            tmp.write(data)
            tmp.flush()
            os.fchmod(tmp.fileno(),modo)
            os.fsync(tmp.fileno())
            os.replace(name,path)
        finally:
            name.unlink(missing_ok=True)


@contextlib.contextmanager
def exclusivo():
    seguro(BASE,True)
    with contextlib.ExitStack() as stack:
        fd=os.open(BASE,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        stack.callback(os.close,fd)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise Falha('OUTRA OPERAÇÃO ESTÁ EM ANDAMENTO') from None
        yield


def versao(digest):
    exigir(re.fullmatch('[0-9a-f]{64}',digest),'IDENTIFICADOR INVÁLIDO')
    arquivo=VERSOES/(digest+'.py')
    seguro(arquivo)
    data=arquivo.read_bytes()
    exigir(sha(data)==digest,'CÓPIA DE RECUPERAÇÃO ALTERADA')
    return data


def atual():
    seguro(COMANDO)
    data=COMANDO.read_bytes()
    digest=sha(data)
    exigir((VERSOES/(digest+'.py')).is_file(),'COMANDO EXISTENTE PRESERVADO')
    versao(digest)
    return digest


def instalar():
    exigir(sys.platform=='linux' and sys.version_info>=(3,10),'USE LINUX COM PYTHON 3.10 OU POSTERIOR')
    for path in ('/usr/bin/python3','/usr/sbin/useradd','/usr/sbin/userdel',
                 '/usr/sbin/usermod','/usr/sbin/chpasswd'):
        exigir(os.access(path,os.X_OK),f'DEPENDÊNCIA AUSENTE • {path}')
    source=Path(__file__).read_bytes()
    compile(source,'admturbo','exec')
    digest=sha(source)
    criar_pasta(COMANDO.parent,0o755)
    criar_pasta(BASE)
    with exclusivo():
        for d in (CONTAS,VERSOES):
            criar_pasta(d)
        old=atual() if os.path.lexists(COMANDO) else None
        if old==digest:
            print('VERSÃO JÁ INSTALADA •',VERSAO)
            return
        gravar(VERSOES/(digest+'.py'),source)
        if old:
            gravar(ANTERIOR,old.encode())
        gravar(COMANDO,source,0o755)
        exigir(atual()==digest,'FALHA NA CONFERÊNCIA FINAL')
    print('ADMTURBO',VERSAO,'• INSTALADO •',COMANDO)
    print('SHA-256',digest)


def restaurar():
    with exclusivo():
        old=atual()
        exigir(ANTERIOR.is_file(),'NENHUMA VERSÃO ANTERIOR')
        seguro(ANTERIOR)
        data=versao(ANTERIOR.read_text())
        gravar(COMANDO,data,0o755)
        gravar(ANTERIOR,old.encode())
    print('VERSÃO RESTAURADA • ABRA ADMTURBO NOVAMENTE')


def remover():
    with exclusivo():
        atual()
        COMANDO.unlink()
    print('COMANDO REMOVIDO • CONTAS E CÓPIAS LOCAIS PRESERVADAS EM',BASE)


def hoje():
    return datetime.now(timezone.utc).date()


def validar(nome):
    exigir(re.fullmatch('adm_[a-z][a-z0-9_-]{0,23}',nome),'USE adm_ E ATÉ 24 CARACTERES MINÚSCULOS')


def prazo(dias):
    exigir(re.fullmatch('[1-9][0-9]{0,3}',dias) and int(dias)<=3650,'USE DE 1 A 3650 DIAS')
    return (hoje()+timedelta(days=int(dias))).isoformat()


def identidade(nome):
    validar(nome)
    u=pwd.getpwnam(nome)
    exigir(u.pw_uid>=1000 and u.pw_gid>=1000 and u.pw_gecos==MARCA and
           u.pw_dir=='/nonexistent' and u.pw_shell=='/bin/false' and
           grp.getgrgid(u.pw_gid).gr_name==nome and u.pw_name==nome and
           set(os.getgrouplist(nome,u.pw_gid))=={u.pw_gid},'IDENTIDADE DA CONTA ALTERADA')
    return str(u.pw_uid)


def conta(nome):
    validar(nome)
    path=CONTAS/nome
    exigir(path.is_file(),'CONTA EXTERNA OU INEXISTENTE')
    seguro(path)
    exigir(path.read_text()==identidade(nome),'UID DIVERGENTE')
    with open('/etc/shadow') as f:
        for row in f:
            fields=row.rstrip('\n').split(':')
            if fields[0]==nome:
                exp=fields[7]
                date=(datetime(1970,1,1).date()+timedelta(days=int(exp))) if exp else None
                status='BLOQUEADA' if not fields[1] or fields[1][0] in '!*' else (
                    'VENCIDA' if date and date<=hoje() else 'ATIVA')
                return status,date
    raise Falha('SEM REGISTRO LOCAL')


def senha(nome,valor):
    exigir(valor.isprintable() and 8<=len(valor.encode())<=256 and valor.strip(),
           'USE UMA SENHA IMPRIMÍVEL DE 8 A 256 BYTES')
    executar('/usr/sbin/chpasswd',entrada=(nome+':'+valor+'\n').encode())


def criar(nome,dias,valor):
    validar(nome)
    fim=prazo(dias)
    path=CONTAS/nome
    with exclusivo():
        seguro(CONTAS,True)
        exigir(not os.path.lexists(path),'REGISTRO JÁ EXISTENTE')
        executar('/usr/sbin/useradd','-M','-U','-d','/nonexistent','-s','/bin/false',
                 '-c',MARCA,'-e',fim,nome)
        try:
            gravar(path,identidade(nome).encode())
            senha(nome,valor)
            exigir(conta(nome)[0]=='ATIVA','CONTA NÃO ATIVADA')
        except BaseException:
            executar('/usr/sbin/userdel',nome)
            path.unlink(missing_ok=True)
            raise
        publicar_conta(nome)


def alterar(nome,acao,valor=''):
    with exclusivo():
        estado,_=conta(nome)
        if acao=='2':
            executar('/usr/sbin/userdel',nome)
            (CONTAS/nome).unlink()
        elif acao=='3':
            exigir(estado!='BLOQUEADA','DESBLOQUEIE A CONTA ANTES DE TROCAR A SENHA')
            senha(nome,valor)
        elif acao=='5':
            executar('/usr/sbin/usermod','-e',prazo(valor),nome)
        elif acao in ('6','7'):
            executar('/usr/sbin/usermod','-L' if acao=='6' else '-U',nome)
        else:
            raise Falha('AÇÃO INVÁLIDA')
        publicar_conta(nome)


def lista():
    seguro(CONTAS,True)
    for p in sorted(CONTAS.iterdir()):
        try:
            estado,fim=conta(p.name)
            yield f'{p.name}  {estado}  {fim.strftime("%d/%m/%Y") if fim else "SEM DATA"}'
        except (Falha,KeyError,OSError,ValueError):
            yield 'REGISTRO INCONSISTENTE • REVISÃO NECESSÁRIA'


def estado_servico(unit):
    if not Path('/run/systemd/system').is_dir():
        return 'N/D'
    try:
        dados=executar('/usr/bin/systemctl','show','-p','LoadState','-p','ActiveState',
                       unit+'.service',timeout=5)
        obj=dict(row.split('=',1) for row in dados.splitlines())
        if obj.get('LoadState')=='not-found':
            return 'AUSENTE'
        return {'active':'ATIVO','failed':'FALHOU','inactive':'PARADO',
                'activating':'INICIANDO','deactivating':'PARANDO'}.get(obj.get('ActiveState'),'N/D')
    except (Falha,ValueError,OSError,subprocess.TimeoutExpired):
        return 'N/D'


def modulo_de(unit):
    for i,(_,nomes) in enumerate(MODULOS,1):
        if unit in nomes:
            return i
    port=re.fullmatch(r'(python|badvpn-udpgw)\.([1-9][0-9]{0,4})',unit)
    if port and int(port[2])<=65535:
        return 3 if port[1]=='python' else 9
    instance=re.fullmatch(r'([a-z0-9-]+)@([A-Za-z0-9_][A-Za-z0-9_.-]{0,80})',unit)
    if instance and '..' not in instance[2]:
        for i,prefixos in PERFIS.items():
            if instance[1] in prefixos:
                return i
    return None


def listar_unidades():
    nomes=set()
    for comando in ('list-unit-files','list-units'):
        saida=executar('/usr/bin/systemctl',comando,'--all','--type=service',
                       '--no-legend','--plain','--no-pager',timeout=12)
        for linha in saida.splitlines():
            campos=linha.split()
            if campos and campos[0].endswith('.service'):
                nome=campos[0][:-8]
                if modulo_de(nome):
                    nomes.add(nome)
    for prefixo,pasta in CONFIGS.items():
        for path in Path(pasta).glob('*.conf'):
            nome=prefixo+'@'+path.stem
            if modulo_de(nome) and not path.is_symlink() and path.is_file():
                nomes.add(nome)
    return nomes


def inventario():
    disponivel=Path('/run/systemd/system').is_dir()
    try:
        unidades=listar_unidades() if disponivel else set()
    except (OSError,Falha,subprocess.TimeoutExpired):
        unidades=set()
        disponivel=False
    grupos={i:{} for i in range(1,len(MODULOS)+1)}
    for unit in sorted(unidades):
        estado=estado_servico(unit)
        if estado!='AUSENTE':
            grupos[modulo_de(unit)][unit]=estado
    return grupos,disponivel


def resumo(grupo,disponivel):
    if not grupo:
        return 'AUSENTE' if disponivel else 'N/D'
    if len(grupo)==1:
        return next(iter(grupo.values()))
    return f'{list(grupo.values()).count("ATIVO")}/{len(grupo)} ATIVAS'


def linhas_modulos():
    grupos,ok=inventario()
    for i,(nome,_) in enumerate(MODULOS,1):
        yield f'{i:02} {nome} • {resumo(grupos[i],ok)}'
        for unidade,estado in grupos[i].items():
            yield f'{unidade}.service • {estado}'


def verificar_ssh():
    executar('/usr/sbin/sshd','-t')
    dados=executar('/usr/sbin/sshd','-T')
    nomes={'port':'PORTA','passwordauthentication':'AUTENTICAÇÃO POR SENHA',
           'pubkeyauthentication':'CHAVE PÚBLICA','permitrootlogin':'LOGIN ROOT',
           'maxauthtries':'TENTATIVAS','usepam':'PAM'}
    linhas=['SINTAXE VÁLIDA • CONFIGURAÇÃO GLOBAL']
    for linha in dados.splitlines():
        chave,_,v=linha.partition(' ')
        if chave in nomes:
            linhas.append(nomes[chave]+' • '+{'yes':'SIM','no':'NÃO'}.get(v,v.upper()))
    return linhas


def conferir_unidade(unit):
    exigir(modulo_de(unit) or unit=='fail2ban','UNIDADE FORA DO PAINEL')
    info=executar('/usr/bin/systemctl','show','-p','Id','-p','LoadState','-p','FragmentPath',
                  '-p','UnitFileState','-p','MainPID','-p','SubState',unit+'.service',timeout=8)
    props=dict(l.split('=',1) for l in info.splitlines() if '=' in l)
    exigir(props.get('LoadState')=='loaded','UNIDADE NÃO CARREGADA OU MASCARADA')
    nome=props.get('Id','').removesuffix('.service')
    exigir(nome==unit or (modulo_de(unit) and modulo_de(nome)==modulo_de(unit)),
           'A UNIDADE APONTA PARA OUTRO SERVIÇO')
    if unit=='btun' or nome=='btun':
        # Outros projetos usam btun.service para TUN com PAM, sem BHTTP.
        cmd=executar('/usr/bin/systemctl','show','-p','ExecStart','--value',unit+'.service')
        exigir(re.search(r'path=[^ ;]*/bilola-server(?: |;|$)',cmd),'BTUN SEM IDENTIFICAÇÃO BHTTP • SOMENTE CONSULTA')
    return props


def operar(unit,acao):
    indice=modulo_de(unit)
    exigir((indice or unit=='fail2ban') and acao in ('start','stop','restart','reload'),
           'AÇÃO NÃO PERMITIDA')
    exigir((indice==1)==(acao=='reload'),'SSH ACEITA APENAS RECARGA VALIDADA')
    exigir(estado_servico(unit) in ('ATIVO','PARADO','FALHOU'),'SERVIÇO INDISPONÍVEL')
    conferir_unidade(unit)
    if indice==1:
        exigir(estado_servico(unit)=='ATIVO','SSH NÃO ESTÁ ATIVO')
        verificar_ssh()
    executar('/usr/bin/systemctl',acao,unit+'.service')
    exigir(estado_servico(unit) in (('PARADO','AUSENTE') if acao=='stop' else ('ATIVO',)),
           'ESTADO FINAL INESPERADO')


def gerenciar_unidade(nome,unit):
    estado=estado_servico(unit)
    opcoes={'1':'DETALHES DA UNIDADE','0':'VOLTAR'}
    ssh=modulo_de(unit)==1
    if ssh:
        opcoes['2']='VALIDAR E CONSULTAR CONFIGURAÇÃO SSH'
        if estado=='ATIVO':
            opcoes['3']='VALIDAR E RECARREGAR SSH'
    elif estado in ('ATIVO','PARADO','FALHOU'):
        if estado=='ATIVO':
            opcoes.update({'3':'REINICIAR','4':'PARAR'})
        else:
            opcoes['2']='INICIAR'
    if unit=='hcr-server' and estado=='PARADO':
        opcoes['5']='ATUALIZAR HCR LOCAL'
    escolha=escolher(f'{nome} • {unit}.service • {estado}',opcoes)
    if escolha=='5' and escolha in opcoes:
        if sim('ATUALIZAR SOMENTE O HCR DO ADMTURBO E MANTER AS PORTAS?'):
            atualizar_hcr()
            input('ENTER PARA VOLTAR ')
        return
    if escolha=='0':
        return
    exigir(escolha in opcoes,'OPÇÃO INVÁLIDA')
    if escolha=='1':
        dados=conferir_unidade(unit)
        caixa(nome,['UNIDADE • '+dados['Id'],'ARQUIVO • '+dados.get('FragmentPath',''),
                    'PID • '+dados.get('MainPID','0'),'ESTADO • '+dados.get('SubState',''),
                    'INICIALIZAÇÃO • '+dados.get('UnitFileState','')])
    elif ssh and escolha=='2':
        caixa(nome,verificar_ssh())
    else:
        verbo='reload' if ssh else {'2':'start','3':'restart','4':'stop'}[escolha]
        print('ALTERAR O SERVIÇO PODE INTERROMPER CONEXÕES. MANTENHA O CONSOLE DE RECUPERAÇÃO DISPONÍVEL.')
        if not sim(opcoes[escolha]+' • '+unit+'.service?'):
            return
        operar(unit,verbo)
        print('ESTADO FINAL •',estado_servico(unit))
    input('ENTER PARA VOLTAR ')


def recursos():
    disk=shutil.disk_usage('/')
    ram=dict((s.split(':')[0],int(s.split()[1])) for s in Path('/proc/meminfo').read_text().splitlines()
             if s.startswith(('MemTotal:','MemAvailable:')))
    return [f'CPU {os.cpu_count()}  •  {platform.machine().upper()}  •  LINUX {platform.release()}',
            f'RAM LIVRE {ram["MemAvailable"]//1024} DE {ram["MemTotal"]//1024} MIB',
            f'DISCO LIVRE {disk.free//2**30} DE {disk.total//2**30} GIB']


def caixa(titulo,linhas):
    import textwrap
    largura=max(22,min(60,shutil.get_terminal_size().columns-3))
    cor=sys.stdout.isatty() and 'NO_COLOR' not in os.environ
    def linha(s,c=37):
        for parte in textwrap.wrap(s,largura-2) or ['']:
            t='│ '+parte.ljust(largura-2)+' │'
            print(f'\033[1;{c}m{t}\033[0m' if cor else t)
    print('┌'+'─'*largura+'┐')
    linha(titulo,36)
    print('├'+'─'*largura+'┤')
    for s in linhas:
        linha(s)
    print('└'+'─'*largura+'┘')


def sim(pergunta):
    return input(pergunta+' [s/N] ► ').strip().lower() in ('s','sim')


def escolher(titulo,opcoes):
    if sys.stdout.isatty():
        print('\033[2J\033[H',end='')
    caixa(titulo,[f'[{int(i):02}] {s}' for i,s in opcoes.items()])
    return input('OPÇÃO ► ').strip().lstrip('0') or '0'


def usuarios():
    opcoes={'1':'CRIAR USUÁRIO','2':'REMOVER USUÁRIO','3':'ALTERAR SENHA','4':'LISTAR CONTAS',
            '5':'RENOVAR A PARTIR DE HOJE','6':'BLOQUEAR SENHA','7':'DESBLOQUEAR SENHA','0':'VOLTAR'}
    while True:
        acao=escolher('CONTAS LINUX • SEM SHELL',opcoes)
        if acao=='0':
            return
        if acao=='4':
            caixa('CONTAS • VALIDADE UTC',list(lista()) or ['NENHUMA CONTA'])
        elif acao in opcoes:
            nome=input('USUÁRIO (adm_nome) ► ').strip()
            validar(nome)
            if acao in ('1','3'):
                exigir(sys.stdin.isatty(),'SENHA EXIGE TERMINAL INTERATIVO')
                dias=input('VALIDADE EM DIAS ► ') if acao=='1' else None
                valor=getpass.getpass('SENHA ► ')
                if acao=='1':
                    criar(nome,dias,valor)
                else:
                    alterar(nome,acao,valor)
                del valor
            elif acao=='5':
                alterar(nome,acao,input('DIAS ► '))
            elif sim(opcoes[acao]+' • '+nome+'?'):
                alterar(nome,acao)
            else:
                continue
            print('OPERAÇÃO CONCLUÍDA')
        input('ENTER PARA VOLTAR ')


PACOTES = {1:'openssh-server', 2:'dropbear', 4:'stunnel4', 10:'squid',
           11:'openvpn', 17:'wireguard-tools'}
LOCAIS = {5:('SlowDNS',15353),9:('badvpn-udpgw',7300),18:('hcr-server',18080),19:('bilola-server',18081)}
LIB = Path('/usr/local/lib/admturbo')
UNITS = Path('/etc/systemd/system')
ORIGEM = 'https://github.com/PhoenixxZ2023/turboscript/releases/download/binarios-v1/'
HCR_URL = 'https://github.com/PhoenixxZ2023/TurboGH/releases/download/turbogh-9/HCR-'
HCR_ANTIGO = '68a66ed49750965680315a60ce05260cdbb77c2b86b3a80938844cb4855fa085'
DIGEST = {
    'SlowDNS-amd64':'2f295eb2e8697878dd1c0b429a81f8b2c95d76bf6c57082db122979bdb24e016',
    'SlowDNS-arm64':'61c29d08ed868ff157f30e8285537b43c24bd155330c8c628c2636430c78c79d',

    "badvpn-udpgw-amd64":"48832133b7bdff20261bac41713e3ea231404b85764c1143d2095311867fb43f",
    "badvpn-udpgw-arm64":"7118dba18494229f7455eb7c099871118de418dbfdd22da2cba98daf5ebf8642",
    "bilola-server-amd64":"e7315241cca11acc2c483604f94ea80905248fc5a751954eec67497cb7f7e82b",
    "bilola-server-arm64":"50ddb78a0c1378edb788ce91875754a3acf84d12c4dcbc7044f9d31f6488eede",
    "hcr-server-amd64":"573e189d458a2eb0277db7182e5b995b7e0ad1cb56ea39088cdd3aa0de8b3e24",
    "hcr-server-arm64":"c1c2f584f1c3ce83623533f560ba5797e0417a367f9a2af70501dfa984b58871",
}


NOVOS = {'socksPY':(3,1080),'udp-custom':(7,36712),'udp-hysteria':(8,14443),
         'checkuser':(12,18790),'v2ray':(15,11080),'xray':(15,11081),
         'admturbo-ssh-xhttp':(20,8443)}
XHTTP_ORIGEM = 'https://github.com/PhoenixxZ2023/TurboGH/releases/download/turbogh-12/'
XHTTP_DIGEST = {
    'amd64':'42e44845b94d8f8aa7402641c85284e42741744b21899d78071101b7dccfc3e1',
    'arm64':'81b1bd1895cbed1324f260e827048cf6a5520cc59db34414e732532ffb3f818d',
}
FONTES = {
    "v2ray-amd64": [
        "https://github.com/v2fly/v2ray-core/releases/download/v5.53.0/v2ray-linux-64.zip",
        "6bbb8aee65a57d0b12599b4b7c842b3ad0daca4436e661d94015c447cb31b4fa"
    ],
    "v2ray-arm64": [
        "https://github.com/v2fly/v2ray-core/releases/download/v5.53.0/v2ray-linux-arm64-v8a.zip",
        "2bda03a3d6b93122cb418504dc1c9ada10f99ae6be58a1fcc4a5ca1a01e12a30"
    ],
    "xray-amd64": [
        "https://github.com/XTLS/Xray-core/releases/download/v26.11.9/Xray-linux-64.zip",
        "b651f7e1d9966ee2c1b1ee1bf8b52c72771824d3065dce96bbc8bcc19ed95f82"
    ],
    "xray-arm64": [
        "https://github.com/XTLS/Xray-core/releases/download/v26.11.9/Xray-linux-arm64-v8a.zip",
        "64ed6858982a7f5eb85d88b811089063bd4f17561f4c8f44e0f1dc8e6f6430be"
    ],
    "udp-hysteria-amd64": [
        "https://github.com/HyNetworks/hysteria/releases/download/app/v2.14.0/hysteria-linux-amd64",
        "fc25edff9948708cb00a4ff01f3bccde677660aca050133bb1ad46c6860362d2"
    ],
    "udp-hysteria-arm64": [
        "https://github.com/HyNetworks/hysteria/releases/download/app/v2.14.0/hysteria-linux-arm64",
        "e7c52241299fe85aba11e9d36e85d8d88ddbb5799ac0e33d272219d20e313bab"
    ]
}
ACERVO='https://github.com/PhoenixxZ2023/ADMTurbo2.0/releases/download/adm-legado-amd64-v1/ADMTurbo2.0-linux-amd64.zip'
CONSULTA=BASE/'consulta'

# Programas independentes executados por usuários dinâmicos, sem acesso ao administrador.
SOCKS=r'''
import asyncio,sys,struct
port,target=map(int,sys.argv[1:])
async def forward(reader,writer):
    while chunk:=await asyncio.wait_for(reader.read(32768),600):
        writer.write(chunk)
        await writer.drain()
    writer.write_eof()

async def handshake(r,w):
    if await r.readexactly(1)==b'\x05':
        methods=await r.readexactly((await r.readexactly(1))[0])
        if 0 not in methods:
            w.write(b'\x05\xff')
            return
        w.write(b'\x05\x00')
        if await r.readexactly(3)!=b'\x05\x01\x00':
            return
        typ=await r.readexactly(1)
        if typ==b'\x01':
            ok=await r.readexactly(4)==b'\x7f\x00\x00\x01'
        elif typ==b'\x03':
            ok=await r.readexactly((await r.readexactly(1))[0]) in (b'localhost',b'127.0.0.1')
        else:
            ok=False
        if not ok or struct.unpack('!H',await r.readexactly(2))[0]!=target:
            w.write(b'\x05\x02'+bytes(8))
            return
        return b'\x05\x00\x00\x01\x7f\x00\x00\x01'+struct.pack('!H',target)
    req=b'C'+await r.readuntil(b'\r\n\r\n')
    if req.split(b'\r\n')[0] not in [f'CONNECT {h}:{target} HTTP/1.{v}'.encode()
                                    for h in ('localhost','127.0.0.1') for v in (0,1)]:
        w.write(b'HTTP/1.1 403 Forbidden\r\n\r\n')
        return
    return b'HTTP/1.1 200 Connection Established\r\n\r\n'

count=0
async def client(r,w):
    global count
    if count>=64:
        w.close()
        return
    count+=1
    out=None
    tasks=[]
    try:
        answer=await asyncio.wait_for(handshake(r,w),8)
        if not answer:
            return
        src,out=await asyncio.wait_for(asyncio.open_connection('127.0.0.1',target),5)
        w.write(answer)
        tasks=[asyncio.create_task(forward(r,out)),asyncio.create_task(forward(src,w))]
        await asyncio.gather(*tasks)
    except (OSError,asyncio.IncompleteReadError,asyncio.LimitOverrunError,asyncio.TimeoutError):
        pass
    finally:
        for t in tasks:
            t.cancel()
        if out:
            out.close()
        w.close()
        count-=1
async def main():
    server=await asyncio.start_server(client,'127.0.0.1',port,limit=8192)
    async with server:
        await server.serve_forever()
asyncio.run(main())
'''

CHECK=r'''
import sys,json,secrets,re,os,datetime
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
token=(Path(os.environ['CREDENTIALS_DIRECTORY'])/'config').read_bytes().strip()
class Consulta(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(4)
        super().setup()
    def log_message(self,*args):
        pass
    def resposta(self,code,obj):
        body=json.dumps(obj).encode()
        self.send_response(code)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if not secrets.compare_digest(self.headers.get('Authorization','').encode(),b'Bearer '+token):
            return self.resposta(401,{})
        m=re.fullmatch('/checkuser/(adm_[a-z][a-z0-9_-]{0,23})',self.path)
        if not m:
            return self.resposta(404,{})
        try:
            uid,status,date=json.loads((Path('/run/consulta')/m[1]).read_bytes())
        except FileNotFoundError:
            return self.resposta(404,{})
        if date and status=='ATIVA' and date<=datetime.datetime.now(datetime.timezone.utc).date().isoformat():
            status='VENCIDA'
        sessions=0
        for p in Path('/proc').glob('[0-9]*'):
            try:
                if p.stat().st_uid==uid and (p/'comm').read_text().strip() in ('sshd','sshd-session','dropbear'):
                    sessions+=1
            except OSError:
                continue
        self.resposta(200,dict(usuario=m[1],estado=status,validade=date,processos_ssh=sessions))
HTTPServer(('127.0.0.1',int(sys.argv[1])),Consulta).serve_forever()
'''


def publicar_conta(nome):
    if not CONSULTA.exists():
        return
    validar(nome)
    seguro(CONSULTA,True)
    path=CONSULTA/nome
    try:
        status,date=conta(nome)
        uid=int(identidade(nome))
    except (KeyError,Falha,OSError):
        path.unlink(missing_ok=True)
        return
    gravar(path,json.dumps([uid,status,str(date) if date else None]).encode(),0o644)


def sincronizar():
    criar_pasta(CONSULTA,0o755)
    for p in set(x.name for x in CONSULTA.iterdir())|set(x.name for x in CONTAS.iterdir()):
        publicar_conta(p)


def programa(nome):
    import zipfile
    import io
    if nome in ('socksPY','checkuser'):
        return (SOCKS if nome=='socksPY' else CHECK).encode()
    arch={'x86_64':'amd64','aarch64':'arm64'}.get(platform.machine())
    if nome=='admturbo-ssh-xhttp':
        exigir(arch in XHTTP_DIGEST,'ARQUITETURA INDISPONÍVEL')
        data=download(XHTTP_ORIGEM+'BHTTP-'+arch,XHTTP_DIGEST[arch],32)
        exigir(data[:6]==b'\x7fELF\x02\x01' and int.from_bytes(data[18:20],'little')==
               {'amd64':62,'arm64':183}[arch],'EXECUTÁVEL INCOMPATÍVEL')
        return data
    if nome=='udp-custom':
        exigir(arch=='amd64','UDP CUSTOM DISPONÍVEL APENAS EM AMD64')
        url,digest=ACERVO,'984d5ea5c84b59b67738b5110e99abd8c41df1c675f91dc830ab9e0004a58143'
    else:
        item=f'{nome}-{arch}'
        exigir(item in FONTES,'ARQUITETURA INDISPONÍVEL')
        url,digest=FONTES[item]
    data=download(url,digest,130 if nome=='udp-custom' else 64)
    if nome!='udp-hysteria':
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            entry='sbin/udp-custom' if nome=='udp-custom' else nome
            exigir(z.getinfo(entry).file_size<=128*1024**2,'ARQUIVO EXCESSIVO')
            data=z.read(entry)
        if nome=='udp-custom':
            # Somente o payload UDP da revisão fixada, sem executar o gerenciador.
            data=data[0x9a460:0x9a460+0x48f9f0]
            exigir(sha(data)=='87ddd5c26d114dcce2b6f6c645d2b42df403f258e6b4795309e20d3b37a4e5ee','UDP CUSTOM DIVERGENTE')
    exigir(data[:6]==b'\x7fELF\x02\x01' and int.from_bytes(data[18:20],'little')==
           {'amd64':62,'arm64':183}[arch],'EXECUTÁVEL INCOMPATÍVEL')
    return data


def preparar_novo(nome,porta,ssh,dirpriv):
    import secrets,uuid
    cfg=None
    cred=''
    addr=f'127.0.0.1:{porta}'
    cmd=str(LIB/nome)
    conf='${CREDENTIALS_DIRECTORY}/config'
    if nome=='socksPY':
        exigir(type(ssh)==int and 1<=ssh<=65535 and ssh!=porta,'PORTA SSH INVÁLIDA')
        cmd=f'/usr/bin/python3 -I -B {cmd} {porta} {ssh}'
    elif nome=='checkuser':
        sincronizar()
        cfg=secrets.token_hex(32)
        cred=f'BindReadOnlyPaths={CONSULTA}:/run/consulta\n'
        cmd=f'/usr/bin/python3 -I -B {cmd} {porta}'
    elif nome in ('v2ray','xray'):
        x=nome=='xray'
        user={'id':str(uuid.uuid4())}
        settings={'clients':[user]}
        if x:
            settings['decryption']='none'
        else:
            user['alterId']=0
        cfg={'log':{'loglevel':'warning'},'inbounds':[{'listen':'127.0.0.1','port':porta,
             'protocol':'vless' if x else 'vmess','settings':settings}],
             'outbounds':[{'protocol':'freedom','settings':{}}]}
        cmd+=f' run -c {conf}.json -format json'
    elif nome=='udp-custom':
        cfg={'listen':addr,'stream_buffer':4194304,'receive_buffer':4194304,
             'auth':{'mode':'passwords','config':[secrets.token_hex(24)]}}
        cmd+=f' -config {conf} server'
        cred='IPAddressDeny=any\nIPAddressAllow=localhost\n'
    elif nome=='admturbo-ssh-xhttp':
        exigir(type(ssh)==int and 1<=ssh<=65535 and ssh!=porta,'PORTA SSH INVÁLIDA')
        executar('/usr/bin/openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','365',
                 '-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1',
                 '-keyout',str(dirpriv/'key'),'-out',str(dirpriv/'cert'))
        for arquivo in ('cert','key'):
            (dirpriv/arquivo).chmod(0o600)
        cred=''.join(f'LoadCredential={k}:{dirpriv/k}\n' for k in ('cert','key'))
        cred+='IPAddressDeny=any\nIPAddressAllow=localhost\n'
        cmd+=(f' -listen= -xhttp-listen {addr} -target 127.0.0.1:{ssh} '
              '-tls-cert ${CREDENTIALS_DIRECTORY}/cert -tls-key ${CREDENTIALS_DIRECTORY}/key')
    elif nome=='udp-hysteria':
        executar('/usr/bin/openssl','req','-x509','-newkey','rsa:3072','-nodes','-days','365',
                 '-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1',
                 '-keyout',str(dirpriv/'key'),'-out',str(dirpriv/'cert'))
        cred=''.join(f'LoadCredential={k}:{dirpriv/k}\n' for k in ('cert','key'))
        cfg={'listen':addr,'tls':{'cert':'cert','key':'key'},
             'auth':{'type':'password','password':secrets.token_hex(32)}}
        cmd='/usr/bin/env -C ${CREDENTIALS_DIRECTORY} '+cmd+' server -c config.yaml --disable-update-check'
    else:
        raise Falha('MÓDULO DESCONHECIDO')
    if cfg:
        gravar(dirpriv/'config',(cfg if isinstance(cfg,str) else json.dumps(cfg)).encode())
        key='config.yaml' if nome=='udp-hysteria' else 'config'
        if nome in ('xray','v2ray'):
            key='config.json'
        cred+=f'LoadCredential={key}:{dirpriv}/config\n'
    return unidade(nome,cred,cmd)


def instalar_novo(nome,porta,ssh=None):
    import socket
    exigir(nome in NOVOS and type(porta)==int and 1024<=porta<=65535,'SERVIÇO OU PORTA INVÁLIDA')
    unit=UNITS/(nome+'.service')
    exe=LIB/nome
    pasta=BASE/nome
    with exclusivo():
        exigir(estado_servico(nome)=='AUSENTE','UNIDADE EXISTENTE OU SYSTEMD INDISPONÍVEL')
        exigir(not any(os.path.lexists(p) for p in (unit,exe,pasta)),'ARQUIVO EXISTENTE PRESERVADO')
        udp=nome.startswith('udp-')
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM if udp else socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1',porta))
        data=programa(nome)
        criar_pasta(LIB.parent,0o755)
        criar_pasta(LIB,0o755)
        criar_pasta(pasta)
        try:
            spec=preparar_novo(nome,porta,ssh,pasta)
            gravar(pasta/'porta',str(porta).encode())
            gravar(pasta/'sha256',sha(data).encode())
            gravar(exe,data,0o755)
            try:
                registrar(nome,unit,spec)
            except BaseException:
                exe.unlink()
                raise
        except BaseException:
            shutil.rmtree(pasta)
            raise
    print('INSTALADO • INICIE PELO MENU 02 • SHA-256',sha(data))
    if nome=='admturbo-ssh-xhttp':
        print('CERTIFICADO PÚBLICO LOCAL •',pasta/'cert')
    if (pasta/'config').exists():
        print('CONFIGURAÇÃO PRIVADA •',pasta/'config')


def registrar(nome,unit,spec):
    gravar(unit,spec,0o644)
    try:
        executar('/usr/bin/systemctl','daemon-reload')
        info=conferir_unidade(nome)
        exigir(info.get('FragmentPath')==str(unit),'CONFLITO DE UNIDADES')
    except BaseException:
        unit.unlink()
        with contextlib.suppress(Exception):
            executar('/usr/bin/systemctl','daemon-reload')
        raise


def oferecer_novo(nome):
    print('SERVIÇO LOCAL • 127.0.0.1 • SEM ABERTURA DE FIREWALL')
    if not sim('INSTALAR '+nome.upper()+'?'):
        return
    def ler(rotulo,padrao):
        x=input(f'{rotulo} [{padrao}] ► ').strip() or str(padrao)
        exigir(re.fullmatch('[0-9]{1,5}',x),'PORTA INVÁLIDA')
        return int(x)
    porta=ler('PORTA LOCAL',NOVOS[nome][1])
    instalar_novo(nome,porta,ler('PORTA SSH',22) if nome in ('socksPY','admturbo-ssh-xhttp') else None)


def obter(nome):
    arq={'x86_64':'amd64','aarch64':'arm64'}.get(platform.machine())
    item=f'{nome}-{arq}'
    exigir(item in DIGEST,'SEM PUBLICAÇÃO COMPATÍVEL COM ESTA ARQUITETURA')
    url=HCR_URL+arq if nome=='hcr-server' else ORIGEM+item
    return download(url,DIGEST[item],32)


def download(url,digest,limite):
    import urllib.request
    from urllib.parse import urlsplit
    from http.client import HTTPException

    class Github(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl):
            url=urlsplit(newurl)
            exigir(url.scheme=='https' and url.hostname in (
                'github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'),
                'ORIGEM RECUSADA')
            return super().redirect_request(req,fp,code,msg,headers,newurl)

    try:
        cliente=urllib.request.build_opener(urllib.request.ProxyHandler({}),Github())
        with cliente.open(url,timeout=100) as r:
            data=r.read(limite*1024*1024+1)
    except (OSError,HTTPException) as e:
        raise Falha('DOWNLOAD INTERROMPIDO') from e
    exigir(sha(data)==digest,'SHA-256 DIVERGENTE')
    return data


def dominio_dns(valor):
    valor = valor.lower().removesuffix('.')
    partes = valor.split('.')
    if (len(valor)>253 or len(partes)<2 or partes[-1].isdigit() or
            not all(re.fullmatch('[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',p) for p in partes)):
        raise Falha('DOMÍNIO INVÁLIDO.')
    return valor


def chave_dns(criar=False):
    """A chave privada X25519 nunca é passada em argumento nem escrita no log."""
    path = BASE/'slowdns.key'
    if criar and not os.path.lexists(path):
        with tempfile.NamedTemporaryFile(dir=BASE) as tmp:
            tmp.write(os.urandom(32).hex().encode()+b'\n')
            tmp.flush()
            os.fchmod(tmp.fileno(),0o600)
            os.link(tmp.name,path)
    seguro(path)
    if path.stat().st_mode & 0o077 or path.stat().st_size not in (64,65):
        raise Falha('CHAVE LOCAL INSEGURA OU INVÁLIDA.')
    privada = path.read_bytes().strip()
    if not re.fullmatch(b'[a-f0-9]{64}',privada):
        raise Falha('FORMATO DA CHAVE INVÁLIDO.')
    # X25519 em PKCS#8 (RFC 8410). O OpenSSL recebe a chave somente pela entrada padrão.
    der = bytes.fromhex('302e020100300506032b656e04220420'+privada.decode('ascii'))
    resultado = subprocess.run(['/usr/bin/openssl','pkey','-inform','DER','-pubout','-outform','DER'],
                               input=der,capture_output=True,env=AMBIENTE,cwd='/')
    if (resultado.returncode or len(resultado.stdout)!=44 or
            not resultado.stdout.startswith(bytes.fromhex('302a300506032b656e032100'))):
        raise Falha('NÃO FOI POSSÍVEL VALIDAR A CHAVE X25519.')
    return resultado.stdout[-32:].hex()


def definir(i,porta,ssh,dominio=''):
    nome,_=LOCAIS[i]
    exigir(type(porta)==int and 1024<=porta<=65535,'PORTA LOCAL INVÁLIDA')
    credencial=''
    if i==9:
        args=f'--listen-addr 127.0.0.1:{porta}'
    else:
        exigir(type(ssh)==int and 1<=ssh<=65535 and ssh!=porta,'PORTA SSH INVÁLIDA')
        args=f'--listen 127.0.0.1:{porta} --target 127.0.0.1:{ssh}'
        if i==5:
            credencial=f'LoadCredential=key:{BASE}/slowdns.key\n'
            args=(f'-udp 127.0.0.1:{porta} -privkey-file ${{CREDENTIALS_DIRECTORY}}/key '
                  f'{dominio_dns(dominio)} 127.0.0.1:{ssh}')
        if i==18:
            args+=' --transport plain --max-download-frame 16384 --download-poll-timeout 6s'
    return unidade(nome,credencial,f'{LIB/nome} {args}')


def unidade(nome,credencial,cmd):
    return f"""[Unit]
Description=ADMTurbo {nome} local
After=network.target
[Service]
Type=exec
DynamicUser=yes
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateDevices=yes
PrivateTmp=yes
ProtectKernelTunables=yes
ProtectControlGroups=yes
CapabilityBoundingSet=
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
TasksMax=128
MemoryMax=256M
{credencial}ExecStart={cmd}
""".encode()


def atualizar_hcr():
    nome='hcr-server'
    exe=LIB/nome
    unit=UNITS/(nome+'.service')
    def conferir():
        seguro(unit)
        seguro(exe)
        info=conferir_unidade(nome)
        exigir(info.get('FragmentPath')==str(unit) and info.get('Id')==unit.name and
               estado_servico(nome)=='PARADO','PARE A UNIDADE LOCAL DO ADMTURBO')
        spec=unit.read_bytes()
        portas=re.findall(rb'127\.0\.0\.1:([0-9]{1,5})',spec)
        exigir(len(portas)==2 and spec==definir(18,*map(int,portas)),'UNIDADE EXTERNA PRESERVADA')
        exigir(platform.machine()=='x86_64' and exe.stat().st_size<=32*1024*1024 and
               sha(exe.read_bytes())==HCR_ANTIGO,'HCR JÁ ATUALIZADO OU NÃO RECONHECIDO')
    with exclusivo():
        conferir()
        dados=obter(nome)
        conferir()
        gravar(exe,dados,0o755)
    print('HCR ATUALIZADO • USE 02 PARA INICIAR • SHA-256',sha(dados))


def instalar_local(i,porta,ssh,dominio=''):
    import socket
    nome,_=LOCAIS[i]
    spec=definir(i,porta,ssh,dominio)
    servico='slowdns' if i==5 else nome
    unit=UNITS/(servico+'.service')
    exe=LIB/nome
    with exclusivo():
        exigir(estado_servico(servico)=='AUSENTE','UNIDADE EXISTENTE OU SYSTEMD INDISPONÍVEL')
        exigir(not any(os.path.lexists(p) for p in (unit,exe)),'ARQUIVO EXISTENTE PRESERVADO')
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM if i==5 else socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1',porta))
        data=obter(nome)
        criar_pasta(LIB.parent,0o755)
        criar_pasta(LIB,0o755)
        exigir(LIB.stat().st_mode & 0o001,'DIRETÓRIO SEM ACESSO PARA O SERVIÇO')
        if i==5:
            print('CHAVE PÚBLICA •',chave_dns(criar=True))
        gravar(exe,data,0o755)
        try:
            registrar(servico,unit,spec)
        except BaseException:
            exe.unlink()
            raise
    print('INSTALADO • INICIE PELO MENU 02 • SHA-256',sha(data))


def instalado(pkg):
    r=subprocess.run(['/usr/bin/dpkg-query','-W','-f=${Status}',pkg],
                     env=AMBIENTE,capture_output=True,timeout=10)
    return r.returncode==0 and r.stdout==b'install ok installed'


def instalar_apt(i):
    pkg=PACOTES[i]
    exigir('ID=ubuntu' in Path('/etc/os-release').read_text().splitlines(),'REQUER UBUNTU')
    with exclusivo():
        if instalado(pkg):
            print('PACOTE JÁ INSTALADO •',pkg)
            return
        args=['/usr/bin/apt-get','--no-remove','--no-upgrade','--no-install-recommends','install',pkg]
        # Mostra o plano antes de permitir qualquer alteração pelo gerenciador.
        plano=executar(*args,'--simulate')
        print(plano)
        exigir(not re.search(r'^Inst \S+ \[|^Remv ',plano,re.M),'PLANO EXIGE ATUALIZAÇÕES OU REMOÇÕES')
        print('O UBUNTU PODE ABRIR PORTAS E INICIAR SERVIÇOS AGORA E NO BOOT.')
        if not sim('INSTALAR COM A POLÍTICA DO UBUNTU • '+pkg+'?'):
            return
        env=dict(AMBIENTE,DEBIAN_FRONTEND='noninteractive',NEEDRESTART_MODE='l')
        r=subprocess.run(args+['-y','-o','Dpkg::Options::=--force-confold'],cwd='/',env=env,umask=0o022)
        exigir(r.returncode==0 and instalado(pkg),'FALHA NO APT • CONSULTE A SAÍDA ACIMA')
        print('PACOTE INSTALADO • CONFIRA A CONFIGURAÇÃO E O ESTADO DO SERVIÇO')


def oferecer(i):
    if i==15:
        op=escolher('INSTALAR NÚCLEO',{'1':'V2RAY • VMESS','2':'XRAY • VLESS','0':'VOLTAR'})
        if op in ('1','2'):
            oferecer_novo('v2ray' if op=='1' else 'xray')
        return
    for nome,(n,_) in NOVOS.items():
        if i==n:
            return oferecer_novo(nome)
    if i in PACOTES:
        instalar_apt(i)
    elif i in LOCAIS:
        nome,padrao=LOCAIS[i]
        print('INSTALAÇÃO LOCAL • 127.0.0.1 • SERVIÇO SEM INÍCIO AUTOMÁTICO')
        origem='TURBOGH' if i==18 else 'TURBOSCRIPT'
        if not sim('INSTALAR '+nome+' DA RELEASE DO '+origem+'?'):
            return
        def numero(rotulo,valor):
            dado=input(f'{rotulo} [{valor}] ► ').strip() or str(valor)
            exigir(re.fullmatch('[0-9]{1,5}',dado),'PORTA INVÁLIDA')
            return int(dado)
        porta=numero('PORTA LOCAL',padrao)
        ssh=numero('PORTA SSH',22) if i!=9 else None
        dominio=input('DOMÍNIO DNS ► ').strip() if i==5 else ''
        instalar_local(i,porta,ssh,dominio)
    else:
        print('REQUER SERVIÇO EXTERNO COMPATÍVEL • SEM INSTALADOR NATIVO')


def servicos():
    while True:
        grupos,ok=inventario()
        itens={str(i):nome+' • '+resumo(grupos[i],ok) for i,(nome,_) in enumerate(MODULOS,1)}
        n=escolher('CONEXÕES E PROTOCOLOS',{**itens,'0':'VOLTAR'})
        if n=='0':
            return
        exigir(n in itens,'OPÇÃO INVÁLIDA')
        nome,padroes=MODULOS[int(n)-1]
        grupo=grupos[int(n)]
        if not grupo:
            caixa(nome,['NENHUMA UNIDADE INSTALADA DETECTADA' if ok else 'SYSTEMD INDISPONÍVEL',
                        'UNIDADES PROCURADAS',*(u+'.service' for u in padroes)])
            if ok:
                oferecer(int(n))
            input('ENTER PARA VOLTAR ')
            continue
        extras={}
        if n=='15' and ok:
            extras={k:v for k,v in [('91','v2ray'),('92','xray')] if v not in grupo}
        if len(grupo)>1 or extras:
            unidades={str(i):u for i,u in enumerate(grupo,1)}
            chave=escolher(nome,{**{k:u+' • '+grupo[u] for k,u in unidades.items()},**{k:'INSTALAR '+v.upper() for k,v in extras.items()},'0':'VOLTAR'})
            if chave=='0':
                continue
            if chave in extras:
                oferecer_novo(extras[chave])
                input('ENTER PARA VOLTAR ')
                continue
            exigir(chave in unidades,'OPÇÃO INVÁLIDA')
            unit=unidades[chave]
        else:
            unit=next(iter(grupo))
        gerenciar_unidade(nome,unit)


def ferramentas():
    while True:
        op=escolher('FERRAMENTAS EXTRAS',{'1':'RECURSOS DA VPS','2':'FAIL2BAN • '+estado_servico('fail2ban'),'0':'VOLTAR'})
        if op=='0':
            return
        if op=='1':
            caixa('RECURSOS',recursos())
            input('ENTER PARA VOLTAR ')
        elif op=='2':
            gerenciar_unidade('FAIL2BAN','fail2ban')


def menu():
    while True:
        try:
            acao=escolher('ADMTURBO '+VERSAO+' • PAINEL PRINCIPAL',{
                '1':'GERENCIAR CONTAS','2':'CONEXÕES E PROTOCOLOS','3':'FERRAMENTAS EXTRAS',
                '4':'ESTADO DA API E DOS BOTS','5':'CONFERIR INSTALAÇÃO','6':'RESTAURAR VERSÃO',
                '7':'REMOVER PAINEL','8':'SAIR DO SCRIPT','0':'SAIR'})
            if acao in ('0','8'):
                return
            if acao=='1':
                usuarios()
                continue
            if acao=='2':
                servicos()
                continue
            if acao=='3':
                ferramentas()
                continue
            if acao=='4':
                caixa('API E BOTS',[name+' • '+estado_servico(unit) for name,unit in API])
            if acao=='5':
                print('SHA-256',atual())
            if acao=='6' and sim('RESTAURAR A VERSÃO ANTERIOR?'):
                restaurar()
                return
            if acao=='7' and sim('REMOVER SOMENTE O COMANDO ADMTURBO?'):
                remover()
                return
        except (Falha,OSError,KeyError,subprocess.TimeoutExpired) as exc:
            print('OPERAÇÃO INTERROMPIDA •',exc)
        input('ENTER PARA VOLTAR ')


def main(args):
    exigir(os.geteuid()==0,'USE UMA CONTA ADMINISTRATIVA')
    os.umask(0o077)
    if args==['--instalar']:
        instalar()
    elif args==['--sincronizar-checkuser']:
        with exclusivo():
            sincronizar()
    elif len(args)==2 and args[0]=='--instalar-modulo' and args[1] in ('v2ray','xray'):
        oferecer_novo(args[1])
    elif len(args)==2 and args[0]=='--instalar-modulo':
        exigir(re.fullmatch('0?[1-9]|1[0-9]|20',args[1]),'MÓDULO INVÁLIDO')
        i=int(args[1])
        exigir(i in PACOTES or i in LOCAIS or any(i==x[0] for x in NOVOS.values()),'SEM INSTALADOR NATIVO')
        oferecer(i)
    elif args==['--chave-publica-dns']:
        print('CHAVE PÚBLICA •',chave_dns())
    elif args==['--modulos']:
        caixa('CONEXÕES E PROTOCOLOS',linhas_modulos())
    elif args==['--diagnostico']:
        caixa('ADMTURBO '+VERSAO,recursos()+['SHA-256 '+atual()]+list(linhas_modulos())+[n+' • '+estado_servico(u) for n,u in EXTRAS+API])
    elif args==['--restaurar']:
        restaurar()
    elif args==['--remover']:
        if sim('REMOVER SOMENTE O COMANDO ADMTURBO?'):
            remover()
    elif not args:
        menu()
    else:
        raise Falha('OPÇÃO INVÁLIDA')


if __name__=='__main__':
    try:
        main(sys.argv[1:])
    except (KeyboardInterrupt,EOFError):
        print()
    except (Falha,OSError,KeyError,subprocess.TimeoutExpired) as exc:
        sys.exit('OPERAÇÃO INTERROMPIDA • '+str(exc))
