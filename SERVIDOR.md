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
