# ADMTURBO 2.0 • AUDITORIA ESTÁTICA

**14 DE DEZEMBRO DE 2026** · [Base analisada](https://github.com/PhoenixxZ2023/ADMTurbo2.0/tree/73342cdd6954e3b31c91901ee501dcd437b253f8)

**PARECER • NÃO LIBERAR A INSTALAÇÃO EM PRODUÇÃO.** A principal pendência é o instalador compilado. Um hash identifica os bytes recebidos, mas não comprova a procedência nem a segurança do programa.

## ESCOPO

Foram inventariados os 153 arquivos rastreados na base. A revisão cobriu scripts de shell e Python, configuração, serviços, catálogos, listas APT, cabeçalhos ELF, dependências e textos visíveis nos executáveis. Os 68 ELF ocupam 227.555.664 bytes e correspondem a 66 hashes distintos. Todos são x86-64. O repositório não inclui o código-fonte completo desses executáveis. Não houve execução de binários do projeto, acesso à VPS, captura de credenciais ou alteração de servidores.

Os números de linha e caminhos abaixo referem-se à versão original. Textos embutidos em um binário são indícios. A simples presença de um comando não comprova sua execução.

## RESULTADOS E TRATAMENTO

| Prioridade | Evidência | Efeito e ação |
|---|---|---|
| Crítica | `install.sh` 86–114 | Remove arquivos anteriores, baixa de uma conta externa sem versão fixa ou hash, executa como root e tolera falhas em novos downloads. A revisão substitui esse caminho por verificação e geração de idioma sem instalar serviços. |
| Alta | `install` | Há referências à substituição de sources.list, remoção de listas APT, configuração SSH e origens externas. O fluxo interno não foi confirmado. Manter isolado até reconstrução com fontes verificáveis. |
| Alta | `install.sh` 8–71 | Ativa persistência de root, inclui PPA de testes e tenta instalar um pacote de depuração no Debian. O uso de set -e também pode interromper o fluxo antes da recuperação. Removido do caminho de revisão. |
| Alta | `isRoot` 25–51 e `bashrc` | O login alterava o remoto Git e iniciava serviços e atualizações. A revisão separa a checagem de identidade, suspende os atalhos de atualização e remoção e retira a ativação automática de serviços nesses arquivos. Não modifica instalações existentes. |
| Alta | `bin/btun` e `bin/hcr` | A variável sev estava incorreta em btun. Havia exclusão recursiva e sobrescrita sem confirmar a origem do serviço. Foram adicionadas checagens de portas, integridade do binário, conflitos e propriedade por marcador. Reinstalação sobre serviços antigos é recusada. |
| Alta | Unidades geradas pelos dois comandos | A configuração original ainda usa root e escuta em todas as interfaces. O HCR indica transporte plain. Não ativar até revisar privilégios, proteção do transporte e exposição. Os testes usam simulações. |
| Alta | `apiAccess/setup.sh`, `apiAccess/autoLic` e unidades | Há tarefa periódica, execução como root, consulta externa de IP inclusive por HTTP, segredo fixo no código e erros ignorados. A revisão não inicia esse conjunto. A lógica de licenciamento permanece original. Exigir revisão do fornecedor e do fluxo de autenticação antes de habilitar. |
| Alta | [Inventário ELF](inventario.tsv) | Sete arquivos incluem caminhos relativos de bibliotecas, inclusive o menu e os módulos HCR e BHTTP. A resolução pode depender da pasta de execução. Reconstruir com caminhos confiáveis e conferir permissões de diretórios. |
| Média | `sshGo/config.json` | O arquivo aponta para :4433 com TLS desativado. O serviço de estatísticas aponta para loopback. Confirmar a configuração efetiva e restringir o acesso antes da ativação. |
| Média | `bashrc` e árvore Git | Há carregamento de um banner como código e aliases para arquivos sem bit de execução no Git. Não importar esse arquivo no shell de root. Definir permissões específicas apenas após validar o pacote. |
| Média | `lang.ini`, `slib/libidioma.so` e `sbin/menu` | Há referências a espanhol e inglês. Foram adicionados dados de tradução pt-BR. A seleção pelo painel, a largura das colunas e o comportamento das telas que não passam pelo gettext continuam pendentes. |

## VALIDAÇÃO E LIMITES

- A leitura com Python e GNU gettext cobriu todas as 750 entradas dos 26 catálogos originais. O pacote final possui 1.819 associações em 40 módulos, com 794 textos distintos. As entradas extras foram associadas por textos presentes nos arquivos compilados. Isso não prova que o programa usa gettext para cada uma delas.
- O formato padrão usa negrito ANSI. Há uma opção sem formatação para terminais que exibam os códigos ou contem os bytes de controle como largura.
- O teste de scripts verifica sintaxe, ajuda, argumentos inválidos, preservação de serviços de terceiros e operações simuladas de criação e remoção em diretórios temporários. Nenhuma unidade real foi iniciada.
- O comando chamado btun neste projeto usa o executável bilola-server para BHTTP. Resultados do BTUN com PAM em outros repositórios não se aplicam.
- Não foi feita publicação de binários. Antes de gerar uma release, confirmar autorização de distribuição, obter fontes e versões, reconstruir, conferir os artefatos e testar atualização e restauração em VM descartável. Nenhuma chave privada deve acompanhar a publicação.

## PRÓXIMA VALIDAÇÃO

Conferir primeiro a origem dos executáveis e suas licenças. Em ambiente descartável, validar menu e seletor de idioma pelo terminal, medir alterações de arquivos e serviços e verificar a recuperação do acesso SSH. Só então testar módulos individualmente e planejar a migração de instalações existentes.

## ADENDO • INSTALAÇÃO ISOLADA

A revisão posterior acrescenta a montagem em pasta nova e um visualizador Docker isolado. O instalador confere o próprio manifesto contra uma referência SHA-256 e os 66 binários selecionados contra o manifesto. O executável install e apiAccess/apiAccess ficam fora do pacote, assim como a ativação automática de serviços e o mecanismo de licenciamento. A procedência dos ELF permanece uma pendência. Os hashes não substituem uma assinatura do fornecedor.

O teste inicial no [Ubuntu 22.04](https://github.com/PhoenixxZ2023/ADMTurbo2.0/actions/runs/49335042049) confirmou o menu original em português. Alguns textos fixos permaneceram na primeira tela. O visualizador trata o título e o rótulo de idioma durante a apresentação. Os contadores não têm dados reais na sessão descartável. A validação visual não cobre todos os módulos nem permite concluir que as funções administrativas sejam seguras em produção.

No [teste de navegação](https://github.com/PhoenixxZ2023/ADMTurbo2.0/actions/runs/49337414718) o menu original abriu a opção 2, apresentou os 19 itens, voltou com 0 e encerrou com 8. Antes do ajuste, o submenu encerrava com std::length_error. A instalação usa catálogos sem códigos ANSI, o rótulo curto AJUSTES e o visualizador aplica negrito depois da montagem das colunas. Não há confirmação de funcionamento dos serviços nesta sessão.

## ADMINISTRADOR 2.0.0

O novo `admturbo.py` é um programa independente e aberto. A instalação administrativa grava somente o comando em /usr/local/sbin/admturbo e seu estado em /var/lib/admturbo. Não executa o arquivo install, a API legada ou os binários ELF. O parecer anterior sobre a suíte compilada continua válido. Os testes de instalação do administrador não certificam a suíte antiga.

O administrador cria contas Linux sem shell, com grupo privado, validade em UTC e registro de UID. A troca de senha usa a entrada padrão do chpasswd. As operações de serviço aceitam uma lista fixa de unidades e de ações. A restauração local verifica o hash do programa salvo. O painel recusa substituir um comando diferente e preserva contas durante a remoção.

[Execução de referência](https://github.com/PhoenixxZ2023/ADMTurbo2.0/actions/runs/49363957328) em contêineres descartáveis Ubuntu 22.04 AMD64 e ARM64. Foram testadas a criação de contas, bloqueio, renovação, identidade divergente, instalação repetida, restauração e rejeição de cópia alterada. A integração com systemd usou uma unidade temporária sem rede que executava sleep. Os protocolos de rede, a permanência de sessões e o acesso pelo aplicativo Android não foram testados nessa etapa.

## ADMINISTRADOR 2.1.0 • INTEGRAÇÃO DOS 19 MÓDULOS

A numeração original de 01 a 19 passa a selecionar serviços compatíveis do systemd na VPS. As instâncias são descobertas sem executar os gerenciadores legados. Foram acrescentados filtros para perfis e portas, bloqueio de aliases que apontam para outro módulo, conferência do executável de btun.service e recarga do SSH condicionada à validação prévia. O administrador não reconfigura o SSH ou o firewall automaticamente. O estado de uma unidade não demonstra funcionamento do protocolo.

A seleção, o cancelamento e as ações são testados com respostas simuladas do systemd. O teste de integração usa unidades temporárias sem rede e não inicia os servidores reais de protocolos. A instalação de serviços ausentes, a validação do tráfego e a segurança dos pacotes de terceiros continuam fora do pacote administrativo.

## ADMINISTRADOR 2.1.1 • INSTALAÇÕES OPCIONAIS

A [distribuição autorizada do acervo](https://github.com/PhoenixxZ2023/ADMTurbo2.0/releases/tag/adm-legado-amd64-v1) contém 66 arquivos. O instalador compilado e a API de licenciamento estão excluídos. O download confere o hash do ZIP e o de cada item. Isso não substitui uma auditoria do código-fonte ausente.

O administrador oferece seis pacotes do Ubuntu mediante confirmação do plano do APT. A política local pode ativar serviços e abrir portas. Quatro unidades adicionais usam binários do TurboScript com hash fixo, usuário dinâmico, limites de recursos, endereço local e início manual. A chave privada do SlowDNS é entregue pelo systemd. A remoção do comando preserva as unidades e os pacotes. Os nove módulos restantes requerem unidades externas. Os testes de escuta local não cobrem uma sessão Android, autenticação completa ou desempenho em rede externa.

## ADMINISTRADOR 2.1.2 • SERVIÇOS LOCAIS

SOCKS Python limita o destino à porta SSH selecionada em loopback. CheckUser exige token, consulta apenas registros gerenciados e usa uma cópia de metadados para evitar acesso ao shadow. A contagem de processos é aproximada. A sincronização com alterações feitas fora do administrador é manual.

As versões fixadas são V2Ray v5.53.0, Xray v26.11.9 e Hysteria v2.14.0. Os arquivos de distribuição são verificados por SHA-256 e somente o programa selecionado é instalado. Os perfis VMess e VLESS locais usam TCP sem TLS. O certificado do Hysteria é local e exige renovação antes de completar um ano.

O UDP Custom usa o executável AMD64 incorporado ao gerenciador legado, com verificação do ZIP e do conteúdo extraído. O serviço roda sob usuário dinâmico, restrito ao endereço local. O instalador não executa o gerenciador antigo, não acessa o shadow para este protocolo e não configura NAT. O código-fonte desse executável não foi disponibilizado. A escuta não comprova autenticação nem compatibilidade com aplicativos externos. Evite expor esse serviço.

As credenciais das unidades ficam em diretórios privados do administrador. Os instaladores não substituem arquivos ou serviços existentes. Remover o comando administrativo preserva serviços, configurações e credenciais. A restauração do comando não desfaz as instalações opcionais.
