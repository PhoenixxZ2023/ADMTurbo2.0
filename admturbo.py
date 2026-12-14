#!/usr/bin/python3 -I
"""ADMTurbo 2.0 • Administração local sem dependências Python externas."""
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

VERSAO = '2.0.0'
BASE = Path('/var/lib/admturbo')
CONTAS = BASE/'contas'
VERSOES = BASE/'versoes'
COMANDO = Path('/usr/local/sbin/admturbo')
ANTERIOR = BASE/'anterior'
AMBIENTE = {'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C.UTF-8',
            'SYSTEMD_PAGER':'cat','SYSTEMD_COLORS':'0'}
MARCA = 'ADMTurbo-2'
SERVICOS = (
    ('SSH','ssh'), ('DROPBEAR','dropbear'), ('SOCKS PYTHON','python'),
    ('STUNNEL','stunnel4'), ('SLOWDNS','slowdns'), ('WS-EPRO','ws-epro'),
    ('UDP-CUSTOM','udp-custom'), ('UDP-HYSTERIA','udp-hysteria'),
    ('BADVPN-UDPGW','badvpn-udpgw'), ('SQUID','squid'), ('OPENVPN','openvpn@server'),
    ('CHECKUSER','checkuser'), ('ATOKEN E HASH','aToken'), ('FILEBROWSER','filebrowser'),
    ('V2RAY','v2ray'), ('SSHGO','sshGO'), ('WIREGUARD','wg-quick@wg0'),
    ('HCR CUSTOM','hcr'), ('BHTTP TUNNEL','btun'), ('XRAY','xray'),
    ('FAIL2BAN','fail2ban'))
OPERAVEIS = {'stunnel4','squid','fail2ban'}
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
    path.mkdir(mode=modo,exist_ok=True)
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


def operar(unit,acao):
    exigir(unit in OPERAVEIS and acao in ('start','stop','restart'),'AÇÃO NÃO PERMITIDA')
    exigir(estado_servico(unit) in ('ATIVO','PARADO','FALHOU'),'SERVIÇO INDISPONÍVEL')
    executar('/usr/bin/systemctl',acao,unit+'.service')
    exigir(estado_servico(unit) in (('PARADO','AUSENTE') if acao=='stop' else ('ATIVO',)),'ESTADO FINAL INESPERADO')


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


def servicos():
    while True:
        itens={str(i):nome+' • '+estado_servico(unit) for i,(nome,unit) in enumerate(SERVICOS,1)}
        n=escolher('CONEXÕES E PROTOCOLOS',{**itens,'0':'VOLTAR'})
        if n=='0':
            return
        exigir(n in itens,'OPÇÃO INVÁLIDA')
        nome,unit=SERVICOS[int(n)-1]
        if unit in OPERAVEIS and estado_servico(unit) in ('ATIVO','PARADO','FALHOU'):
            acao=escolher(nome,{'1':'INICIAR','2':'PARAR','3':'REINICIAR','0':'VOLTAR'})
            cmd={'1':'start','2':'stop','3':'restart'}.get(acao)
            if cmd and sim({"start":"INICIAR","stop":"PARAR","restart":"REINICIAR"}[cmd]+' • '+nome+'?'):
                operar(unit,cmd)
        else:
            print(unit+'.service','• CONSULTA •',estado_servico(unit))
            input('ENTER PARA VOLTAR ')


def menu():
    while True:
        try:
            acao=escolher('ADMTURBO '+VERSAO+' • PAINEL PRINCIPAL',{
                '1':'GERENCIAR CONTAS','2':'CONEXÕES E PROTOCOLOS','3':'RECURSOS DA VPS',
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
                caixa('RECURSOS',recursos())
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
    elif args==['--diagnostico']:
        caixa('ADMTURBO '+VERSAO,recursos()+['SHA-256 '+atual()]+[n+' • '+estado_servico(u) for n,u in SERVICOS+API])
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
