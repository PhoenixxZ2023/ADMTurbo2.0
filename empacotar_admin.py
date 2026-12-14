"""Distribuição do administrador sem arquivos compilados da suíte original."""
from pathlib import Path
import hashlib
import zipfile

ROOT = Path(__file__).resolve().parent
NOME = 'ADMTurbo-2.0.0-Servidor'


def pacote(destino):
    arquivos = {nome:(ROOT/origem).read_bytes() for nome,origem in (
        ('admturbo.py','admturbo.py'),('README.md','SERVIDOR.md'),('AUDITORIA.md','AUDITORIA.md'))}
    arquivos['SHA256SUMS']=''.join(hashlib.sha256(data).hexdigest()+'  '+name+'\n'
                                   for name,data in sorted(arquivos.items())).encode()
    with zipfile.ZipFile(destino,'x') as z:
        for nome,data in sorted(arquivos.items()):
            info=zipfile.ZipInfo(NOME+'/'+nome)
            info.external_attr=0o100644<<16
            z.writestr(info,data,compress_type=zipfile.ZIP_STORED)
    print(hashlib.sha256(destino.read_bytes()).hexdigest(),destino.name)


if __name__=='__main__':
    pacote(Path.cwd()/(NOME+'.zip'))
