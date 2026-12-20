# ADMTURBO 2.1.3

**ADMINISTRAÇÃO DA VPS EM PORTUGUÊS DO BRASIL**

[GitHub](https://github.com/PhoenixxZ2023/ADMTurbo2.0) · [Auditoria da suíte legada](AUDITORIA.md)

## INSTALAR OU ATUALIZAR O ADMINISTRADOR

### INSTALAÇÃO RÁPIDA

**Entre como root no Ubuntu 22.04 e escolha um comando.** Use uma pasta de confiança. O download substitui qualquer arquivo chamado `admturbo.sh` nessa pasta.

**WGET**

```bash
wget -O admturbo.sh https://raw.githubusercontent.com/PhoenixxZ2023/ADMTurbo2.0/main/admturbo.sh && bash admturbo.sh
```

**CURL**

```bash
curl -fsSL https://raw.githubusercontent.com/PhoenixxZ2023/ADMTurbo2.0/main/admturbo.sh -o admturbo.sh && bash admturbo.sh
```

Depois, digite **`admturbo`**. O instalador rápido vem da branch `main` e confere o SHA-256 do programa Python antes de executá-lo. Os serviços opcionais ficam no menu **02**.

### INSTALAÇÃO COM VERSÃO FIXA E SHA-256

Use os comandos abaixo para instalar diretamente a versão **2.1.3**. Todas as opções exigem Python 3.10 ou superior, pacote passwd, certificados CA, sha256sum e wget ou curl.

### WGET

```bash
(
  set -eu
  arquivo=$(mktemp)
  trap 'rm -f -- "$arquivo"' EXIT
  wget -qO "$arquivo" "https://raw.githubusercontent.com/PhoenixxZ2023/ADMTurbo2.0/abf1f229e02752d1ac968fcf304588fb7016b213/admturbo.py"
  printf '%s  %s\n' 'd2dbc09d826fc909879245e0130a4276184b4c65ddb4d31dbf58b7a43a0f882c' "$arquivo" | sha256sum -c -
  /usr/bin/python3 -I -B "$arquivo" --instalar
)
```

### CURL

```bash
(
  set -eu
  arquivo=$(mktemp)
  trap 'rm -f -- "$arquivo"' EXIT
  curl -fsSL -o "$arquivo" "https://raw.githubusercontent.com/PhoenixxZ2023/ADMTurbo2.0/abf1f229e02752d1ac968fcf304588fb7016b213/admturbo.py"
  printf '%s  %s\n' 'd2dbc09d826fc909879245e0130a4276184b4c65ddb4d31dbf58b7a43a0f882c' "$arquivo" | sha256sum -c -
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
| 02 | Conexões e protocolos. Selecione um dos 20 módulos e, quando houver, a porta ou o perfil. |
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
| Serviço local | 05 SlowDNS UDP 15353, 09 BadVPN TCP 7300, 18 HCR TCP 18080 e 19 BHTTP TCP 18081 | HCR usa [TurboGH compat1](https://github.com/PhoenixxZ2023/TurboGH/releases/tag/turbogh-9). Os demais usam a [publicação do TurboScript](https://github.com/PhoenixxZ2023/turboscript/releases/tag/binarios-v1) com SHA-256 fixado. Todos aceitam AMD64 e ARM64. |
| Serviço local | 03 SOCKS Python, 07 UDP Custom, 08 Hysteria 2, 12 CheckUser e 15 V2Ray e Xray | UDP Custom requer AMD64. Os demais aceitam AMD64 e ARM64. |
| Serviço local | 20 SSH_XHTTP TLS, TCP 8443 | Baixa o executável BHTTP do TurboGH 12 com SHA-256 fixado em AMD64 e ARM64; ativa apenas o transporte XHTTP para o OpenSSH local. |
| Serviço preexistente | 06 WS-EPRO, 13 AToken, 14 FileBrowser e 16 SSHGo | O administrador reconhece e controla unidades compatíveis instaladas separadamente. Não inclui instalação nativa desses quatro módulos. |

**ANTES DE CONFIRMAR O APT** — Os pacotes podem abrir portas, iniciar serviços e habilitar a inicialização automática conforme a política do Ubuntu. Confira o console de recuperação e os conflitos de porta, especialmente entre Dropbear e OpenSSH. A instalação de um pacote não gera perfis OpenVPN ou WireGuard, certificados Stunnel ou regras de firewall.

**ATUALIZAR HCR** • Após atualizar o administrador, entre em **02 → 18**, selecione hcr-server se necessário e pare com **04**. Isso interrompe sessões. Volte e escolha **05** para trocar o antigo HCR local do ADMTurbo em AMD64. Inicie com **02**. As portas são mantidas. O serviço local usa transporte sem TLS.

**SERVIÇOS LOCAIS** — As unidades locais usam somente 127.0.0.1. Abra a opção 02 novamente e escolha INICIAR. Não há exposição pública nem início automático no boot por essas unidades. Informe a porta SSH correta para SlowDNS, HCR e BHTTP. Para SlowDNS, informe também um domínio sob seu controle. A chave privada permanece em /var/lib/admturbo/slowdns.key. Consulte somente a pública com `admturbo --chave-publica-dns`. Requer OpenSSL e systemd com LoadCredential. O painel preserva arquivos existentes em /usr/local/lib/admturbo e /etc/systemd/system.

### SERVIÇOS DA VERSÃO 2.1.3

**Todos usam 127.0.0.1.** Instale apenas os que deseja e inicie cada um pela opção 02. As portas abaixo são sugestões editáveis. Clientes externos não conseguem acessar essas portas diretamente.

| Opção | Instalar pelo terminal | Porta | Função |
|---|---|---|---|
| 03 | `admturbo --instalar-modulo 03` | TCP 1080 | SOCKS5 e HTTP CONNECT para localhost ou 127.0.0.1 na porta SSH informada. |
| 07 | `admturbo --instalar-modulo 07` | UDP 36712 | UDP Custom extraído da publicação AMD64 verificada. Sem redirecionamento de portas ou alteração de iptables. |
| 08 | `admturbo --instalar-modulo 08` | UDP 14443 | Hysteria 2 com senha aleatória e certificado TLS local válido por 365 dias. Requer OpenSSL. |
| 12 | `admturbo --instalar-modulo 12` | TCP 18790 | CheckUser com API local autenticada. |
| 15 | `admturbo --instalar-modulo v2ray` | TCP 11080 | VMess sobre TCP com UUID próprio. |
| 15 | `admturbo --instalar-modulo xray` | TCP 11081 | VLESS sobre TCP com UUID próprio. |

Na opção 15, caso já exista um núcleo, use a opção de instalação do outro. Cada um tem sua própria unidade. Para V2Ray, Xray e Hysteria 2, os downloads vêm das publicações oficiais com versões fixas e verificação SHA-256. Não exponha diretamente os perfis TCP sem TLS.

O administrador grava configurações privadas em `/var/lib/admturbo/NOME/config`. Use o nome da unidade, como `xray`, `v2ray`, `udp-hysteria`, `udp-custom` ou `checkuser`. Proteja esses arquivos. No Hysteria, use o arquivo público `cert` como autoridade de confiança local e preserve o arquivo privado `key`. Reinicie o serviço após alterações de configuração.

**CHECKUSER** — Consulte `GET /checkuser/adm_joao` com o cabeçalho `Authorization: Bearer TOKEN`. Como root, o exemplo a seguir passa o token pela entrada padrão do curl.

```bash
printf 'Authorization: Bearer %s\n' "$(cat /var/lib/admturbo/checkuser/config)" | curl -fsS -H @- http://127.0.0.1:18790/checkuser/adm_joao
```

A resposta traz usuário, estado, validade em UTC e uma estimativa de processos SSH. Um processo não equivale necessariamente a uma conexão. A consulta aceita somente contas gerenciadas pelo painel. Para atualizar o índice após alterações externas, use `admturbo --sincronizar-checkuser`. A API retorna 401 para token inválido e 404 para conta ausente. A compatibilidade com clientes que esperam outros formatos de CheckUser ainda precisa ser conferida.

### SSH_XHTTP (TLS) • OPÇÃO 20

Disponível no código da série 2.1.4; o instalador fixado da 2.1.3 não inclui a opção 20.

Em **02 → 20**, ou com `sudo admturbo --instalar-modulo 20`, informe a porta local (padrão 8443) e a porta do OpenSSH na VPS (padrão 22). Após instalar, volte à opção 20 para iniciar o serviço. O módulo não cria contas, não altera o OpenSSH nem abre o firewall. A autenticação e as permissões continuam sob a política do OpenSSH. O módulo 19 (BHTTP) e a opção 15 (V2Ray/Xray) são independentes.

A unidade escuta somente em `127.0.0.1`. O certificado de laboratório vale para `localhost` e `127.0.0.1`. Em testes, use o certificado público em `/var/lib/admturbo/admturbo-ssh-xhttp/cert` como autoridade confiável e mantenha a chave privada no servidor. Para acesso externo é necessário configurar separadamente uma entrada HTTPS compatível com XHTTP e certificado válido para o domínio; não desative a verificação de TLS.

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
| 20 | SSH_XHTTP (TLS) | `admturbo-ssh-xhttp` |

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
