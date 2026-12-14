"""Confere os catálogos com o gettext do Linux, sem executar a suíte."""
import ctypes
import json
import locale
import os
from pathlib import Path
import tempfile
import runpy

root = Path(__file__).resolve().parent
build = runpy.run_path(str(root/'traduzir.py'))['build']
lib = ctypes.CDLL(None)
lib.bindtextdomain.restype = lib.dgettext.restype = ctypes.c_char_p
os.environ['LANGUAGE']='pt_BR'
locale.setlocale(locale.LC_ALL, 'pt_BR.UTF-8')
messages=json.loads((root/'pt_BR.json').read_text())
with tempfile.TemporaryDirectory() as tmp:
    for bold in (False, True):
        out = Path(tmp)/str(bold)
        build(out, bold)
        for key,(text,*domains) in messages.items():
            expected = ('\033[1m'+text+'\033[22m') if bold else text
            for domain in domains:
                lib.bindtextdomain(domain.encode(),os.fsencode(out))
                if lib.dgettext(domain.encode(),key.encode()) != expected.encode():
                    raise ValueError((domain,key))
print('GETTEXT DO LINUX • OK')
