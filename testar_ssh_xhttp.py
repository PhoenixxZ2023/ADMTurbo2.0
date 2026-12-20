"""Teste do instalador real, exclusivo de runner descartável."""
import os
from pathlib import Path
import pwd
import shlex
import socket
import subprocess as sp
import tempfile
import time

HOST = '127.0.0.1'
UNIT = 'admturbo-ssh-xhttp.service'


def porta_livre():
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


def esperar(porta):
    for _ in range(75):
        try:
            with socket.create_connection((HOST, porta), timeout=.2):
                return
        except OSError:
            time.sleep(.1)
    raise RuntimeError(f'porta {porta} não iniciou')


def executar(*args, **kw):
    try:
        return sp.run(args, check=True, timeout=90, **kw)
    except sp.CalledProcessError as err:
        if err.stderr:
            print(err.stderr.decode(errors="replace"))
        raise


def ensaio():
    user = 'adm_xhttp_ensaio'
    assert user != 'root' and pwd.getpwnam(user).pw_uid >= 1000
    ssh_porta, xhttp_porta = porta_livre(), porta_livre()
    while xhttp_porta == ssh_porta:
        xhttp_porta = porta_livre()
    with tempfile.TemporaryDirectory(prefix='admturbo-ssh-xhttp-', dir='/run') as tmp:
        d = Path(tmp)
        d.chmod(0o755)
        proxy = Path(os.environ['ADM_XHTTP_PROXY']).resolve()
        for name in ('host', 'user', 'wrong'):
            executar('ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(d/name))
        (d/'authorized_keys').write_bytes((d/'user.pub').read_bytes())
        (d/'authorized_keys').chmod(0o644)
        (d/'sshd_config').write_text(
            f'Port {ssh_porta}\nListenAddress {HOST}\nHostKey {d}/host\n'
            f'PidFile {d}/pid\nAuthorizedKeysFile {d}/authorized_keys\nAllowUsers {user}\n'
            'UsePAM yes\nPermitRootLogin no\nPasswordAuthentication no\n'
            'KbdInteractiveAuthentication no\nDisableForwarding yes\nForceCommand /bin/cat\n'
        )
        with sp.Popen(['/usr/sbin/sshd', '-D', '-e', '-f', str(d/'sshd_config')]) as server:
            try:
                esperar(ssh_porta)
                executar('python3','-I','-B','admturbo.py','--instalar')
                executar('/usr/local/sbin/admturbo', '--instalar-modulo', '20',
                         input=f'S\n{xhttp_porta}\n{ssh_porta}\n'.encode())
                executar('systemd-analyze', 'verify', f'/etc/systemd/system/{UNIT}')
                assert sp.check_output(['systemctl','is-enabled',UNIT]).strip() == b'static'
                executar('systemctl', 'start', UNIT)
                esperar(xhttp_porta)
                listeners = sp.check_output(['ss','-H','-lnt',f'sport = :{xhttp_porta}'],text=True)
                assert [line.split()[3] for line in listeners.splitlines()] == [f'{HOST}:{xhttp_porta}']
                cert = Path('/var/lib/admturbo/admturbo-ssh-xhttp/cert')
                key = cert.with_name('key')
                assert key.stat().st_mode & 0o077 == 0
                (d/'known_hosts').write_text('adm-ensaio '+(d/'host.pub').read_text())
                cmd = [str(proxy), f'https://{HOST}:{xhttp_porta}/', str(cert)]
                args = ['ssh','-F','/dev/null','-T','-o','BatchMode=yes',
                        '-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes',
                        '-o',f'UserKnownHostsFile={d}/known_hosts','-o','GlobalKnownHostsFile=/dev/null',
                        '-o','HostKeyAlias=adm-ensaio','-o','ConnectTimeout=6',
                        '-o','ProxyCommand='+shlex.join(cmd)]
                dados = os.urandom(65536)
                sessao = executar(*args,'-i',str(d/'user'),f'{user}@localhost',input=dados,capture_output=True)
                assert sessao.stdout == dados
                negada = sp.run([*args,'-i',str(d/'wrong'),f'{user}@localhost'],input=b'',capture_output=True,timeout=20)
                assert negada.returncode != 0 and b'Permission denied (publickey)' in negada.stderr
                print('SSH_XHTTP: login SSH autorizado, chave errada rejeitada e 64 KiB em cada sentido.')
                executar('systemctl','restart',UNIT)
                esperar(xhttp_porta)
                assert executar(*args,'-i',str(d/'user'),f'{user}@localhost',input=b'reinicio',capture_output=True).stdout == b'reinicio'
            finally:
                if Path(f'/etc/systemd/system/{UNIT}').exists():
                    sp.run(['journalctl','-u',UNIT,'-n','15','--no-pager'],check=False)
                    sp.run(['systemctl','stop',UNIT],check=False)
                server.terminate()


if __name__ == '__main__':
    if os.environ.get('ADM_CI') != 'descartavel' or os.geteuid() != 0:
        raise SystemExit('EXCLUSIVO DE RUNNER DESCARTÁVEL')
    ensaio()
