"""Exercita a instalação e o empacotamento sem executar os ELF."""
from pathlib import Path
import tempfile
import subprocess
import zipfile

root=Path(__file__).resolve().parent

def test(*args,ok=True):
    r=subprocess.run(['bash','install.sh',*args],cwd=root,capture_output=True,text=True)
    if (r.returncode==0)!=ok:
        raise RuntimeError((args,r.stderr))

with tempfile.TemporaryDirectory() as t:
    tmp=Path(t)
    dest=tmp/'painel'
    repo=tmp/'lote'
    test('--empacotar',repo)
    subprocess.run(['sha256sum','--strict','-c','SHA256SUMS'],cwd=repo,check=True)
    package=next(repo.glob('*.zip'))
    with zipfile.ZipFile(package) as z:
        assert len(z.namelist())==66 and 'install' not in z.namelist()
    test('--instalar',dest,'--pacote',package)
    subprocess.run(['sha256sum','--strict','--quiet','-c','SHA256SUMS'],cwd=dest,check=True)
    assert (dest/'sbin/menu').read_bytes()==(root/'sbin/menu').read_bytes()
    assert dest.stat().st_mode & 0o005 == 0o005
    assert not (dest/'apiAccess').exists() and not (dest/'install').exists()
    assert len(list(dest.rglob('*.mo')))==40
    test('--instalar',dest,ok=False)
    link=tmp/'link'
    link.symlink_to(dest)
    test('--instalar',link,ok=False)
    with zipfile.ZipFile(package,'a') as z:
        z.writestr('../invalido',b'')
    test('--instalar',tmp/'recusado','--pacote',package,ok=False)
    assert not (tmp/'invalido').exists() and not (tmp/'recusado').exists()
    assert not list(tmp.glob('.admturbo-*'))
    print('PACOTE, INSTALAÇÃO E PROTEÇÃO CONTRA SOBRESCRITA • OK')
