"""Testes offline em pastas temporárias. Nenhuma unidade real é iniciada."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import ast
import os
import json

if os.geteuid()==0:
    raise SystemExit("EXECUTE OS TESTES SEM ROOT")
root=Path(__file__).resolve().parent
for file in ['bin/btun','bin/hcr','banner','bashrc','install.sh','isRoot','apiAccess/setup.sh']:
    subprocess.run(['bash','-n',root/file],check=True)
ast.parse((root/'apiAccess/autoLic').read_text())
json.loads((root/'sshGo/config.json').read_text())
for cmd,binary in [('btun','bilola-server'),('hcr','hcr-server')]:
    with TemporaryDirectory() as temp:
        base=Path(temp)
        src=root/'bin'/binary
        code=(root/'bin'/cmd).read_text()
        code=code.replace('[[ $EUID == 0 ]]','true').replace('/etc/systemd/system/',temp+'/').replace('/usr/local/lib/',temp+'/').replace('/etc/ADMRufu2.0/bin/',str(root/'bin')+'/')
        target=base/'script'
        target.write_text(code)
        service=base/(cmd+'.service')
        exe=base/binary
        stub=base/'systemctl'
        stub.write_text('#!/bin/bash\necho "$@" >> chamadas\nif [[ $1 == show ]]; then echo not-found; fi\n')
        stub.chmod(0o700)
        def check(args,expected):
            proc=subprocess.run(['/bin/bash',target,*args.split()],cwd=base,capture_output=True,
                env={'PATH':temp+':/usr/bin:/bin'},timeout=4)
            if proc.returncode!=expected:
                raise RuntimeError((cmd,args,proc.stderr))
        check('--help',0)
        for bad in ['--on --ssh','--off --on','--on --port 65536','--on --port 0',
                    '--on --port 22','--port 8080','--on --ssh xyz']:
            check(bad,1)
        service.write_text('externo')
        check('--off',1)
        check('--on',1)
        assert service.read_text()=='externo' and not (base/'chamadas').exists()
        service.unlink()
        check('--on --port 17890 --ssh 2200',0)
        assert exe.read_bytes()==src.read_bytes()
        assert ':17890' in service.read_text() and ':2200' in service.read_text()
        check('--on',1)
        check('--off',0)
        assert not exe.exists() and not service.exists()
        print(cmd,'• SIMULAÇÃO OK')
