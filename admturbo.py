#!/usr/bin/python3 -I
"""ADMTurbo 2.1 • Administração local sem dependências Python externas."""
import contextlib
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

VERSAO = '2.1.1'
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
    escolha=escolher(f'{nome} • {unit}.service • {estado}',opcoes)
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
DIGEST = {
    'SlowDNS-amd64':'2f295eb2e8697878dd1c0b429a81f8b2c95d76bf6c57082db122979bdb24e016',
    'SlowDNS-arm64':'61c29d08ed868ff157f30e8285537b43c24bd155330c8c628c2636430c78c79d',

    "badvpn-udpgw-amd64":"48832133b7bdff20261bac41713e3ea231404b85764c1143d2095311867fb43f",
    "badvpn-udpgw-arm64":"7118dba18494229f7455eb7c099871118de418dbfdd22da2cba98daf5ebf8642",
    "bilola-server-amd64":"e7315241cca11acc2c483604f94ea80905248fc5a751954eec67497cb7f7e82b",
    "bilola-server-arm64":"50ddb78a0c1378edb788ce91875754a3acf84d12c4dcbc7044f9d31f6488eede",
    "hcr-server-amd64":"68a66ed49750965680315a60ce05260cdbb77c2b86b3a80938844cb4855fa085",
}


def obter(nome):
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

    arq={'x86_64':'amd64','aarch64':'arm64'}.get(platform.machine())
    item=f'{nome}-{arq}'
    exigir(item in DIGEST,'SEM PUBLICAÇÃO COMPATÍVEL COM ESTA ARQUITETURA')
    try:
        cliente=urllib.request.build_opener(urllib.request.ProxyHandler({}),Github())
        with cliente.open(ORIGEM+item,timeout=60) as r:
            data=r.read(32*1024*1024+1)
    except (OSError,HTTPException) as e:
        raise Falha('DOWNLOAD INTERROMPIDO • '+item) from e
    exigir(sha(data)==DIGEST[item],'SHA-256 DIVERGENTE')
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
{credencial}ExecStart={LIB/nome} {args}
""".encode()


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
            gravar(unit,spec,0o644)
            try:
                executar('/usr/bin/systemctl','daemon-reload')
                info=conferir_unidade(servico)
                exigir(info.get('FragmentPath')==str(unit),'CONFLITO DE UNIDADES')
            except BaseException:
                unit.unlink()
                with contextlib.suppress(Exception):
                    executar('/usr/bin/systemctl','daemon-reload')
                raise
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
    if i in PACOTES:
        instalar_apt(i)
    elif i in LOCAIS:
        nome,padrao=LOCAIS[i]
        print('INSTALAÇÃO LOCAL • 127.0.0.1 • SERVIÇO SEM INÍCIO AUTOMÁTICO')
        if not sim('INSTALAR '+nome+' DA RELEASE DO TURBOSCRIPT?'):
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
        if len(grupo)>1:
            unidades={str(i):u for i,u in enumerate(grupo,1)}
            chave=escolher(nome,{**{k:u+' • '+grupo[u] for k,u in unidades.items()},'0':'VOLTAR'})
            if chave=='0':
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
    elif len(args)==2 and args[0]=='--instalar-modulo':
        exigir(re.fullmatch('0?[1-9]|1[0-9]',args[1]),'MÓDULO INVÁLIDO')
        i=int(args[1])
        exigir(i in PACOTES or i in LOCAIS,'SEM INSTALADOR NATIVO')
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
