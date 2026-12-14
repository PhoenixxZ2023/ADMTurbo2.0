# ADMTURBO 2.1.1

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
  wget -qO "$arquivo" "https://raw.githubusercontent.com/PhoenixxZ2023/ADMTurbo2.0/ede713fb103d8f653baea91eef320737964c3c17/admturbo.py"
  printf '%s  %s\n' 'd1b898e1cb23ebfe6f5928c4ae68b56fb94a6913fdd338541eb256feb0e0a388' "$arquivo" | sha256sum -c -
  /usr/bin/python3 -I -B "$arquivo" --instalar
)
```

### CURL

```bash
(
  set -eu
  arquivo=$(mktemp)
  trap 'rm -f -- "$arquivo"' EXIT
  curl -fsSL -o "$arquivo" "https://raw.githubusercontent.com/PhoenixxZ2023/ADMTurbo2.0/ede713fb103d8f653baea91eef320737964c3c17/admturbo.py"
  printf '%s  %s\n' 'd1b898e1cb23ebfe6f5928c4ae68b56fb94a6913fdd338541eb256feb0e0a388' "$arquivo" | sha256sum -c -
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
| 02 | Conexões e protocolos. Selecione um dos 19 módulos e, quando houver, a porta ou o perfil. |
| 03 | Ferramentas extras. Consultar CPU, RAM, disco e kernel ou gerenciar o Fail2ban instalado. |
| 04 | Consultar unidades locais da API e dos bots. |
| 05 | Conferir o comando instalado contra a cópia local e exibir seu SHA-256. |
| 06 | Restaurar a versão anterior quando disponível. |
| 07 | Remover o comando com confirmação. |
| 00 ou 08 | Sair do painel. |

**CONTAS REAIS DO LINUX** — Use nomes como `adm_joao`. A validade vai de 1 a 3650 dias e a data exibida é o primeiro dia sem acesso em UTC. Renovar conta os dias a partir de hoje. A senha é lida uma vez, sem eco. Contas com grupos adicionais, UID divergente ou identidade alterada são recusadas. A criação não fornece shell interativo, diretório pessoal ou configuração de SSH. Bloquear a senha não encerra sessões abertas ou revoga chaves. A lista indica o estado da senha e a expiração da conta. A política de cada serviço ainda pode impedir a conexão.

## CONEXÕES E PROTOCOLOS

A opção **02** usa a numeração do menu original. Execute `admturbo --modulos` para consultar todos os itens sem fazer alterações. O painel procura serviços instalados do systemd, incluindo instâncias em execução, unidades desativadas e perfis locais. O administrador não importa configurações da suíte anterior.

### INSTALAR UM MÓDULO

Na opção **02**, escolha um módulo ausente. Também é possível selecionar diretamente pelo número. Por exemplo, para instalar o BadVPN, use o comando abaixo.

```bash
admturbo --instalar-modulo 09
```

**S confirma. Enter cancela a confirmação.** Nos campos de porta, Enter aceita o valor entre colchetes.

| Instalação | Módulos | Comportamento |
|---|---|---|
| Ubuntu via APT | 01 OpenSSH, 02 Dropbear, 04 Stunnel, 10 Squid, 11 OpenVPN e 17 ferramentas WireGuard | Exibe o plano e recusa remoções ou atualizações previstas. Use índices atualizados. Pacotes instalados são preservados. |
| Serviço local | 05 SlowDNS UDP 15353, 09 BadVPN TCP 7300, 18 HCR TCP 18080 e 19 BHTTP TCP 18081 | Usa a [publicação do TurboScript](https://github.com/PhoenixxZ2023/turboscript/releases/tag/binarios-v1) com SHA-256 fixado. HCR requer AMD64. Os demais aceitam AMD64 e ARM64. |
| Serviço preexistente | 03, 06, 07, 08, 12, 13, 14, 15 e 16 | O administrador reconhece e controla unidades compatíveis instaladas separadamente. Não inclui instalação nativa desses nove módulos. |

**ANTES DE CONFIRMAR O APT** — Os pacotes podem abrir portas, iniciar serviços e habilitar a inicialização automática conforme a política do Ubuntu. Confira o console de recuperação e os conflitos de porta, especialmente entre Dropbear e OpenSSH. A instalação de um pacote não gera perfis OpenVPN ou WireGuard, certificados Stunnel ou regras de firewall.

**SERVIÇOS LOCAIS** — Os quatro serviços usam somente 127.0.0.1. Abra a opção 02 novamente e escolha INICIAR. Não há exposição pública nem início automático no boot por essas unidades. Informe a porta SSH correta para SlowDNS, HCR e BHTTP. Para SlowDNS, informe também um domínio sob seu controle. A chave privada permanece em /var/lib/admturbo/slowdns.key. Consulte somente a pública com `admturbo --chave-publica-dns`. Requer OpenSSL e systemd com LoadCredential. O painel preserva arquivos existentes em /usr/local/lib/admturbo e /etc/systemd/system.

### UNIDADES RECONHECIDAS

| Nº | Módulo | Nomes consultados antes de .service |
|---|---|---|
| 01 | AJUSTES SSH | `ssh`, `sshd` |
| 02 | DROPBEAR | `dropbear` |
| 03 | SOCKS PYTHON | `socksPY`, `sockspy`, `python.PORTA` |
| 04 | STUNNEL (SSL) | `stunnel4`, `stunnel`, `stunnel@PERFIL` |
| 05 | SLOWDNS | `slowdns` |
| 06 | WS-EPRO | `ws-epro` |
| 07 | UDP-CUSTOM | `udp-custom` |
| 08 | UDP-HYSTERIA | `udp-hysteria` |
| 09 | BADVPN-UDPGW | `badvpn-udpgw`, `badvpn-udpgw.PORTA` |
| 10 | SQUID | `squid` |
| 11 | OPENVPN | `openvpn@server`, `openvpn-server@server`, `openvpn@PERFIL`, `openvpn-server@PERFIL`, `openvpn-client@PERFIL` |
| 12 | CHECKUSER ONLINE | `checkuser` |
| 13 | ATOKEN E HASH | `aToken`, `atoken` |
| 14 | FILEBROWSER | `filebrowser` |
| 15 | V2RAY / XRAY | `v2ray`, `xray`, `v2ray@PERFIL`, `xray@PERFIL` |
| 16 | SSHGO | `sshGo`, `sshGO`, `sshgo` |
| 17 | WIREGUARD | `wg-quick@wg0`, `wg-quick@PERFIL` |
| 18 | HCR CUSTOM | `hcr`, `hcr-server` |
| 19 | BHTTP TUNNEL | `btun`, `bilola-server`, `bhttp` |

**SSH** — A opção 01 permite consultar a configuração global com sshd -T, validar a sintaxe com sshd -t e recarregar o serviço ativo após uma nova validação. Não permite parar ou reiniciar o SSH. Uma configuração válida ainda pode impedir futuros logins. Mantenha uma sessão de recuperação antes de confirmar.

**OUTROS MÓDULOS** — Em unidades compatíveis, escolha detalhes, iniciar, parar ou reiniciar. Ações que alteram o serviço exigem confirmação com S. Enter cancela. Confira a unidade antes de confirmar, especialmente se o acesso remoto depender dela. O controle de uma unidade já instalada preserva a inicialização automática.

Na opção 15, V2Ray e Xray podem ter perfis independentes. A opção 19 só aceita controlar btun.service se o executável declarado for bilola-server. O BTUN com PAM de outros projetos é diferente. Um nome de unidade compatível não comprova a origem do software.

**ESTADO** — N/D indica que a consulta ao systemd falhou ou está indisponível. AUSENTE indica que nenhuma unidade compatível foi detectada. O estado ativo não valida tráfego, credenciais ou acesso externo. A instalação do comando admturbo é independente dos instaladores opcionais.

## MANUTENÇÃO

- `admturbo --diagnostico` consulta o sistema e os serviços sem iniciar alterações.
- Para atualizar, use o comando da versão desejada. Repetir a mesma instalação não substitui a cópia anterior.
- `admturbo --restaurar` troca a versão instalada pela anterior. A operação não reverte mudanças em contas ou serviços.
- `admturbo --remover` pede confirmação. Preserva os módulos, as contas Linux e a pasta `/var/lib/admturbo`, que contém identificadores e cópias das versões. Nenhuma senha é gravada nessa pasta.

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

Os [66 arquivos publicados](https://github.com/PhoenixxZ2023/ADMTurbo2.0/releases/tag/adm-legado-amd64-v1) incluem um manifesto interno separado e o SHA-256 do ZIP. Para instalar em outra pasta com o download verificado, execute no diretório do projeto ou no kit leve.

```bash
bash install.sh --instalar "$HOME/ADMTurbo-publicado" --baixar
bash visualizar.sh "$HOME/ADMTurbo-publicado"
```

Os executáveis originais permanecem no histórico do Git. A Release dispensa o clone completo para quem usa o kit leve.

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
