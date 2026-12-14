# ADMTURBO 2.0.0

**ADMINISTRAÇÃO DA VPS EM PORTUGUÊS DO BRASIL**

[GitHub](https://github.com/PhoenixxZ2023/ADMTurbo2.0) · [Auditoria da suíte legada](AUDITORIA.md)

## INSTALAR OU ATUALIZAR O ADMINISTRADOR

Use uma conta root no Ubuntu 22.04 com Python 3.10 ou superior, pacote passwd, certificados CA, sha256sum e wget ou curl. Escolha um dos dois comandos. Cada bloco baixa um arquivo Python de uma revisão fixa, confere o SHA-256 e só então inicia a instalação. Não é preciso clonar os executáveis antigos.

### WGET

```bash
(
  set -eu
  arquivo=$(mktemp)
  trap 'rm -f -- "$arquivo"' EXIT
  wget -qO "$arquivo" "https://raw.githubusercontent.com/PhoenixxZ2023/ADMTurbo2.0/7ad30455acb67f25d770cdf6ae8015923f77dbf8/admturbo.py"
  printf '%s  %s\n' 'c2faa8c447519f5533d01f7ff0d8e891c93c6d1301cd61fd3b24feb68617f6a7' "$arquivo" | sha256sum -c -
  /usr/bin/python3 -I -B "$arquivo" --instalar
)
```

### CURL

```bash
(
  set -eu
  arquivo=$(mktemp)
  trap 'rm -f -- "$arquivo"' EXIT
  curl -fsSL -o "$arquivo" "https://raw.githubusercontent.com/PhoenixxZ2023/ADMTurbo2.0/7ad30455acb67f25d770cdf6ae8015923f77dbf8/admturbo.py"
  printf '%s  %s\n' 'c2faa8c447519f5533d01f7ff0d8e891c93c6d1301cd61fd3b24feb68617f6a7' "$arquivo" | sha256sum -c -
  /usr/bin/python3 -I -B "$arquivo" --instalar
)
```

### INSTALAÇÃO PELO ZIP ADMINISTRATIVO

Extraia o pacote do administrador, entre na pasta e confira os arquivos a partir de uma cópia confiável.

```bash
sha256sum -c SHA256SUMS && /usr/bin/python3 -I -B admturbo.py --instalar
```

Em uma cópia completa desta revisão do Git, o comando equivalente é `bash install.sh --servidor`.

## USAR O PAINEL

```bash
admturbo
```

Se o diretório de administração estiver fora do PATH, use `/usr/local/sbin/admturbo`. O comando `menu` de outros painéis é preservado. Este administrador independente usa Python e não carrega os executáveis antigos. O menu original continua disponível para visualização isolada no repositório.

| Opção | Operação |
|---|---|
| 01 | Criar, listar, renovar e excluir contas Linux gerenciadas. Alterar e bloquear a senha. |
| 02 | Consultar unidades systemd locais. Iniciar, parar e reiniciar Squid, Stunnel4 e Fail2ban quando já instalados. |
| 03 | Consultar CPU, RAM, disco e versão do kernel. |
| 04 | Consultar unidades locais da API e dos bots. |
| 05 | Conferir o comando instalado contra a cópia local e exibir seu SHA-256. |
| 06 | Restaurar a versão anterior quando disponível. |
| 07 | Remover o comando com confirmação. |
| 00 ou 08 | Sair do painel. |

**CONTAS REAIS DO LINUX** — Use nomes como `adm_joao`. A validade vai de 1 a 3650 dias e a data exibida é o primeiro dia sem acesso em UTC. Renovar conta os dias a partir de hoje. A senha é lida uma vez, sem eco. Contas com grupos adicionais, UID divergente ou identidade alterada são recusadas. A criação não fornece shell interativo, diretório pessoal ou configuração de SSH. Bloquear a senha não encerra sessões abertas ou revoga chaves. A lista indica o estado da senha e a expiração da conta. A política de cada serviço ainda pode impedir a conexão.

**SERVIÇOS** — O estado vem dos nomes de unidade definidos em admturbo.py. N/D significa que não foi possível consultar o systemd. AUSENTE indica que o nome consultado não foi encontrado. Um serviço ativo não comprova tráfego ou autenticação. Reiniciar ou parar uma unidade pode interromper acessos. O painel pede confirmação e não controla o SSH. A instalação não altera APT, firewall, PAM ou login e não instala servidores de protocolos.

## MANUTENÇÃO

- `admturbo --diagnostico` consulta o sistema e os serviços sem iniciar alterações.
- Para atualizar, use o comando da versão desejada. Repetir a mesma instalação não substitui a cópia anterior.
- `admturbo --restaurar` troca a versão instalada pela anterior. A operação não reverte mudanças em contas ou serviços.
- `admturbo --remover` pede confirmação. Preserva as contas Linux e a pasta `/var/lib/admturbo`, que contém identificadores e cópias das versões. Nenhuma senha é gravada nessa pasta.

A integridade local compara os arquivos com cópias no servidor. Para validar a origem, use o SHA-256 de uma referência independente e confiável. O pacote administrativo não redistribui os binários legados.

## INSTALAÇÃO ISOLADA

Use um computador ou uma VPS descartável com Ubuntu 22.04 AMD64, Git, Bash, Python 3.10 ou posterior e Docker disponível. Escolha um diretório de usuário. Não execute o arquivo ELF chamado install. Para obter a revisão, use a branch indicada abaixo.

```bash
git clone --depth 1 --branch main https://github.com/PhoenixxZ2023/ADMTurbo2.0.git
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
