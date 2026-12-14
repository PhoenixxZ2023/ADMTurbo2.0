# ADMTURBO 2.0

**GERENCIADOR DE VPS • PORTUGUÊS DO BRASIL**

[Projeto](https://github.com/PhoenixxZ2023/ADMTurbo2.0) · [Auditoria](AUDITORIA.md) · [Inventário dos binários](inventario.tsv) · [SHA-256](SHA256SUMS)

**REVISÃO PARA ANÁLISE. NÃO USE O INSTALADOR ORIGINAL EM UMA VPS DE PRODUÇÃO.**

Esta revisão preserva o menu compilado e a numeração original. O pacote de idioma contém 40 catálogos. A revisão não instala o painel na VPS. O instalador ELF original ainda está no repositório e não deve ser executado diretamente.

## CONFERIR OS ARQUIVOS

Em um computador Linux com Git, Python 3.10 ou posterior e a localidade `pt_BR.UTF-8` disponível, use uma conta comum.

```bash
git clone --depth 1 --branch revisao/pt-br-auditoria https://github.com/PhoenixxZ2023/ADMTurbo2.0.git
cd ADMTurbo2.0
bash install.sh --verificar
python3 -I -B testar_scripts.py
```

## GERAR O PACOTE DE IDIOMA

Escolha uma das opções. O gerador cria `locale/pt_BR/LC_MESSAGES` na cópia do projeto e recusa sobrescrever uma pasta de idioma existente.

**MAIÚSCULAS E NEGRITO**

```bash
bash install.sh --idioma
```

**MAIÚSCULAS SEM CÓDIGOS DE FORMATAÇÃO**

```bash
bash install.sh --idioma --sem-negrito
```

Os arquivos `.po` permitem revisão humana. O painel consulta os arquivos `.mo` pelo gettext. Edite [pt_BR.json](pt_BR.json) para regenerar as traduções. O primeiro item de cada lista é a tradução e os demais indicam os módulos associados. Preserve as chaves de origem, inclusive espaços. Os comandos, nomes de arquivos e identificadores técnicos mantêm a grafia necessária.

O arquivo `lang.ini` referencia a árvore original em `/etc/ADMRufu2.0/locale`. A geração local não copia arquivos para esse diretório. O menu pode conter textos fixos ou ignorar o idioma escolhido. O teste automatizado verifica as traduções na biblioteca do Linux. A aparência final no terminal e o seletor de idioma do executável ainda precisam de validação.

## COMPATIBILIDADE E ORIGEM

O repositório contém executáveis x86-64 da suíte ADMRufu2.0. Os nomes internos foram preservados por compatibilidade. A tradução não transfere a autoria dos módulos originais. Este repositório não inclui os fontes necessários para reconstruir os 68 arquivos ELF.
