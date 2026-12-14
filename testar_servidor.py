"""Exclusivo de contêiner de testes sem rede. Não executar na VPS."""
import importlib.util
import os
from pathlib import Path
import pwd
import secrets
import subprocess
from unittest.mock import patch

if not Path('/.dockerenv').exists() or not Path('/descartavel').exists() or os.getuid():
    raise SystemExit('EXCLUSIVO DO CONTÊINER DESCARTÁVEL')
if set(os.listdir('/sys/class/net'))!={'lo'}:
    raise SystemExit('REDE NÃO ISOLADA')
spec=importlib.util.spec_from_file_location('adm','/work/admturbo.py')
a=importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


def call(*args,ok=True,entrada=''):
    r=subprocess.run(args,input=entrada,capture_output=True,text=True,timeout=15)
    if (r.returncode==0)!=ok:
        raise RuntimeError(args,r.returncode,r.stderr)
    return r.stdout


def recusar(fn,*args):
    try:
        fn(*args)
    except (a.Falha,KeyError):
        return
    raise AssertionError(fn.__name__)


menu=Path('/usr/local/bin/menu')
menu.write_text('ORIGINAL')
cmd=a.COMANDO
cmd.parent.mkdir(exist_ok=True)
cmd.write_text('EXTERNO')
inst=['bash','/work/install.sh','--servidor']
call(*inst,ok=False)
assert cmd.read_text()=='EXTERNO'
cmd.unlink()
call(*inst)
original=cmd.read_bytes()
assert original==Path('/work/admturbo.py').read_bytes()
call(*inst)
assert not a.ANTERIOR.exists()
assert 'ADMTURBO' in call(cmd,'--diagnostico')
assert 'CONTAS LINUX' in call(cmd,entrada='1\n4\n\n0\n8\n')
assert 'WIREGUARD' in call(cmd,'--modulos')
assert 'WIREGUARD' in call(cmd,entrada='2\n0\n8\n')
print('APROVADO • INSTALAÇÃO, REPETIÇÃO, MENUS E CONFLITOS')
nome='adm_exemplo'
call('useradd','-M','adm_externo')
externo=pwd.getpwnam('adm_externo')
recusar(a.alterar,'adm_externo','2')
assert pwd.getpwnam('adm_externo')==externo
recusar(a.criar,'root','7','x')
recusar(a.criar,'adm_erro','7','')
try:
    pwd.getpwnam('adm_erro')
    raise AssertionError('CONTA PARCIAL')
except KeyError:
    assert not (a.CONTAS/'adm_erro').exists()
a.criar(nome,'7',secrets.token_hex(20))
assert a.conta(nome)[0]=='ATIVA'
a.alterar(nome,'6')
assert a.conta(nome)[0]=='BLOQUEADA'
a.alterar(nome,'7')
a.alterar(nome,'3',secrets.token_hex(20))
call('chage','-E','2001-01-01',nome)
assert a.conta(nome)[0]=='VENCIDA'
a.alterar(nome,'5','29')
assert a.conta(nome)==('ATIVA',a.hoje()+a.timedelta(days=29))
assert any(nome in r for r in a.lista())
call('usermod','-aG','daemon',nome)
recusar(a.alterar,nome,'2')
call('gpasswd','-d',nome,'daemon')
print('APROVADO • CONTAS, VALIDADE, BLOQUEIO, SENHA E RECUSA DE CONTAS EXTERNAS')
recusar(a.operar,'ssh','stop')
recusar(a.operar,'squid','enable')
with patch.object(a,'conferir_unidade'),patch.object(a,'estado_servico',side_effect=['PARADO','ATIVO']),patch.object(a,'executar') as run:
    a.operar('squid','start')
    run.assert_called_once_with('/usr/bin/systemctl','start','squid.service')
new=Path('/tmp/atualizacao.py')
new.write_bytes(original+b'\n# revisao\n')
call('/usr/bin/python3','-I',new,'--instalar')
assert cmd.read_bytes()==new.read_bytes()
call(cmd,'--restaurar')
assert cmd.read_bytes()==original
old=a.VERSOES/(a.ANTERIOR.read_text()+'.py')
old.write_bytes(b'alterado')
call(cmd,'--restaurar',ok=False)
assert cmd.read_bytes()==original
call(cmd,'--remover',entrada='\n')
assert cmd.exists()
call(cmd,'--remover',entrada='s\n')
assert not cmd.exists() and menu.read_text()=='ORIGINAL' and a.conta(nome)[0]=='ATIVA'
call(*inst)
a.alterar(nome,'2')
assert not (a.CONTAS/nome).exists()
print('APROVADO • ATUALIZAÇÃO, RESTAURAÇÃO, ADULTERAÇÃO E REMOÇÃO')
