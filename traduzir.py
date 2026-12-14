"""Gera catálogos GNU gettext sem carregar os executáveis do painel."""
import argparse
import gettext
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'locale/en/LC_MESSAGES'
HEADER = 'Language: pt_BR\nContent-Type: text/plain; charset=UTF-8\nPlural-Forms: nplurals=2; plural=(n > 1);\n'


def compile_mo(messages):
    pairs = sorted((k.encode(), v.encode()) for k, v in messages.items())
    n = len(pairs)
    header = struct.pack('<7I', 0x950412de, 0, n, 28, 28+8*n, 0, 0)
    tables = bytearray()
    payload = bytearray()
    for column in zip(*pairs):
        for data in column:
            tables += struct.pack('<II', len(data), 28+16*n+len(payload))
            payload += data + b'\0'
    return header + tables + payload


def build(out, bold):
    entries = json.loads((ROOT/'pt_BR.json').read_text())
    data = {k:v[0] for k,v in entries.items()}
    if not all(k and v.strip() and not any(ord(c)<32 for c in k+v) for k,v in data.items()):
        raise ValueError('TEXTO VAZIO OU CARACTERE DE CONTROLE')
    dest = out/'pt_BR/LC_MESSAGES'
    dest.mkdir(parents=True, exist_ok=False)
    known = set()
    old = total = count = 0
    names = {name for values in entries.values() for name in values[1:]}
    for name in sorted(names):
        if not name.isalnum() and not name.replace('-', '').isalnum():
            raise ValueError('DOMÍNIO INVÁLIDO')
        binary = Path(name)
        source = SOURCE / (binary.name+'.mo')
        keys = set()
        if source.exists():
            with source.open('rb') as f:
                keys.update(gettext.GNUTranslations(f)._catalog)
            keys.discard('')
            old += len(keys)
            if keys-data.keys():
                raise ValueError(f'TRADUÇÕES AUSENTES EM {source.name}')
        keys.update(k for k,v in entries.items() if binary.name in v[1:])
        if not keys:
            continue
        known.update(keys)
        msgs = {'': HEADER}
        for k in sorted(keys):
            msgs[k] = ('\033[1m'+data[k]+'\033[22m') if bold else data[k]
        target = dest / binary.name
        target.with_suffix('.mo').write_bytes(compile_mo(msgs))
        def quote(s):
            return json.dumps(s,ensure_ascii=False).replace(r'\u001b',r'\033')
        target.with_suffix('.po').write_text(''.join(
            f'msgid {quote(k)}\nmsgstr {quote(v)}\n\n' for k,v in msgs.items()))
        catalog = gettext.translation(binary.name, str(out), languages=['pt_BR'])
        for k in keys:
            if catalog.gettext(k)!=msgs[k]:
                raise ValueError('FALHA AO VALIDAR '+binary.name)
        total += len(keys)
        count += 1
    print(f'{count} CATÁLOGOS • {old} ENTRADAS ORIGINAIS • {total} ENTRADAS • {len(known)} TEXTOS DISTINTOS')
    if known != data.keys() or count != 40 or old != 750:
        raise ValueError('CATÁLOGOS INCOMPLETOS')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destino',type=Path)
    parser.add_argument('--sem-negrito',action='store_true')
    args=parser.parse_args()
    build(args.destino, not args.sem_negrito)
