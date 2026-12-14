"""Instala a árvore do painel em diretório novo. Não executa os arquivos ELF."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import runpy
import shutil
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
MANIFESTO = '7fc62d55e256b1167528e3d993c339d0f02f6d2ad3b6d49399497a39678fb173'
ARQUIVO = 'ADMTurbo2.0-linux-amd64.zip'
EXCLUIR = {'install','apiAccess/apiAccess'}
TEXTOS = ('bin/btun','bin/hcr','lang.ini','sshGo/config.json','isRoot','etc','banner','tela.py')


def hashes():
    raw = (ROOT/'SHA256SUMS').read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFESTO:
        raise ValueError('MANIFESTO DIFERENTE DA BASE AUDITADA')
    return {name:sha for sha,name in (line.split('  ') for line in raw.decode().splitlines())}


def conferir(name, data, expected):
    if hashlib.sha256(data).hexdigest()!=expected:
        raise ValueError('SHA-256 DIVERGENTE • '+name)
    return data


def local(name, expected):
    path = ROOT/name
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(ROOT):
        raise ValueError('ARQUIVO LOCAL INVÁLIDO • '+name)
    return conferir(name,path.read_bytes(),expected)


def empacotar(out):
    # O pacote de distribuição não inclui o instalador legado nem a API de licença.
    target = out/ARQUIVO
    with zipfile.ZipFile(target,'x') as z:
        for name,sha in hashes().items():
            if name in EXCLUIR:
                continue
            info = zipfile.ZipInfo(name)
            info.external_attr = 0o100644 << 16
            z.writestr(info,local(name,sha),compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    (out/'SHA256SUMS').write_text(digest+'  '+ARQUIVO+'\n')
    print(digest,ARQUIVO)


def instalar(out, pacote, bold):
    if platform.machine() not in ('x86_64','amd64'):
        raise ValueError('PAINEL DISPONÍVEL SOMENTE EM AMD64')
    manifest = {k:v for k,v in hashes().items() if k not in EXCLUIR}
    archive = zipfile.ZipFile(pacote) if pacote else None
    try:
        if archive and sorted(archive.namelist()) != sorted(manifest):
            raise ValueError('CONTEÚDO DO PACOTE DIVERGENTE')
        for name,sha in manifest.items():
            if archive:
                with archive.open(name) as f:
                    data = conferir(name,f.read(64*1024*1024),sha)
            else:
                data = local(name,sha)
            path = out/name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
            path.chmod(0o644 if name.endswith('.so') else 0o755)
    finally:
        if archive:
            archive.close()
    for name in TEXTOS:
        path = out/name
        path.write_bytes((ROOT/name).read_bytes())
        path.chmod(0o755 if name in ('isRoot','bin/btun','bin/hcr') else 0o644)
    runpy.run_path(str(ROOT/'traduzir.py'))['build'](out/'locale',False)
    if bold:
        (out/'negrito').touch()
    # O contêiner sem capacidades precisa atravessar as pastas do usuário que fez a instalação.
    for item in out.rglob("*"):
        item.chmod(0o755 if item.is_dir() or item.stat().st_mode & 0o111 else 0o644)
    out.chmod(0o755)
    files = sorted(p for p in out.rglob('*') if p.is_file())
    (out/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+
        '  '+str(p.relative_to(out))+'\n' for p in files))


def baixar():
    import urllib.request
    from urllib.parse import urlsplit
    from http.client import HTTPException
    class Github(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl):
            url=urlsplit(newurl)
            if url.scheme!='https' or url.hostname not in (
                    'github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'):
                raise ValueError('ORIGEM RECUSADA')
            return super().redirect_request(req,fp,code,msg,headers,newurl)
    base='https://github.com/PhoenixxZ2023/ADMTurbo2.0/releases/download/adm-legado-amd64-v1/'
    esperado='984d5ea5c84b59b67738b5110e99abd8c41df1c675f91dc830ab9e0004a58143'
    with tempfile.TemporaryFile() as f:
        h=hashlib.sha256()
        try:
            with urllib.request.build_opener(Github()).open(base+ARQUIVO,timeout=90) as r:
                while bloco:=r.read(1024*1024):
                    if f.tell()+len(bloco)>130*1024*1024:
                        raise ValueError('ZIP GRANDE DEMAIS')
                    h.update(bloco)
                    f.write(bloco)
        except HTTPException as exc:
            raise ValueError('DOWNLOAD INCOMPLETO') from exc
        if h.hexdigest()!=esperado:
            raise ValueError('SHA-256 DA RELEASE DIVERGENTE')
        f.seek(0)
        yield f


def preparar(dest, pacote=None, bold=True, release=False):
    dest = Path(dest).absolute()
    if os.path.lexists(dest):
        raise ValueError('DESTINO EXISTENTE PRESERVADO • '+str(dest))
    temp = Path(tempfile.mkdtemp(prefix='.admturbo-',dir=dest.parent))
    try:
        if release:
            empacotar(temp)
        else:
            instalar(temp,pacote,bold)
        if os.path.lexists(dest):
            raise ValueError('DESTINO OCUPADO')
        temp.rename(dest)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    print('PACOTE LOCAL CRIADO' if release else 'PAINEL INSTALADO EM DIRETÓRIO ISOLADO',dest)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destino',type=Path)
    p.add_argument('--sem-negrito',action='store_true')
    group=p.add_mutually_exclusive_group()
    group.add_argument('--baixar',action='store_true')
    group.add_argument('--pacote',type=Path)
    group.add_argument('--empacotar',action='store_true')
    args=p.parse_args()
    try:
        if args.baixar:
            from contextlib import contextmanager
            with contextmanager(baixar)() as f:
                preparar(args.destino,f,not args.sem_negrito)
        else:
            preparar(args.destino,args.pacote,not args.sem_negrito,args.empacotar)
    except (ValueError,OSError,zipfile.BadZipFile) as exc:
        p.exit(1,f'FALHA • {exc}\n')
