# ADMTURBO 2.0

**PAINEL ORIGINAL EM PORTUGUÊS DO BRASIL • LINUX AMD64**

[Projeto](https://github.com/PhoenixxZ2023/ADMTurbo2.0) · [Auditoria](AUDITORIA.md) · [Inventário](inventario.tsv) · [SHA-256](SHA256SUMS)

## INSTALAÇÃO ISOLADA

Use um computador ou uma VPS descartável com Ubuntu 22.04 AMD64, Git, Bash, Python 3.10 ou posterior e Docker disponível. Escolha um diretório de usuário. Não execute o instalador antigo da branch principal. Para obter a revisão, use a branch indicada abaixo.

```bash
git clone --depth 1 --branch revisao/pt-br-auditoria https://github.com/PhoenixxZ2023/ADMTurbo2.0.git
cd ADMTurbo2.0
bash install.sh --instalar "$HOME/ADMTurbo-painel"
bash visualizar.sh "$HOME/ADMTurbo-painel"
```

O primeiro comando de instalação confere o manifesto e os binários, gera os catálogos em português e monta o painel numa pasta nova. O visualizador cria uma imagem Ubuntu com as dependências e abre o executável original em um contêiner descartável com a rede desativada. O Docker precisa de internet para construir a imagem. O painel fica montado somente para leitura.

**LIMITES** — Use para conferir os menus. A sessão isolada não gerencia a VPS. Indicadores de contas e de serviços podem ficar indisponíveis. Não digite credenciais reais. Não há integração com o login, o SSH, o APT ou o firewall do host. Não execute os arquivos de sbin diretamente como root. As rotinas originais de instalação e licenciamento não fazem parte do pacote.

Para abrir novamente, entre na pasta do projeto e repita o comando de visualização. Para experimentar uma atualização, escolha outra pasta de destino. Para retornar à instalação anterior, indique a pasta antiga ao visualizador. O instalador recusa sobrescrever uma pasta existente.

## PACOTE LOCAL E INTEGRIDADE

Na cópia completa do repositório, gere o arquivo de distribuição local e confira o seu SHA-256. O diretório de destino deve ser novo.

```bash
bash install.sh --empacotar "$HOME/ADMTurbo-lote"
(cd "$HOME/ADMTurbo-lote" && sha256sum -c SHA256SUMS)
```

A instalação abaixo usa esse pacote. O instalador confere os 66 arquivos contra o manifesto fixado na revisão, recusa nomes extras e não usa extração livre de ZIP. O arquivo compactado contém apenas os executáveis e bibliotecas selecionados. O instalador, os scripts e os catálogos devem acompanhar a revisão correspondente.

```bash
bash install.sh --instalar "$HOME/ADMTurbo-copia" --pacote "$HOME/ADMTurbo-lote/ADMTurbo2.0-linux-amd64.zip"
```

Gerar o pacote não cria uma Release pública e não altera o histórico do Git. A publicação depende da confirmação de procedência e dos direitos de distribuição.

## IDIOMA E TESTES

O visualizador aplica o negrito depois de calcular a largura das colunas. N/D indica que o contêiner não consegue consultar os serviços da VPS. A geração avulsa usa negrito ANSI por padrão. Para gerar só os catálogos, use uma das opções abaixo em uma cópia sem a pasta locale/pt_BR.

```bash
bash install.sh --idioma
```

```bash
bash install.sh --idioma --sem-negrito
```

O arquivo [pt_BR.json](pt_BR.json) associa cada texto original à tradução e aos módulos. Preserve os espaços e a grafia das chaves. O sistema usa o caminho interno /etc/ADMRufu2.0/locale no contêiner por compatibilidade. O visualizador também ajusta o título e o rótulo de idioma na saída do terminal.

Para validar a cópia completa, use uma conta comum com a localidade pt_BR.UTF-8 disponível.

```bash
bash install.sh --verificar
python3 -I -B testar_scripts.py
python3 -I -B testar_painel.py
```

O projeto contém executáveis da suíte ADMRufu2.0. A tradução preserva a autoria dos módulos originais. Faltam os fontes necessários para reconstruir todos os binários. Consulte a auditoria antes de considerar uma implantação em produção.
