# DiscordStreamTunnel

Integração para encaminhar o controle e a mídia das sessões de compartilhamento
de tela do Discord por um túnel Proton WireGuard em userspace. Por padrão, o
Gateway principal, a voz, mensagens e presença continuam pela conexão normal.

O addon deve se limitar ao tunelamento em segundo plano. Os atalhos devem
preservar o ícone original do Discord e qualquer ícone personalizado pelo
usuário. Mudanças de aparência ou de outras funcionalidades do Discord
exigem aviso prévio ao usuário.

## Instalar

Baixe os pacotes em [Releases](https://github.com/Yuri-Shark/DiscordStreamTunnel/releases/latest).
**Migração para 1.4.0:** a chave de assinatura anterior foi perdida. Quem usa
1.2.4 ou uma versão anterior precisa baixar o pacote novo **uma vez**, fechar
o Discord e clicar em **Reparar** no novo instalador. Isso atualiza o código
e a chave pública sem pedir novamente o `.conf`. Depois, as atualizações
assinadas voltam a funcionar automaticamente. O instalador antigo não pode
autenticar esta troca de chave e não mostrará o aviso da versão nova.
O [guia de primeira instalação em HTML](LEIA-ME-PRIMEIRO.html) pode ser aberto
offline no navegador. Ele acompanha os pacotes Windows/Linux e também é gerado
como arquivo separado para anexar à release.
É necessário Discord desktop nativo com Vencord e um `.conf` WireGuard
da **própria conta Proton**. O portal permite gerar configurações no plano gratuito:
[instruções oficiais](https://protonvpn.com/support/wireguard-configurations).

**Windows 10 e Windows 11 x64:** extraia o ZIP inteiro, encerre o Discord, execute
`DiscordStreamTunnel.exe`, escolha ou arraste seu `.conf` para a janela e clique em **Instalar / reaplicar**.
O programa inclui Python. Depois abra o Discord pelo atalho normal.

O mesmo pacote atende os dois sistemas. Para Windows 10, use o sistema
atualizado (preferencialmente 22H2), Discord desktop x64 e Vencord atuais.
O runtime incluído é compatível com Windows 10; não é necessário instalar
Python ou habilitar modo de compatibilidade. A validação de chamadas reais
no PC Windows 10 afetado ainda está pendente; os testes automatizados e o
build local não comprovam estabilidade idêntica em todos os computadores.

O instalador tem tema escuro, ícone próprio e botões **Instalar / reaplicar**,
**Reparar**, **Verificar** e **Desinstalar**. Reparar restaura o carregador
existente sem pedir novamente o `.conf`.

![Interface do instalador](https://raw.githubusercontent.com/Yuri-Shark/DiscordStreamTunnel/main/assets/installer-preview.png)

**Linux:** use Discord nativo (`pacman`, `.deb`, pacote da distribuição) e Vencord.
É necessário Python 3.10 ou superior; as bibliotecas já estão incluídas.
Flatpak e Snap não são cobertos.

```sh
tar -xzf DiscordStreamTunnel-1.5.12-linux.tar.gz
cd DiscordStreamTunnel-1.5.12-linux
sh instalar.sh
```

No CachyOS/Arch, se faltar Python: `sudo pacman -S --needed python ca-certificates`.
No Ubuntu: `sudo apt install python3 ca-certificates`. Execute a integração
com seu usuário normal. Instale Vencord pelas [instruções oficiais](https://vencord.dev/download/).

No Linux, a interface gráfica é opcional: instale `python3-tk` (Ubuntu) ou
`tk` (CachyOS/Arch) e execute `python3 source/app.py --gui` dentro da pasta
extraída. A instalação por terminal continua funcionando sem Tk.

## O que mudou na 1.5.12

- Corrige envio e recepção fora do túnel em servidores de mídia como
  `snam.discord.media` e `enam.discord.media`, que usam um identificador
  numérico no caminho da conexão (`/<identificador>/`). Antes, o addon
  aceitava somente `/`, deixando essas sessões na conexão direta.
- Atualiza a validação no Discord e no auxiliar. Mantém as restrições de
  domínio, portas, versões, origem e autorização local, e preserva a URI
  original na conexão TLS. A voz e o Gateway continuam diretos.

A atualização automática é assinada com a chave existente e preserva o
WireGuard e as preferências. Feche e abra completamente o Discord para buscar
a atualização; use **Reiniciar e aplicar** no aviso para carregá-la. Na
atualização manual, extraia o pacote **1.5.12**, feche o Discord e clique em
**Reparar** no instalador novo. **Atualize transmissor e espectadores.**

No teste local, o envio e a recepção passaram pelo túnel após a correção,
mas o erro 2012 persistiu com o outro participante ainda sem atualização:
chegou áudio, sem pacotes de vídeo. A troca de região para USE também manteve
o formato numérico. Todos os relatos informados vieram de usuários do addon.
Ainda é necessário validar uma transmissão com os dois lados atualizados;
esta versão corrige uma incompatibilidade comprovada e não confirma, por si
só, a resolução de todo erro 2012. Veja [o diagnóstico](docs/ANALISE-CONEXAO.md).

## O que mudou na 1.5.11

- Corrige telas pretas com “transmissão desconectada” quando o DNS do perfil
  Proton deixa de responder, embora o WireGuard ainda transporte dados.
  O controle das telas agora resolve o servidor dentro do túnel, com espera
  limitada e alternativas Cloudflare (`1.1.1.1`) e Quad9 (`9.9.9.9`) somente
  se a consulta ao DNS configurado falhar. As alternativas também passam
  pelo WireGuard; o DNS do sistema e a conexão direta não são usados.
- Mantém o endereço original do Discord na verificação do certificado TLS,
  SNI e Host, conectando o socket SOCKS ao endereço numérico resolvido.
  A consulta e a conexão compartilham o limite total de abertura de 15 segundos.
- A verificação de saúde usa as mesmas alternativas. Uma falha isolada do DNS
  Proton não reinicia repetidamente um túnel que continua funcionando.
  **Verificar** inclui `dnsQueries`, `dnsFailures` e `dnsFallbacks`, sem registrar
  consultas, respostas ou credenciais.

Na investigação de 06/12/2026, o DNS configurado não respondeu, enquanto duas
alternativas responderam pelo mesmo WireGuard. Com a correção, dois servidores
reais de transmissão completaram TLS e enviaram HELLO (opcode 8). Esse teste
não enviou Identify nem mídia e não equivale à validação de uma chamada completa.

A atualização assinada preserva o `.conf` e as preferências existentes. Use
**Reiniciar e aplicar** no aviso ou feche e abra completamente o Discord para
carregar a nova versão. Para instalação manual, use o pacote **1.5.11** e
**Reparar**. Se todos os resolvedores ou o próprio túnel falharem, a transmissão
continua indisponível; a integração não troca para a conexão direta.

## O que mudou na 1.5.10

- O monitor aguarda a negociação de criptografia DAVE antes de recuperar um
  timeout de primeiro quadro. Isso evita interromper a própria negociação.
  A espera é limitada a 60 segundos, com mais cinco segundos para o primeiro
  quadro após a confirmação; os limites de tentativas continuam ativos.
- Timeouts atrasados de um vídeo anterior são ignorados ao trocar de
  transmissão. Consultas de estatísticas do controle anterior também não
  reiniciam a conexão sucessora.
- A recuperação aguarda a negociação RTC e a retomada nativa do WebSocket.
  Intervalos superiores a 15 segundos entre amostras reiniciam a observação,
  evitando interpretar suspensão ou atraso do monitor como falha contínua.
- Fechamentos WebSocket definitivos liberam a ponte UDP antes de aceitar um
  sucessor. Falhas de controle que permitem retomada preservam a ponte.
- O diagnóstico inclui estado de negociação e contadores de espera e
  liberação de pontes, sem registrar o autenticador do grupo DAVE.

As instalações com a chave atual, usada desde a 1.4.0, verificam e baixam a
atualização assinada ao abrir o Discord. O aviso **Reiniciar e aplicar** permite
ativá-la; também é possível fechar e abrir completamente o Discord depois.
As configurações Proton e as preferências dos plugins são preservadas.
Versões 1.2.4 e anteriores ainda precisam da migração manual descrita acima.

Os testes automatizados cobrem as falhas locais corrigidas. Durante o teste
real, a troca de transmissões voltou a funcionar, mas uma transmissão voltou
a parar também para outros espectadores e retornou após reinício pelo
transmissor. O envio e o caminho de distribuição dessa ocorrência ainda
precisam de diagnóstico; esta versão não garante eliminar todas as quedas.

## O que mudou na 1.5.9

- Corrige a migração indevida da conexão principal do Discord para o Proton.
  Uma falha do túnel podia deixar o Discord aparentemente offline e impedir
  a entrada em voz. O Gateway permanece direto por padrão, inclusive em
  configurações antigas sem a opção `tunnelGateway`; as telas usam o túnel.
- Mantém o modo avançado `"tunnelGateway": true` em `data/local-settings.json`
  para quem precisa do comportamento anterior. Somente o booleano `true`
  ativa essa opção, que torna mensagens, presença e preparação das chamadas
  novamente dependentes do túnel. Não substitua o arquivo de configurações.
- Coordena a qualidade solicitada ao assistir várias telas, conforme a área
  exibida, as camadas anunciadas e a perda recente. Preserva o orçamento por
  até 30 segundos durante uma reconexão e espaça novas recepções em 750 ms.
  Esses pedidos não garantem um limite de banda: o transmissor e o Discord
  podem manter uma qualidade maior. Veja [os detalhes](docs/MULTIPLAS-TELAS.md).
- Dá tempo para o ajuste de qualidade atuar antes de reconectar vídeo parado
  sob perda recente, mantendo a recuperação dos timeouts nativos. O diagnóstico
  inclui bitrate, FPS decodificado e perda recente, sem credenciais ou mídia.

Para aplicar, use a atualização assinada e faça uma abertura completa do
Discord. Na atualização manual, extraia o ZIP completo **1.5.9**, encerre o
Discord e clique em **Reparar** no instalador novo. O `.conf` é preservado.

### Transporte local e recuperação incluídos na 1.5.9

O transporte de mídia entre o auxiliar e o núcleo usa UoT v2 por TCP em
`127.0.0.1`, com uma conexão independente por tela e limites de escrita.
O trecho externo continua UDP pelo WireGuard. Isso evita a perda reproduzida
na entrega UDP local ao núcleo sob rajadas de várias transmissões.
O caminho corrigido não depende de trocar o `.conf`.

Se o auxiliar reiniciar e perder a ponte de mídia, uma retomada do controle
pede uma nova negociação ao Discord, para não manter uma sessão conectada
a uma porta local que já foi fechada. Retomadas com ponte válida a preservam.

O travamento original ainda apareceu na validação ao vivo. A versão corrige
defeitos locais reproduzidos e otimiza várias telas, mas não garante eliminar
perdas externas ou todos os travamentos durante jogos. Os resultados estão
no [registro da investigação](docs/DIAGNOSTICO-JOGOS-2026-11-14.md).

## O que mudou na 1.5.8

- O worker Windows usa um loop de rede que reduziu o acúmulo de UDP sob
  carga nos testes locais. O cabeçalho SOCKS validado também é reutilizado,
  reduzindo o processamento repetido de endereços por pacote.
- Uma nova descoberta UDP com outro identificador nativo recebe a resposta
  correta. Respostas antigas de verificações internas não consomem essa
  solicitação nem são entregues ao Discord como uma descoberta nova.
- A recepção com timeout de vídeo do espectador (2012) tenta reconectar a
  tela automaticamente e mantém a falha pendente até confirmar que o vídeo
  voltou. Estatísticas ausentes ou travadas não impedem novas tentativas.
- Timeouts já ativos também são detectados pela consulta local ao estado
  nativo a cada cinco segundos, aproveitando o monitor existente.
- Consultas e eventos de conexões antigas não interrompem a conexão nova.
  Continuam valendo duas tentativas por tela a cada cinco minutos, com pelo
  menos 30 segundos entre tentativas e cinco segundos entre telas.
- Telas ocultas continuam protegidas contra reconexões. Seus contadores de
  diagnóstico agora são preservados ao alternar de janela. **Verificar**
  inclui `eventLoop`, `udpDiscoveryRenewals` e `timeoutPending`.

No teste offline de carga com o Python incluído no instalador, o maior
atraso local caiu de aproximadamente 1,3 segundo para 29 ms, com 144 mil
datagramas entregues no prazo. Isso mede o relay local, não a Internet nem
a reprodução real. As falhas locais reproduzidas foram corrigidas; causas
externas de perda e problemas de decodificação continuam possíveis.

Para aplicar, use a atualização assinada e faça uma abertura completa do
Discord. Na atualização manual, extraia o pacote **1.5.8**, feche o Discord
e clique em **Reparar** no instalador novo. O `.conf` é preservado.
Se o problema reaparecer, use **Verificar** logo após o erro, antes de
reiniciar, e obtenha `data/diagnostico.json`.

## O que mudou na 1.5.7

- A gravação periódica do diagnóstico do auxiliar acontece fora do loop que
  encaminha o UDP. Uma gravação lenta, por exemplo durante uma verificação
  do antivírus, podia interromper todas as transmissões até o disco responder.
- O diagnóstico de reprodução também é gravado de forma assíncrona no
  Discord, com apenas uma gravação em andamento para evitar concorrência.
- O envio UDP nos dois sentidos respeita os limites de escrita do transporte
  `asyncio`. Antes, as filas limitadas do addon podiam escoar para uma fila
  interna de envio sem controle, acumulando mídia atrasada no Windows.
  Uma transmissão congestionada aguarda capacidade sem bloquear as demais.
  Se o socket não liberar capacidade por dois segundos, a ponte falha e usa
  a recuperação existente, em vez de esperar indefinidamente.
- **Verificar** inclui `udpSendBackpressure` (pausas por congestionamento
  local) e `udpSendTimeouts` (capacidade de envio não liberada no prazo).
  Esses contadores não medem perda na rede ou no servidor Proton.

Os testes reproduzem os dois problemas de transporte na 1.5.6 e passam com
a correção. Também verificam rajadas com sockets reais, integridade e ordem
dos pacotes, isolamento entre transmissões, cancelamento e timeout.
Ainda é necessário confirmar a melhora no computador do usuário que reportou
os travamentos; sem o diagnóstico dele, não há confirmação de causa única.

Para aplicar, use a atualização assinada e faça uma abertura completa do
Discord. Para atualizar manualmente, extraia o pacote **1.5.7**, feche o
Discord e clique em **Reparar** no instalador novo. O `.conf` é preservado.

## O que mudou na 1.5.6

- Os dois sockets UDP locais desativam notificações ICMP de reset antes da
  primeira recepção no Windows. Uma resposta enviada à porta antiga do Discord
  durante uma reconexão podia interromper a leitura em versões do `asyncio`,
  deixando a transmissão sem receber mesmo com o auxiliar aberto. A proteção
  vale para Windows 10 e 11; a verificação de conectividade continua ativa.
- **Verificar** inclui a versão/build do Windows e a versão do Python no
  diagnóstico, para distinguir os ambientes sem registrar nome do computador,
  usuário ou identificadores de hardware.
- Testes Windows usam sockets reais, uma porta encerrada e tráfego nos dois
  sentidos para verificar que a recepção continua funcionando após os erros.

Para aplicar, extraia o pacote **1.5.6** completo, feche o Discord, execute o
instalador e clique em **Reparar**. Reabra o Discord. O `.conf` é preservado.
Esta correção trata uma falha de transporte identificada; a estabilidade no
PC Windows 10 afetado ainda precisa ser confirmada com envio e recepção reais.
O relato de fechamento completo do aplicativo ainda não foi confirmado nem
atribuído a esta falha. Se a transmissão cair novamente, use **Verificar** e
envie `data/diagnostico.json` para continuar a investigação.

## O que mudou na 1.5.5

Inclui as correções de transporte, reprodução e ciclo de vida das revisões
locais 1.5.2/1.5.3, o limite de sessões da 1.5.4 e a correção de recuperação
de telas ocultas identificada na validação ao vivo.

- Uma tela oculta, com largura/altura solicitadas iguais a zero, vídeo
  desativado ou camada inativa, não dispara recuperação. O Discord pode
  manter `sinkWantLocalAsInt=100` mesmo pedindo zero pixels. Considerar apenas
  esse contador provocava reconexões de telas intencionalmente pausadas.
  O monitor volta a agir quando a tela solicita vídeo novamente.

- O relay permite oito sessões de mídia ativas, incluindo seu envio e as
  recepções. O limite anterior de quatro no total impedia transmitir a própria
  tela enquanto quatro recepções estavam abertas. Até 16 sessões temporárias
  preservam espaço para retomadas, com reaproveitamento das inativas.
- Um envio que já conectou antes do evento do store também migra para o relay
  uma vez. Isso fecha a janela em que o socket podia permanecer direto por ter
  sido criado antes de a integração observar a nova transmissão.

- A recepção observa os contadores nativos de pacotes de vídeo e quadros
  decodificados. Vídeo solicitado que continua recebendo pacotes sem avançar
  quadros por 20 segundos solicita uma nova sessão ao Discord. O timeout
  nativo do primeiro quadro também permite recuperação sem sair e entrar.
- A recuperação afeta somente a recepção com falha: no máximo duas tentativas
  por cinco minutos, intervalo mínimo de 30 segundos por tela e cinco segundos
  entre telas. Vídeo estático, pausado, camadas não solicitadas e baixa taxa de
  quadros que ainda avança não provocam reconexão. Os avisos nativos continuam
  visíveis até o Discord resolver a condição.
- Os dois sockets UDP locais solicitam buffers de 4 MiB ao sistema. As filas
  continuam limitadas, e rajadas de mídia cedem execução a outras transmissões
  e aos heartbeats. Isso reduz descartes locais durante rajadas de keyframes;
  o sistema pode limitar o tamanho efetivamente concedido.
- O controle de mídia preserva o código de fechamento solicitado pelo cliente
  também no sentido de subida. Antes, a saída do contexto podia substituí-lo
  por 1000 e prejudicar uma retomada solicitada com 4000.
- Uma conexão de substituição aguarda até dois segundos pelo encerramento do
  controle anterior da mesma sessão. Isso evita recusar uma reconexão legítima
  com HTTP 409 enquanto o upstream antigo ainda está liberando seus recursos.
- No Windows, o núcleo iniciado pelo auxiliar pertence a um Job Object privado.
  O Windows encerra esse núcleo se o auxiliar morrer abruptamente. Um processo
  novo que falha ao iniciar não aceita como saudável a porta de um proxy antigo.
- O diagnóstico inclui contadores por ponte, erros dos sockets e estatísticas
  filtradas de reprodução/envio em `data/playback-status.json`. Nenhum endereço,
  identificador de participante, token, chave ou conteúdo é incluído.

Instalação local e pacotes desta revisão precisam de uma abertura completa do
Discord para carregar o auxiliar e o preload novos. Não há reinício forçado.
Perdas no servidor, no Proton, na rede do transmissor ou problemas de captura
continuam possíveis; recuperação automática não garante eliminá-los.
Na validação ao vivo desta revisão, o erro 2003 ainda foi reproduzido, com
13,5% a 21,3% de perda em uma janela de 90 segundos. A 1.5.5 corrige as falhas
locais descritas acima; a causa das perdas restantes ainda não foi localizada.

## O que mudou na 1.5.1

- A integração aguarda o módulo Flux antes de consultar os stores do Vencord.
  Isso evita esgotar a busca de componentes na primeira abertura. A espera não
  depende de o Gateway direto conectar, pois ele pode precisar do próprio túnel.
- Pontes UDP estabelecidas verificam o mesmo caminho após um período sem
  respostas. A verificação usa apenas a descoberta de IP que já funcionou
  naquela ponte, com até três tentativas em oito segundos. Vídeo pausado que
  responde à verificação permanece conectado; mídia e autenticação não são repetidas.
- Uma ponte sem resposta ou com mudança do endereço/porta externos pede uma
  sessão nova ao Discord. A recuperação também verifica o túnel em segundo
  plano, preservando outras transmissões saudáveis. As respostas das consultas
  internas não são entregues ao cliente como se fossem uma descoberta nova.
- **Verificar** inclui contadores e eventos de falha do caminho UDP, sem expor
  endereços, tokens ou conteúdo. Um congelamento de decodificação com UDP ainda
  funcionando exige diagnóstico separado; o addon não decodifica o vídeo.

Para atualizar manualmente, extraia o pacote **1.5.1** completo, feche o Discord,
abra o instalador novo e clique em **Reparar**. A configuração `.conf` já
importada é preservada. Reabra o Discord. Instalações com a chave atual também
podem receber a atualização assinada após sua publicação.

Os testes reproduzem essas falhas de transporte e inicialização. O relato do
PC afetado ainda precisa ser validado nele; instalar a correção não garante
resolver quedas externas ou qualquer causa de tela preta.

## O que mudou na 1.5.0

- O Gateway principal também passa pelo túnel. É nele que o Discord recebe o
  endereço do servidor da transmissão, antes de abrir a mídia. Na análise ao
  vivo, a espera ocorria nessa etapa, enquanto o auxiliar já estava preparado.
- A rota permanece estável enquanto o Discord está aberto. Alternar a rota
  durante a chamada pode invalidar a sessão e encerrar o compartilhamento.
  A inicialização aguarda o auxiliar e migra uma conexão antecipada uma vez.
- **Escopo de rede:** eventos de mensagens, presença e chamadas que circulam
  no Gateway também usam o Proton. A voz principal, HTTP/CDN, os demais
  aplicativos e as rotas/DNS do sistema continuam com seu comportamento normal.
  Não é uma VPN global. Conteúdo do Gateway não é interpretado nem registrado
  pelo auxiliar; autenticação e retomada continuam sob controle do Discord.
- O diagnóstico separa os tempos e contadores do Gateway dos da mídia.
  Testes verificam frames binários/comprimidos sem alteração ou repetição,
  destinos autorizados, limites, fechamentos e preservação da voz.

A 1.4.0 já reconhece a chave desta atualização. Instalações anteriores à
1.4.0 ainda precisam de **Reparar** com o pacote novo uma vez. Medições de
conexão não garantem o tempo do primeiro quadro para todos os participantes.

## O que mudou na 1.4.0

- A configuração de vídeo também encontra ApexExperimentStore e o dispatcher
  nos módulos já carregados quando a busca do Vencord falha. Exports com
  getters que lançam erros não escondem os demais módulos. A inicialização
  tenta novamente se o Discord carregar seus módulos depois de 15 segundos.
- Uma verificação lenta de recuperação não bloqueia outra tela. Falhas
  transitórias encerram o controle afetado imediatamente com pedido de sessão
  nova; a verificação do túnel acontece em segundo plano. As proteções contra
  reinício de transmissões saudáveis continuam aplicadas.
- **Instalar / reaplicar** destaca em vermelho a região do Vencord e o campo
  `.conf` quando faltam. É possível localizar a pasta manualmente e arrastar
  um `.conf` para qualquer região da janela Windows, inclusive com espaços
  e acentos no caminho. Arquivos múltiplos ou de outro tipo são recusados.
- **Reparar** com o pacote novo atualiza instalações anteriores, preservando
  a configuração privada. Reparar com um pacote antigo não faz downgrade.
- Nova chave Ed25519 após perda da anterior, guardada localmente com Windows
  DPAPI e em um secret criptografado do GitHub Actions. A migração anterior é
  manual; nenhuma verificação de assinatura foi desativada.
- Esta versão também avisa quando uma atualização futura tiver assinatura
  não reconhecida, com link fixo para conferir a release oficial, sem executar
  o pacote. Esse aviso não pode ser adicionado retroativamente a versões antigas.
- O auxiliar Windows inicia sem desacoplar sua criação do Discord. Ele já é
  um processo filho do renderer, e o núcleo é filho do auxiliar. O agrupamento
  visual no Gerenciador de Tarefas é decidido pelo Windows; os processos continuam
  separados e visíveis em Detalhes. Não há garantia de uma única linha agrupada.

Inclui também as melhorias da 1.3.0, que havia ficado como rascunho. Os testes
reproduzem módulos atrasados, buscas quebradas e verificações lentas; não
comprovam a latência do primeiro quadro em toda rede ou chamada real.

## Melhorias de conexão incluídas (rascunho 1.3.0)

- O auxiliar e o núcleo permanecem preparados enquanto o processo do Discord
  estiver aberto. O aquecimento passa a verificar o túnel a cada 30 segundos;
  falhas usam espera progressiva de 5 até 60 segundos. Uma consulta DNS lenta
  em segundo plano não bloqueia a abertura de uma transmissão.
- A abertura do controle tenta novamente uma vez em falhas transitórias de
  rede/proxy, dentro do orçamento original de 15 segundos e antes de encaminhar
  qualquer mensagem. Sair da tela cancela uma
  conexão pendente. Mensagens de autenticação, retomada e mídia não são repetidas.
- A descoberta UDP inicial repete somente a consulta de IP, até três vezes,
  se houver perda. A ausência da resposta correspondente por oito segundos
  descarta a ponte e solicita uma sessão nova ao Discord. Silêncio durante
  vídeo pausado não dispara reconexões.
- Uma falha temporária ao acessar o proxy local não substitui silenciosamente
  o núcleo em uso. Controles sem mídia têm uma tolerância inicial de 15 segundos;
  transmissões que já receberam UDP permanecem protegidas contra reinícios
  provocados pela falha de outra conexão.
- Trocar rapidamente entre transmissões pode reaproveitar o espaço de sessões
  inativas, evitando um bloqueio temporário por sessões antigas no limite.
- **Verificar** grava `data/diagnostico.json`, com etapas, tempos, contadores e
  eventos limitados. O relatório filtra caminhos, endereços, tokens, chaves e
  conteúdo de mídia. Também pode ser gerado com `launcher.py diagnose` no Linux
  ou `DiscordStreamTunnel.exe diagnose` no Windows.
- As releases incluem `LEIA-ME-PRIMEIRO.html`, com instalação, reparo e coleta
  do diagnóstico. A [análise técnica](docs/ANALISE-CONEXAO.md) descreve as falhas,
  proteções, testes e limitações da validação.

Essas mudanças reduzem causas identificadas de conexão fria e carregamento
preso. Ainda é necessário validar envio e recepção em chamadas reais; testes
locais não garantem ausência de quedas externas ou de falhas de vídeo do Discord.

## O que mudou na 1.2.4

- Corrige a inicialização quando a busca de stores do Vencord falha após uma
  atualização do Discord. A integração procura o componente de transmissões
  entre os módulos já carregados, preservando os controles nativos de mídia.
- Sessões de transmissão com protocolo v8 também passam pelo túnel, junto
  com v9 e v10. A voz principal continua direta. As restrições de destinos,
  portas e parâmetros permanecem aplicadas.
- Testes reproduzem a falha de busca do Vencord, verificam a inicialização
  real do bootstrap e cobrem as três versões do protocolo.
- O erro 2012 indica que o vídeo não ficou pronto no prazo. Esta versão
  corrige os problemas de integração encontrados no diagnóstico; esse código
  de erro, sozinho, não identifica todas as causas possíveis de tela preta.

## O que mudou na 1.2.3

- Reconexões de envio e recepção verificam novamente o auxiliar. Uma abertura
  nova do Discord aguarda o auxiliar da instância anterior encerrar, em vez
  de aceitar um processo que está prestes a sair.
- Falhas de proxy e timeouts passam a verificar a conectividade pelo próprio
  túnel. Duas verificações malsucedidas permitem reiniciar o núcleo que o addon
  iniciou, com intervalo mínimo de 30 segundos e preservando conexões saudáveis.
- Após reiniciar o núcleo, as pontes antigas são descartadas e o Discord recebe
  uma indicação para negociar uma sessão nova. Falhas de conexões anteriores
  não reiniciam o núcleo recém-recuperado.
- O diagnóstico distingue processo aberto de conectividade verificada e inclui
  o processo do Discord responsável, a geração do núcleo e os reinícios.
  Um bloqueio temporário ao gravar o status não encerra o serviço de mídia.
- Testes cobrem concorrência, recuperação após falhas de proxy, proteção de
  transmissões saudáveis e a troca de instância do Discord. Indisponibilidade
  externa do Proton ou da rede ainda pode impedir a conexão; a recuperação
  automática não garante resolver uma queda do servidor ou da operadora.

## O que mudou na 1.2.2

- Reconexões com uma nova sessão de mídia recriam a ponte UDP, mesmo quando
  o servidor continua no mesmo endereço. Isso evita reutilizar a porta antiga
  do Discord e ficar preso no carregamento depois de uma queda. Retomadas
  válidas continuam preservando a ponte existente.
- O encerramento da associação SOCKS pede uma nova sessão, e fechamentos
  normais do servidor são repassados imediatamente ao cliente.
- Datagramas SOCKS inválidos não encerram a recepção. O status registra perdas
  na fila de recepção e um histórico limitado de eventos de conexão, sem
  conteúdo de mídia, tokens ou chaves.
- Testes de regressão cobrem as reconexões v9/v10, a troca da porta UDP local
  e o encerramento do transporte. A correção melhora a recuperação; oscilações
  e perdas na rota de rede ainda podem afetar a transmissão.

## O que mudou na 1.2.1

- A primeira conexão de envio e de recepção aguarda o auxiliar de tunelamento,
  inclusive quando o cliente cria e abre o socket na mesma chamada.
- Compatibilidade com o gateway de mídia v10: `READY` sem endereço inicial,
  atualização de servidor por `SFU_UPDATE` e retirada do endpoint. Os destinos
  continuam restritos aos servidores de mídia e ao endereço local do auxiliar.
- Os atalhos preservam o ícone original ou personalizado. Atalhos de instalações
  antigas sem ícone explícito podem recuperar a referência do backup original.

## O que mudou na 1.2.0

- Interface reorganizada seguindo o estilo do instalador do Vencord, com
  implementação e identidade visual próprias, ícone original e progresso na janela.
- Verificação de novas versões do **instalador Windows** ao abrir, com janela
  **Atualizar e reabrir** / **Agora não**. O pacote é autenticado com a mesma
  chave Ed25519 do projeto antes de baixar, extrair e executar.
- Atualização aceita persistente: se o pacote antigo for aberto outra vez,
  ele revalida o cache e abre a versão nova. As configurações existentes são
  preservadas. Falhas de rede ou assinatura mantêm o instalador atual.
- Gerenciamento dos atalhos pela API nativa do Windows, sem PowerShell,
  preservando os backups de instalações antigas.
- Ícone multirresolução e informações de produto/versão no executável.
  O pacote novo inclui Python 3.14.8. A integração mantém compatibilidade
  com os executáveis instalados anteriormente.
- `SHA256SUMS.txt` acompanha as releases. O executável ainda não tem assinatura
  Authenticode: o aviso do SmartScreen pode continuar. Consulte
  [Segurança e Code signing policy](SECURITY.md).

O atualizador do instalador passa a existir no pacote Windows 1.2.0.
Quem abre um ZIP 1.1.x extraído anteriormente precisa baixar o instalador novo
uma vez para obter esse recurso; a integração dentro do Discord continua
recebendo atualizações automaticamente sem reinstalação.

## Migração histórica do repositório (antes da 1.4.0)

O repositório e o endereço canônico das atualizações passam a ser
`Yuri-Shark/DiscordStreamTunnel`. Instalações com atualização automática
desde a 1.1.0 continuam recebendo versões novas sem reinstalar ou importar
novamente o `.conf`. A mesma chave pública de assinatura foi preservada.

São publicados dois manifestos assinados para o mesmo pacote:
`update-manifest-v2.json`, consultado diretamente pelas versões novas, e
`update-manifest.json`, compatível com as versões anteriores. Este último
preserva somente o endereço histórico exigido pelos clientes antigos e usa
o redirecionamento do GitHub para o repositório atual. Não crie outro
repositório nos endereços antigos: isso remove os redirecionamentos e
interrompe a atualização de quem ainda não migrou.

Na primeira abertura, a versão antiga baixa e verifica o pacote novo. Na
próxima abertura completa do Discord, ele passa a usar diretamente o novo
endereço. Quem já está na 1.1.2 também pode usar **Reiniciar e aplicar** no aviso.

## Aviso de atualização

Quando uma atualização estiver baixada e verificada, aparece um aviso fixo
no **canto superior direito do Discord**, com **Reiniciar e aplicar** e
**Depois**. O botão verifica novamente se a versão está pronta, preserva o
carregador e usa o reinício nativo do Discord. Reiniciar encerra a chamada e
a transmissão atuais. Não há reinício sem clicar. Se adiar, a versão nova
será usada na próxima abertura completa do aplicativo.

O aviso passa a existir depois que a 1.1.2 estiver carregada. Quem está na
1.1.0 ou 1.1.1 recebe esta versão pelo fluxo anterior e precisa abrir o Discord
novamente uma vez para carregar o recurso; atualizações posteriores mostram o aviso.

## Mudanças anteriores

- O carregador é restaurado depois que o atualizador do Vencord termina de
  escrever os arquivos. A abertura pelo atalho também repara o carregador.
- O helper e a negociação WireGuard são preparados em segundo plano ao abrir
  o Discord. O aquecimento usa uma consulta DNS pelo próprio túnel.
- Conexões concorrentes compartilham a inicialização; falhas do auxiliar têm
  novas tentativas com espera progressiva. A perda do transporte de mídia
  encerra o controle para permitir a reconexão do cliente.
- Código em diretórios de versão separados permite instalar uma atualização
  sem sobrescrever os arquivos de um helper em execução.

## Atualizações automáticas

Após a migração manual para a chave da 1.4.0, na abertura do Discord a integração consulta a última release pública deste
repositório uma vez por processo do Discord, sem login e sem enviar credenciais.
O manifesto tem assinatura Ed25519. O pacote e cada arquivo também têm SHA256.
Assinaturas inválidas, versões anteriores e caminhos fora da pasta de código
são rejeitados. Falha de rede preserva a versão instalada.

Uma atualização baixada em segundo plano fica pronta para a próxima abertura
do Discord. A partir da 1.1.2, o aviso no canto superior direito permite
**Reiniciar e aplicar** imediatamente ou escolher **Depois**. Não há reinício
forçado. O estado fica em `data/update-status.json`.

Os atalhos compatíveis do Windows são preservados em backup e passam a usar
o iniciador da integração. No Linux, é criado um `discord.desktop` por usuário.
Abrir o executável do Discord diretamente ignora a reparação pelo atalho; a
reparação após atualizações feitas dentro do Vencord continua disponível.
Reinstalações externas do Vencord podem exigir abrir pelo atalho ou reaplicar.

## Funcionamento e remoção

Somente o Discord precisa ficar aberto. O app Proton e o instalador podem
ficar fechados. O auxiliar mantém o túnel preparado enquanto o processo do
Discord estiver aberto e encerra quando esse processo sai. Isso mantém algum
consumo de memória e pequenos pacotes periódicos mesmo sem transmissão.
Bridges de mídia inativas são mantidas brevemente para retomadas. Execuções
avulsas do worker, sem um processo proprietário, preservam o desligamento
por inatividade.
O túnel não altera a rota padrão, o DNS nem o proxy global do sistema.

Para remover, encerre o Discord e use **Desinstalar** no instalador. No Linux,
execute `python3 ~/.local/share/discord-stream-tunnel/launcher.py uninstall`.
Abra o Discord uma vez para restaurar a preferência anterior de vídeo.
O `.conf` original em Downloads permanece onde você o salvou.

Para começar do zero, o [guia de reinstalação limpa](LEIA-ME-PRIMEIRO.html#reinstalacao-limpa)
explica como remover o addon, Vencord, Discord e os dados locais, na ordem
correta. Ele acompanha o pacote e também pode ser lido offline.

Dados privados ficam em `%LOCALAPPDATA%/DiscordStreamTunnel/data` no Windows
ou `$XDG_DATA_HOME/discord-stream-tunnel/data` (padrão `~/.local/share`) no Linux.
**Não compartilhe a pasta instalada ou arquivos `.conf`.** Releases e o código
público não contêm configurações de conta, tokens, cookies ou chaves privadas.

## Verificar / desenvolver

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=source:source/vendor python3 -m unittest discover -s tests -p 'test_*.py' -v
node tests/test_runtime.cjs
node tests/test_playback_recovery.cjs
node tests/test_gateway.cjs
node tests/test_stream_startup.cjs
node tests/test_native.cjs
node tests/test_helper_recovery.cjs
node tests/test_updates.cjs
node tests/test_sign_release.cjs
node tests/test_update_notice.cjs
```

`scripts/build_windows.py` usa PyInstaller. `scripts/package_release.py`
gera os pacotes e o bundle de atualização. `scripts/sign_release.cjs` assina
com uma chave de publicação mantida **fora do repositório**. A chave privada
nunca acompanha a release; `source/trust.json` contém apenas a chave pública.
Atualizações distribuídas precisam ser assinadas pela chave correspondente.

Para publicar no Windows, a chave fica em
`%LOCALAPPDATA%/DiscordStreamTunnelPublisher/release-signing-key.dpapi`, protegida
com DPAPI do usuário e ACL privada. O script não grava um PEM em texto claro.
Baixe `update-manifest.json` da release anterior para essa pasta e, depois de
gerar os pacotes, execute:

```sh
powershell -File scripts/publisher_key.ps1 -Action Sign -CompatibilityManifest CAMINHO_DO_MANIFESTO_ANTERIOR
```

O script valida a assinatura anterior e deriva dela o endereço de
compatibilidade. Publique **ambos** os manifestos, `runtime-bundle.json.gz` e
os pacotes Windows/Linux na nova release, marcada como a mais recente.
Inclua também `LEIA-ME-PRIMEIRO.html` e `SHA256SUMS.txt` gerados em `release/`.
Não troque a chave nem publique apenas um dos manifestos: instalações migradas
dependem desse caminho. A recuperação excepcional da 1.4.0 autentica o manifesto
antigo com sua chave pública anterior, usando `-PreviousTrust`; isso não dá
confiança automática à chave nova nos clientes antigos. Commits, tags e releases anteriores são
preservados como histórico do projeto.

O workflow **Build signed release draft**, iniciado manualmente no GitHub
Actions, testa, compila, assina com `DTS_RELEASE_SIGNING_KEY` e cria um rascunho
com os sete assets da versão. Não sobrescreve uma release existente. Use
`publisher_key.ps1 -Action Upload` para repor o secret a partir da cópia DPAPI.
Perder a conta/perfil Windows pode inutilizar essa cópia; o secret do GitHub
não pode ser baixado de volta. Mantenha também um backup independente em um
cofre de sua escolha antes de trocar de computador.

O núcleo sing-box não é redistribuído: o instalador baixa a versão oficial
1.14.3 e confere os hashes fixados em `source/core-download.json`.
[Código e licença do núcleo](https://github.com/SagerNet/sing-box/tree/v1.14.3).
As licenças das bibliotecas Python estão em `source/vendor`.

O projeto usa APIs internas do Discord/Vencord e pode precisar de manutenção.
Recepção real da versão 1.1.0 foi confirmada em Windows com Vencord b0e636d,
vídeo 1920×1080 a 60 FPS e quadros avançando sem erros de decodificação na amostra.
O backend e o transporte foram testados no Ubuntu/WSL, mas a imagem no Discord
em desktop Linux ainda precisa de validação. Testes de transporte
ou recepção não comprovam o envio da própria tela. O projeto é independente
de Discord, Vencord, Proton e sing-box.
