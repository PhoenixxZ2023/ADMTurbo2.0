"""Testes de instalação para o Docker e as máquinas descartáveis do CI."""
from pathlib import Path
import hashlib
import os
import socket
import struct
import time
import runpy
import sys
import subprocess
from unittest.mock import patch

# Ensaio local reproduz o cliente BHTTP v1/v2 com um destino SSH simulado.
def exact(sock, size):
    result = bytearray()
    while len(result) < size:
        data = sock.recv(size-len(result))
        if not data:
            raise EOFError('CONEXÃO ENCERRADA')
        result.extend(data)
    return bytes(result)


def transform(data, sid, mode, seq, response):
    prefix = sid + struct.pack('!BQB', mode, seq, response)
    stream = b''.join(hashlib.sha256(prefix+i.to_bytes(4,'big')).digest()
                      for i in range((len(data)+31)//32))
    return bytes(a ^ b for a,b in zip(data,stream))


def check(endpoint, target, version, calibration=False):
    sid = os.urandom(16)
    with socket.create_connection(endpoint, timeout=4) as client:
        def exchange(mode, seq, payload=b''):
            client.sendall(struct.pack('!B16sQI', mode,sid,seq,len(payload)) +
                           transform(payload,sid,mode,seq,0))
            status,size = struct.unpack('!BI',exact(client,5))
            assert status == (2 if mode==3 else 0) and size <= 524288
            return exact(client,size)

        if version == 2:
            result = exchange(5,0,struct.pack('!4sBBHI',b'BLN2',2,3,0,1))
            assert transform(result,sid,5,0,1).startswith(b'BOK2')
        else:
            assert exchange(1,0) == b''
        with target.accept()[0] as peer:
            peer.settimeout(4)
            banner = b'SSH-2.0-local\r\n'
            peer.sendall(banner)
            def read(seq):
                body = exchange(3,seq,struct.pack('!IH',16384,1))
                assert int.from_bytes(body[:4],'big') == len(body)-4
                return transform(body[4:],sid,3,seq,1)
            assert read(0) == banner
            assert exchange(4,0) == b''
            if calibration:
                return
            seq = 1
            for index in range(4):
                data = os.urandom(16384)
                receipt = exchange(1,index,data)
                if version == 2:
                    assert receipt == struct.pack('!BQ',1,index)
                assert exact(peer,len(data)) == data
                peer.sendall(data)
                received = bytearray()
                deadline = time.monotonic()+4
                while len(received)<len(data):
                    assert time.monotonic()<deadline
                    received.extend(read(seq))
                    assert exchange(4,seq) == b''
                    seq += 1
                assert received == data
            print('BHTTP',version,'• 64 KiB EM CADA SENTIDO • OK')


# A opção 09 deve encaminhar um datagrama UDP local e devolver a resposta via TCP.
def check_udpgw(port):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
        udp.bind(('127.0.0.1', 0))
        udp.settimeout(4)
        host, udp_port = udp.getsockname()
        address = socket.inet_aton(host) + struct.pack('!H', udp_port)
        header = struct.pack('<BH', 0, 7) + address
        request = b'admturbo-udp:' + os.urandom(32)
        body = header + request
        with socket.create_connection(('127.0.0.1', port), timeout=4) as client:
            client.sendall(struct.pack('<H', len(body)) + body)
            data, sender = udp.recvfrom(2048)
            assert data == request, 'BADVPN: DATAGRAMA ENCAMINHADO DIFERENTE'
            response = b'resposta:' + data
            udp.sendto(response, sender)
            (size,) = struct.unpack('<H', exact(client, 2))
            expected = header + response
            assert size == len(expected), 'BADVPN: TAMANHO DA RESPOSTA INVÁLIDO'
            assert exact(client, size) == expected, 'BADVPN: RESPOSTA INVÁLIDA'
    print('BADVPN • UDP IPv4 IDA E VOLTA • OK')


a=runpy.run_path('admturbo.py')
if sys.argv[1:]==['apt']:
    assert Path('/descartavel').is_file() and Path('/usr/sbin/policy-rc.d').exists()
    a['instalar']()
    for i,pkg in a['PACOTES'].items():
        with patch('builtins.input',return_value='s'):
            a['instalar_apt'](i)
        assert a['instalado'](pkg)
        a['instalar_apt'](i)
        print('APROVADO • APT',pkg)
    for cmd in [['/usr/sbin/sshd','-t'],['/usr/sbin/squid','-k','parse'],
                ['openvpn','--version'],['wg','--version'],['stunnel4','-version'],['dropbear','-V']]:
        subprocess.run(cmd,check=True)
elif sys.argv[1:]==['local']:
    assert os.environ.get('ADM_CI')=='descartavel' and os.geteuid()==0
    a['instalar']()
    for i,(nome,porta) in a['LOCAIS'].items():
        with socket.socket() as target:
            if i==19:
                target.bind(('127.0.0.1',0))
                target.listen()
                target.settimeout(4)
            a['instalar_local'](i,porta,target.getsockname()[1] if i==19 else 22,'dns.example.org')
            if i==5:
                nome='slowdns'
                assert len(a['chave_dns']())==64
            assert a['estado_servico'](nome)=='PARADO'
            try:
                a['operar'](nome,'start')
                for _ in range(40):
                    if i==5:
                        if any(row.split()[1]==f'0100007F:{porta:04X}' for row in Path('/proc/net/udp').read_text().splitlines()[1:]):
                            break
                        time.sleep(.2)
                        continue
                    try:
                        with socket.create_connection(('127.0.0.1',porta),timeout=1):
                            break
                    except OSError:
                        time.sleep(.2)
                else:
                    raise RuntimeError(nome)
                assert a['estado_servico'](nome)=='ATIVO'
                if i in (9,19):
                    sockets=subprocess.check_output(['ss','-H','-lnt',f'sport = :{porta}'],text=True)
                    assert [linha.split()[3] for linha in sockets.splitlines()]==[f'127.0.0.1:{porta}']
                if i==9:
                    check_udpgw(porta)
                if i==19:
                    endpoint=('127.0.0.1',porta)
                    check(endpoint,target,1)
                    check(endpoint,target,2,True)
                    check(endpoint,target,2)
            finally:
                subprocess.run(['systemctl','stop',nome+'.service'],check=True)
            print('APROVADO • ESCUTA LOCAL',nome)
else:
    raise SystemExit('USE SOMENTE NO CI DESCARTÁVEL')
