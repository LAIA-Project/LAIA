# Relatório de implementação e validação de CI/CD

Data: 2026-10-24 (Europe/London)  
Projeto: LAIA, Grupo 6, `LAIA-Project/LAIA`  
Responsável por esta fase de trabalho: **brunodu**; a conta associada aos commits e às operações de PR observadas no GitHub é **BrunoSuDu**.  
Referência do código: branch `codex/cicd-release-hardening`, commit `9530a1576e6b8781cfb4be90dacd08172c80cedf`.  
Momento da consulta do estado no GitHub: 2026-10-24, 22:40 UTC.

> Navegação atualizada em 8 novembro 2026: as ligações para ficheiros de código
> apontam para o commit histórico acima, preservando a evidência Iris. Não são
> os comandos/caminhos atuais do sistema de voos; consultar
> [instruções atuais](../usage/0_START_HERE.md).

Este documento explica o trabalho realizado desde a continuação da base de CI/CD existente até ao reforço dos mecanismos comuns, à validação dos PR e à preparação do ambiente base da VM2. Foi elaborado a partir do código, do estado do Git/GitHub, dos logs do Actions e das verificações locais e nas VM já executadas no mesmo dia. É um documento técnico de entrega; não é uma transcrição da conversa e não inclui palavras-passe, chaves privadas ou tokens de registo.

Navegação:

- [Âmbito concluído](#1-estado-atual-do-trabalho)
- [Quatro fases e limites da automatização](#3-responsabilidades-das-quatro-fases)
- [Isolamento do build Docker](#5-três-camadas-de-isolamento-do-build-docker)
- [Validação, seleção e recuperação de releases](#10-cadeia-de-validação-e-seleção-de-releases)
- [Deployment e rollback](#11-mecanismo-de-deployment-e-rollback)
- [Problema de arranque a frio nos testes](#12-problema-de-arranque-a-frio-detetado-no-ci-real)
- [Validação na VM1](#14-trabalho-realizado-na-vm1)
- [Ambiente base da VM2](#15-preparação-do-ambiente-base-da-vm2)
- [Commits e PR](#17-commits-e-pr-criados)
- [Trabalho pendente e interfaces de colaboração](#20-trabalho-pendente-e-interfaces-de-colaboração)

## 1. Estado atual do trabalho

Foi implementada e validada uma base de CI/CD usando a **demonstração Iris** existente: o código é testado automaticamente, as imagens incluem apenas os ficheiros de execução explicitamente permitidos, os registos de release relacionam código, modelo e imagem, e o código de deployment verifica tanto o novo serviço como o serviço anterior após recuperação. Foram verificadas as condições dos utilizadores reais da VM1 e preparado o ambiente base da VM2.

O serviço definitivo de Flight Delay ainda não foi colocado em produção automaticamente. O treino e a API de voos ainda não estão integrados; a nova sequência automática Delivery → Staging ainda não foi aceite através de uma execução completa; a VM2 ainda não tem um Production Runner registado nem executa a aplicação definitiva.

| Área | Trabalho concluído | Limite da evidência |
| --- | --- | --- |
| Base de CI | Dependências fixadas, verificações de Workflow/Shell, testes de API/release/limpeza, build da imagem e verificações de contentores | O CI mais recente do PR passou |
| Código de release e rollback | Seleção explícita de artefactos validados, verificação de proveniência e da cadeia de integridade, verificação de saúde após rollback | Código, testes unitários e testes com contentores Docker temporários reais concluídos |
| VM1 | Instalação de `jq`; verificação dos dois utilizadores de Runner, Docker, armazenamento, ACL e componentes Iris | Verificação direta por SSH no mesmo dia; não equivale à aceitação da nova cadeia completa de Actions |
| VM2 | Software base, utilizador de produção, diretórios de trabalho e releases, permissões e execução de contentores | Configuração direta e verificações prévias no servidor; não equivale ao deployment da aplicação |
| Integração Git | PR #9 integrado em `develop`; os dois commits do PR #10 foram enviados e o CI passou | O PR #10 continua aberto, sem merge |
| Flight Delay definitivo | Identificadas as interfaces de treino, API, qualidade e rastreabilidade a integrar | A implementação de negócio e a integração completa continuam pendentes |

## 2. Base existente e atribuição das contribuições

Miguel já tinha criado a arquitetura de quatro Workflows e a base dos Runners de Training/Staging da VM1. Esta atribuição vem dos materiais de passagem de trabalho e dos registos existentes do projeto. Nesta fase manteve-se essa estrutura e reforçaram-se a validação, o build, a seleção de releases, o rollback e as verificações de ambiente.

A expansão anterior dos discos das VM pertence ao trabalho de infraestrutura já realizado por José Monsanto, cujos registos incluem capturas dos resultados. Não foi feita uma nova expansão nesta fase, nem se atribuiu esse trabalho anterior a brunodu.

As principais contribuições realizadas e verificadas por brunodu, com apoio de IA, foram:

1. Corrigir o problema da máscara ACL no diretório partilhado de releases e passar da validação local em Linux para a verificação na VM1 real.
2. Limitar os ficheiros usados no build Docker, fixar dependências e imagens base e separar os modelos produzidos para testes dos modelos de release.
3. Alargar o CI alojado no GitHub, incluindo verificações da imagem de execução e cenários reais de rollback com Docker.
4. Acrescentar a Delivery/Staging verificações de proveniência e de identidade do código, modelo, imagem e Workflow.
5. Implementar regras explícitas de seleção de releases, arquivo por execução e uma entrada de recuperação explícita.
6. Preservar a configuração do contentor anterior e verificar a saúde real do serviço após recuperação.
7. Implementar verificações prévias e limpeza de recursos temporários com âmbito limitado.
8. Preparar o ambiente base da VM2, criar e atualizar os PR correspondentes e corrigir problemas revelados pelo CI real.

Os algoritmos de treino, a engenharia de atributos, a lógica de negócio da API definitiva e os algoritmos de monitorização continuam a cargo dos respetivos responsáveis e não são contabilizados como concluídos nesta fase.

## 3. Responsabilidades das quatro fases

O diagrama representa a cadeia prevista no código. As linhas tracejadas indicam ligações automáticas ou publicação em produção ainda pendentes de integração e aceitação.

```mermaid
flowchart LR
    PR["PR de uma branch de trabalho"] --> CI["CI alojado no GitHub"]
    DEV["Push revisto para develop"] --> CI
    CI -. "Resultado aprovado de um push de confiança em develop" .-> D["VM1 Delivery"]
    D -. "Artefacto candidate exato" .-> S["VM1 Staging"]
    S -. "Publicação manual controlada e correspondência de versão" .-> P["VM2 Deployment"]
```

| Fase | Entrada | Trabalho principal | Saída |
| --- | --- | --- | --- |
| CI | PR, push para `develop` ou validação manual | Testes, verificações de sintaxe, build temporário e validação de contentores | Resultados das verificações no GitHub; sem publicação da imagem |
| Delivery | CI bem-sucedido de um push para `develop` no mesmo repositório | Checkout do código testado, treino isolado, build e publicação da imagem | Hash do modelo, digest da imagem e `candidate.json` |
| Staging | Candidate de uma execução/tentativa específica de Delivery | Verificar proveniência, tree do código, imagem e modelo; testar a API | `staging.json` ligado ao candidate e artefactos validados |
| Deployment | SHA explícito do código e, opcionalmente, uma execução de Staging ou cópia de recuperação | Selecionar, validar e instalar a mesma imagem; recuperar o contentor anterior se necessário | Registos dos resultados de deployment e recuperação |

Código correspondente: [CI](../../.github/workflows/1_ci.yml), [Delivery](../../.github/workflows/2_delivery.yml), [Staging](../../.github/workflows/3_staging.yml) e [Deployment](../../.github/workflows/4_deployment.yml).

### Porque ainda falta aceitar a cadeia automática completa no GitHub

O evento `workflow_run` depende do ficheiro de Workflow na branch predefinida. O `GITHUB_SHA` desse evento aponta para o estado da branch predefinida e não deve ser usado diretamente como identidade do código originalmente testado. [Documentação oficial do GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run)

A branch predefinida continua a ser `main`, que mantém as definições antigas. O código mais recente do PR #10 ainda não entrou em `develop` nem em `main`. Assim:

- O sucesso do CI do PR demonstra que as verificações desse PR passaram.
- A validação manual dos componentes na VM1 demonstra que esses utilizadores e componentes funcionam nesse ambiente.
- A aceitação da sequência automática CI → Delivery → Staging exige uma execução própria dos novos Workflows.

A integração com `main` ficou, por decisão atual, para discussão numa reunião da equipa. Nesta fase não se alterou a branch predefinida, não se ativaram/desativaram Workflows e não se executou uma publicação em produção.

A nova versão de Deployment na branch de trabalho só aceita um dispatch manual iniciado a partir de `main`. Essa restrição ainda não está aplicada na branch predefinida: a [versão antiga de Deployment em main](https://github.com/LAIA-Project/LAIA/blob/ffb0809bb36d7f7fb8a3b2311becf7d24a1a5d1b/.github/workflows/4_deployment.yml), consultada em modo de leitura, ainda contém o acionamento por `push` para `main`. Esta diferença tem de ser considerada antes da integração futura.

## 4. Problema inicial de permissões nos diretórios

Training e Staging usam utilizadores Linux diferentes, mas precisam de partilhar `/srv/releases`. As falhas iniciais incluíam a inexistência do diretório ou a falta de escrita; os materiais de passagem de trabalho indicaram depois que o diretório principal e as ACL dos dois utilizadores já tinham sido criados.

O problema adicional estava na forma de criar os subdiretórios:

```bash
install -d "/srv/releases/${RELEASE_ID}"
```

No ambiente Linux verificado, o modo predefinido do diretório restringia a máscara da ACL herdada a `r-x`. Mesmo que a entrada ACL do utilizador de Staging mostrasse `rwx`, a permissão efetiva podia continuar sem permitir escrita.

A primeira correção passou a definir explicitamente o modo:

```bash
install -d -m 0770 "/srv/releases/${RELEASE_ID}"
```

A refatorização posterior centralizou esta criação em `directory()`, em [release.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/release.py), mantendo 0770. O diretório principal continua a precisar das ACL de utilizador e das ACL predefinidas corretas; definir 0770, por si só, não concede acesso a outro utilizador.

A validação teve dois níveis:

| Ambiente | Verificações | Resultado |
| --- | --- | --- |
| Ubuntu WSL local | Reprodução da falha original; passagem de ficheiros entre dois UID com umask normal e restritiva; recusa de acesso a outro utilizador; comportamento de diretórios antigos restritivos | Passou; os recursos de teste foram removidos |
| VM1 real | Training criou diretório e marcador; Staging repetiu a operação e leu/escreveu; Training voltou a ler; um utilizador alheio não conseguiu ler | Passou; ficheiros e diretórios temporários removidos |

Não se usou `chmod 777`, nem se alteraram em massa os diretórios históricos de releases. Um diretório restritivo já existente e pertencente a outro utilizador continua a exigir intervenção do proprietário ou administrador dentro de um âmbito definido.

O problema inicial e a validação local estão descritos na [nota inicial de permissões](../vm/4_VM1_RELEASE_PERMISSIONS_2026-10-24.md). Essa nota representa uma fase anterior e deve ser lida em conjunto com os resultados posteriores nas VM apresentados aqui.

## 5. Três camadas de isolamento do build Docker

O build anterior usava o checkout inteiro como contexto e o Dockerfile copiava o diretório completo. O repositório contém documentação, dados Git e outros ficheiros que não devem integrar a imagem de execução. Como o contexto determina aquilo a que o processo de build pode aceder, foi necessário restringir também esse contexto. [Documentação oficial do Docker](https://docs.docker.com/build/concepts/context/#dockerignore-files)

Foram aplicadas três camadas:

| Camada | Implementação | Objetivo |
| --- | --- | --- |
| Diretório de build independente | `prepare_build_context.py` cria um contexto novo | Entregar ao build apenas os ficheiros necessários |
| `.dockerignore` | Exclusão por predefinição e permissões individuais | Limitar os ficheiros que podem entrar no contexto |
| Dockerfile | Instruções `COPY` explícitas | Limitar o conteúdo final da imagem de execução |

O contexto atual contém apenas:

```text
Dockerfile
.dockerignore
requirements.txt
app.py
model_data/model.pkl   # Modelo deste treino, fornecido explicitamente pelo chamador
```

[prepare_build_context.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/prepare_build_context.py) recusa um diretório de saída já existente e um ficheiro de modelo indicado que não exista. Não usa automaticamente o modelo previamente guardado no repositório.

A inspeção efetiva de `/app` na imagem encontrou apenas `app.py`, `requirements.txt` e `model_data/`. O contexto transferido num dos builds executados foi de aproximadamente **2,20 kB**. Foram também usados marcadores sintéticos de exclusão para confirmar que documentação e outros ficheiros sem função de execução ficavam de fora; os testes não usaram credenciais reais como amostras.

Estes resultados validam o novo processo de build. As imagens históricas já publicadas não foram objeto de uma auditoria completa nesta fase.

## 6. Dependências, modelo e utilizador de execução

[requirements.txt](../../requirements.txt) e [requirements-dev.txt](../../requirements-dev.txt) fixam as versões das dependências testadas. A imagem base de treino/execução usa Python 3.10 com digest fixo; a imagem da ferramenta actionlint também tem o digest fixado. As referências completas estão no Dockerfile e nos Workflows.

Fixar versões reduz as alterações causadas pela resolução de dependências em momentos diferentes. Continua a ser necessário verificar o hash de cada modelo produzido: o ficheiro de dependências, isoladamente, não garante que todos os modelos sejam iguais.

[train_fixture_model.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/train_fixture_model.py) executa o `train.py` existente em armazenamento temporário, produz um modelo novo para testes e recusa substituir `model_data/model.pkl` dentro do repositório. Os testes carregam esse modelo explicitamente gerado, sem desserializar o pickle histórico apenas para o inspecionar.

A imagem define `USER 10001:10001`. O CI, Staging e a nova entrada de deployment também usam um sistema de ficheiros raiz apenas de leitura, `/tmp` temporário, remoção de capabilities Linux e `no-new-privileges`, em conjunto com o utilizador não root da imagem.

Os limites de recursos atuais para Iris incluem:

| Local de execução | Limites configurados |
| --- | --- |
| Contentor de treino em Delivery | 1 CPU, 1 GiB de memória e 256 PID; escreve com o UID/GID do Runner de Training |
| Contentor de serviço em Staging | 1 CPU, 1 GiB de memória e 256 PID; porta temporária ligada apenas a loopback |
| Área temporária do serviço | `/tmp` em tmpfs com tamanho limitado; 64 MiB nos Workflows correspondentes |

Estes valores destinam-se à demonstração Iris. Os limites do treino e serviço definitivos terão de ser ajustados às necessidades reais do modelo Flight Delay; ainda não foi realizado um teste de capacidade desse sistema.

## 7. Verificações realizadas pelo CI

[1_ci.yml](../../.github/workflows/1_ci.yml) usa um Runner Ubuntu alojado no GitHub, com `contents: read` e checkout sem persistência de credenciais. As verificações dos PR não iniciam sessão no GHCR, não publicam imagens e não executam código nos Runners internos.

A sequência é:

1. Preparar Python 3.10, instalar as dependências fixadas e executar `pip check`.
2. Executar actionlint e ShellCheck com a imagem de ferramentas fixada, verificando Workflows e Shell incorporado.
3. Executar pytest para API, contexto de build, identidade de release, seleção, recuperação e limites de limpeza.
4. Treinar um modelo temporário novo, criar um contexto independente e construir uma imagem sem a publicar.
5. Comparar o SHA-256 do modelo treinado com o modelo dentro da imagem.
6. Executar três cenários reais de deployment/rollback com essa imagem.
7. Iniciar a API num contentor não root e apenas de leitura, verificando os endpoints e a ordem dos pedidos em lote.
8. Limpar os contentores desta execução de teste.

Num PR, `GITHUB_SHA` pode corresponder a um commit de merge de teste criado pelo GitHub. A imagem temporária daí resultante serve apenas para o CI; não é automaticamente uma release validada pelo processo de Delivery.

### Comportamento atualmente coberto pelos testes da API

[test_api.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/test_api.py) verifica as três classes inteiras esperadas da demonstração Iris, a ordem dos pedidos em lote, amostras repetidas, lotes de uma amostra, JSON inválido e a exigência do método POST.

[smoke_api.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/smoke_api.py) espera pela disponibilidade do serviço durante um prazo limitado e verifica o tipo/intervalo das classes e a consistência entre previsões individuais e em lote. É reutilizado por CI, Staging e pelas verificações de saúde do deployment.

A validação completa dos campos da API definitiva e a qualidade do modelo de voos continuam pendentes. A aplicação atual expõe `/predict` e `/predict_batch`; a integração de `/classify` será feita quando existir o serviço definitivo.

## 8. Como Delivery seleciona código testado e de confiança

A nova versão de Delivery só aceita um CI que cumpra todas estas condições:

- O CI terminou com sucesso.
- O evento foi `push`.
- A branch foi `develop`.
- O repositório de origem é o repositório atual.
- O caminho do Workflow de origem é o previsto: `1_ci.yml`.

É depois feito checkout do código testado indicado por `workflow_run.head_sha`. O SHA da branch predefinida associado ao evento `workflow_run` não é usado diretamente como código de treino.

Antes do treino são executadas as verificações prévias e criado um diretório exclusivo da execução dentro de `RUNNER_TEMP`. O contentor recebe apenas o código de treino, as dependências e o diretório de saída necessários. Após sucesso do treino, o contexto de build é criado a partir da lista de ficheiros permitidos.

O registo de release reúne SHA/tree do código testado, execução de CI, execução/tentativa de Delivery, SHA-256 do modelo produzido e digest imutável da imagem. O nome do artefacto candidate inclui a execução e a tentativa: `release-candidate-<run_id>-<attempt>`, evitando misturar tentativas diferentes.

Os componentes de treino, build e validação dos registos já foram verificados. A execução completa do novo Workflow — treino → publicação no GHCR → carregamento do candidate — continua a exigir aceitação através da cadeia real.

## 9. Como Staging verifica a versão correta

Staging descarrega o candidate da execução/tentativa exata de Delivery e coloca-o num diretório isolado, fora do checkout. Só usa o código e a imagem indicados no registo depois de validar esse registo.

| Objeto | Verificação |
| --- | --- |
| Formato do candidate | Fase, repositório, branch `develop`, SHA/tree válidos, hash do modelo e digest da imagem |
| Identidade da release | Correspondência de `release_id` com a execução/tentativa de Delivery |
| Proveniência de CI | CI bem-sucedido de um push para `develop` no mesmo repositório, que testou o SHA do candidate |
| Proveniência de Delivery | Workflow previsto, estado de sucesso, run ID e attempt correspondentes |
| Conteúdo do código | A Git tree do checkout coincide com a registada |
| Conteúdo da imagem | A etiqueta de versão corresponde ao SHA do código e o hash do modelo na imagem corresponde ao do modelo treinado |
| Comportamento do serviço | Execução das verificações partilhadas da API |

Após as verificações da API, é tentada a limpeza do contentor de inspeção do modelo e do contentor do serviço. O artefacto de Staging só é carregado quando as verificações, a limpeza dos contentores e os passos de registo cumprem as condições de sucesso.

A elegibilidade final para deployment exige ainda que **a execução completa de Staging termine com sucesso**. A existência de um ficheiro com `result=pass` ou de um artefacto não basta: se um passo posterior fizer falhar a execução, a validação de proveniência de Deployment rejeita-a.

## 10. Cadeia de validação e seleção de releases

A implementação central está em [release.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/release.py) e é partilhada por Delivery, Staging e Deployment.

### 10.1 Identidades do código, do modelo e das execuções

| Campo | Finalidade |
| --- | --- |
| `source.sha` | Identificar o commit concreto do código testado |
| `source.tree` | Identificar a árvore completa de ficheiros versionados desse commit, permitindo comparar conteúdo |
| `source.ci_run_id` | Relacionar o código com a execução de CI que o verificou |
| `training.delivery_run_id`, `attempt` | Distinguir a execução de treino/release e as suas novas tentativas |
| `training.model_sha256` | Verificar que foi empacotado o modelo produzido nesse treino |
| `serving.image` | Identificar o conteúdo por `ghcr.io/...@sha256:...`, evitando depender de uma tag mutável |
| `staging_run_id`, `staging_attempt` | Identificar a execução de Staging que validou o registo |
| `previous_sha256` | Relacionar cada registo seguinte com os bytes originais do registo anterior |

A relação é:

```text
staging.previous_sha256 = SHA256(bytes originais de candidate.json)
deployment.previous_sha256 = SHA256(bytes originais de staging.json)
```

Reformatar um JSON pode manter o significado dos campos e alterar os bytes, pelo que também altera o hash. A leitura dos registos rejeita campos JSON duplicados, ficheiros que sejam ligações simbólicas diretas e registos que ultrapassem o tamanho permitido.

Diferentes cenários de validação produziram modelos com SHA-256 diferentes. A implementação exige consistência entre treino e imagem dentro da mesma release. Não impõe um hash histórico como constante para todos os modelos futuros, nem demonstra ainda reprodução byte a byte entre máquinas com hardware diferente.

### 10.2 Seleção quando existem vários artefactos para a mesma tree

O código anterior usava diretamente o primeiro artefacto devolvido pela pesquisa. As novas regras são:

1. Procurar apenas artefactos `staged-<tree>` correspondentes à tree pretendida.
2. Verificar tanto o indicador de expiração como a data efetiva de expiração.
3. Percorrer as páginas dos resultados; se o limite de paginação for ultrapassado, recusar uma seleção baseada em resultados incompletos.
4. Ordenar por data de criação decrescente e, em caso de empate, por ID de artefacto decrescente.
5. Aceitar apenas artefactos de uma execução de Staging concluída com sucesso e com a proveniência exigida.
6. Permitir indicar explicitamente uma execução através de `staging_run_id`.
7. Descarregar o **ID exato do artefacto selecionado**, evitando uma nova seleção ambígua pelo nome.

Os pedidos à API do GitHub têm timeout e um orçamento acumulado de consulta. Se não houver evidência suficiente, a operação termina sem publicar; não passa a usar uma imagem `latest` nem ignora as verificações.

### 10.3 Arquivo por execução para preservar a recuperação

O código organiza o arquivo da VM1 da seguinte forma; os valores entre sinais de menor/maior representam identificadores gerados nas execuções:

```text
/srv/releases/<release_id>/
├── candidate.json
├── staging-<run_id>-<attempt>.json
├── staging.json
└── staging-<run_id>-<attempt>/
    ├── candidate.json
    └── staging.json
```

Cada execução de Staging tem o seu próprio registo. Só uma execução aprovada gera o conjunto completo de recuperação e atualiza o registo aprovado no diretório principal. Uma falha posterior não substitui esse registo anteriormente aprovado.

Os ficheiros cuja evidência original deve ser preservada são escritos através de ficheiros temporários, sincronização e criação atómica do destino. Um registo imutável existente só pode voltar a ser escrito com bytes idênticos; conteúdo diferente é rejeitado. A referência ao registo aprovado mais recente admite atualização controlada.

### 10.4 Entrada de recuperação após expiração e respetivos limites

Os Workflows configuram atualmente `retention-days: 90`. A entrada `recovery_release` permite indicar explicitamente um conjunto aprovado já colocado em `/srv/releases` na máquina de destino, por exemplo no formato `r<delivery>-<attempt>/staging-<run>-<attempt>`.

Esta entrada rejeita caminhos absolutos arbitrários, `..` e desvios através de ligações simbólicas, voltando a verificar a identidade do conteúdo e a cadeia de integridade. Deployment continua depois a verificar, no GitHub, a proveniência e o sucesso das execuções de CI, Delivery e Staging.

A recuperação atual continua, por isso, dependente do GitHub: registos de origem indisponíveis ou inválidos impedem a publicação, e a imagem identificada pelo digest tem de continuar acessível. A transferência entre VM, o prazo de conservação a longo prazo e um exercício real de recuperação continuam pendentes. Não foi criado um serviço automático de sincronização de backups.

## 11. Mecanismo de deployment e rollback

A implementação anterior tentava executar a imagem antiga quando o novo serviço falhava, mas não comprovava a recuperação da saúde do serviço anterior. A nova versão de [rollout.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/rollout.py) preserva diretamente o contentor antigo, incluindo variáveis de ambiente, portas, volumes e restante configuração.

A sequência é:

1. Obter a imagem candidata e verificar a etiqueta da versão do código, o utilizador numérico não root e o hash do modelo.
2. Parar o serviço anterior apenas depois destas verificações passarem.
3. Renomear o contentor anterior para um nome de reserva exclusivo da execução, preservando a sua configuração.
4. Iniciar o novo contentor e verificar a identidade de execução e o comportamento real da API.
5. Limpar o contentor anterior parado apenas depois de o novo serviço ser validado.
6. Se a nova versão falhar, limpar o contentor candidato desta execução, restaurar o nome original do contentor anterior e iniciá-lo.
7. Confirmar que foi recuperado o mesmo contentor anterior e que a sua API está saudável.

| Resultado | Significado |
| --- | --- |
| `deployed` | O novo serviço passou as verificações de identidade e API |
| `rolled_back` | A nova versão falhou, mas o contentor original foi recuperado e passou a verificação de saúde |
| `rollback_failed` | Falhou a operação de recuperação ou a verificação de saúde posterior |
| `failed` | Falha de deployment, por exemplo numa validação anterior à paragem do serviço, ou numa primeira instalação sem versão anterior |
| `cleanup_required` | O novo serviço foi validado, mas a limpeza posterior da reserva falhou ou foi interrompida e exige intervenção |

`failed` não implica que o serviço anterior tenha sido parado: falhas ao obter a imagem ou ao validar a versão/modelo ocorrem antes dessa paragem.

A validação do novo serviço é o ponto de confirmação da máquina de estados de recuperação. Uma exceção na limpeza posterior não deve eliminar um novo serviço saudável para tentar recuperar um contentor anterior que pode já ter sido removido. A implementação protege esse caso e inclui os testes correspondentes.

Este mecanismo substitui um único contentor e permite recuperar de falhas de deployment. Não implementa publicação sem interrupção com várias instâncias; a recuperação automática de falhas como um corte de energia da máquina também não foi demonstrada nesta fase.

## 12. Problema de arranque a frio detetado no CI real

O primeiro CI do PR #10 passou os testes gerais, as verificações de Workflow e o build da imagem, mas falhou no cenário Docker de rollback bem-sucedido. O resultado efetivo foi `rollback_failed`, quando o teste esperava `rolled_back`.

A causa estava no probe injetado pelos testes: usava um prazo de 1 segundo em todos os cenários que não fossem um deployment bem-sucedido, incluindo o serviço anterior que devia recuperar normalmente. No ambiente do GitHub, reiniciar esse serviço pode demorar mais. O sucesso local anterior não demonstrava que esse prazo era fiável.

A correção alterou apenas [test_rollout_docker.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/tests/test_rollout_docker.py):

- Introduziu um atraso real de 3 segundos no arranque do serviço anterior, para cobrir explicitamente o arranque a frio.
- Manteve o prazo de 1 segundo apenas para os contentores de falha deliberadamente parados.
- Usou 20 segundos para serviços normais e para o serviço anterior recuperado.
- Manteve as exigências sobre API real, identidade do contentor anterior, variáveis de ambiente, portas e limpeza.
- Acrescentou o estado de resultado, sem dados sensíveis, às mensagens de asserção para facilitar diagnóstico.

A validação incluiu um controlo deliberadamente falhado: mantendo os 3 segundos de arranque e repondo o prazo antigo de 1 segundo, foi possível reproduzir a classificação incorreta. Com a configuração corrigida, os três cenários Docker reais passaram. As asserções de rollback foram mantidas e o prazo predefinido de 60 segundos do código de produção não foi alterado.

| Evidência | Resultado |
| --- | --- |
| [Primeiro CI do PR 40129129670](https://github.com/LAIA-Project/LAIA/actions/runs/40129129670) | Verificações gerais aprovadas; 2 cenários Docker passaram e 1 falhou |
| Controlo local: arranque de 3 segundos e prazo antigo | Falhou como esperado, reproduzindo `rollback_failed` em vez do resultado previsto |
| Exercício Docker local após correção | 3 testes aprovados, em aproximadamente 78,43 segundos |
| [CI corrigido 40130747214](https://github.com/LAIA-Project/LAIA/actions/runs/40130747214) | Todos os passos aprovados, incluindo os três cenários Docker |

## 13. Cobertura de testes e resultado final no GitHub

| Ficheiro de testes | Verificações principais |
| --- | --- |
| [test_api.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/test_api.py) | Comportamento real da API de demonstração com um modelo recém-treinado |
| [test_build_context.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/tests/test_build_context.py) | Lista de ficheiros permitidos, exclusão de ficheiros adicionais e limites dos diretórios de saída e entradas do modelo |
| [test_workflow_policies.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/tests/test_workflow_policies.py) | Permissões/local de execução dos PR, restrições de produção, identidade do código, rejeição de entradas inválidas pela CLI real de candidate e condições de carregamento dos artefactos |
| [test_release.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/tests/test_release.py) | Cadeia de registos, proveniência, paginação, ordenação, expiração, execução indicada, imutabilidade, arquivo e caminhos de recuperação |
| [test_rollout.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/tests/test_rollout.py) | Falhas de imagem/arranque, timeout/interrupção, falhas de recuperação/limpeza e preservação da configuração anterior |
| [test_runtime_workspace.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/tests/test_runtime_workspace.py) | Limites do espaço de trabalho, marcadores, ligações simbólicas, criação parcial, ferramentas em falta, falta de espaço e proteção de contentores alheios |
| [test_rollout_docker.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/tests/test_rollout_docker.py) | Substituição bem-sucedida, rollback bem-sucedido e rollback falhado com Docker real, incluindo limpeza dos recursos |

Uma versão inicial passou 24 testes em Linux, incluindo verificações de admissão em Bash/jq. Mais tarde, a lógica de validação foi centralizada nos auxiliares Python e os testes correspondentes passaram a executar a CLI Python real. Os 24 testes iniciais representam essa fase anterior, não a cobertura final.

Os logs mais recentes do GitHub mostram:

```text
Testes gerais: 79 passed, 3 skipped in 2.40s
Passo dedicado de integração Docker: 3 passed in 57.53s
```

Os 3 testes ignorados na fase geral são intencionais: a imagem de execução ainda não tinha sido construída e a variável que ativa os testes com contentores reais não estava definida. Após o build, o CI define `LAIA_ROLLOUT_TEST_IMAGE` num passo separado e executa os três testes. Todos foram efetivamente executados e aprovados nesse passo.

Os restantes passos da execução mais recente — dependências, actionlint/ShellCheck, integridade do modelo empacotado, API no contentor e limpeza — também passaram. O evento foi `pull_request`, associado ao head SHA `9530a1576e6b8781cfb4be90dacd08172c80cedf`.

## 14. Trabalho realizado na VM1

A VM1 tem o endereço `10.17.0.202`. Os resultados desta secção vêm das verificações diretas por SSH já executadas no mesmo dia, e não apenas do estado descrito em documentação.

### 14.1 Instalação do jq em falta

[Delivery 40115004958](https://github.com/LAIA-Project/LAIA/actions/runs/40115004958) falhou ao gerar o candidate com `jq: command not found`, código de saída 127. O treino e a publicação da imagem já tinham ocorrido antes dessa falha. Essa imagem publicada, por si só, não constitui uma release aceite.

Foram depois instalados `jq` e as dependências `libjq1` e `libonig5`, sem atualização geral do sistema operativo nem reinício dos Runners. O acesso às ferramentas e ao Docker foi novamente verificado com os dois utilizadores reais.

### 14.2 Validação com os utilizadores reais dos serviços

| Objeto | Resultado verificado |
| --- | --- |
| Training Runner | Serviço active/running, executado por `runner-training` |
| Staging Runner | Serviço active/running, executado por `runner-staging` |
| PATH efetivo dos serviços | Inclui os caminhos de ferramentas necessários; após instalação, ambos resolvem `/usr/bin/jq` |
| Docker | Ambos conseguem aceder ao daemon; versão observada 29.9.1 |
| Python do anfitrião | Versão observada 3.10.12; é distinta do ambiente Python fixado no contentor |
| Recursos | Docker reportou 6 CPU e aproximadamente 8 GiB de memória; cerca de 30 GiB livres na verificação de armazenamento |
| Diretório de releases | Leitura/escrita entre utilizadores e recusa de acesso a outro utilizador verificadas |
| Novo script de verificações prévias | Executado com sucesso sob as duas identidades reais dos Runners |

### 14.3 Validação independente dos componentes

Foi exportado apenas o código permitido de uma versão confirmada de `develop`. Num espaço temporário, executaram-se o treino de um modelo novo, o build com contexto independente, a validação da versão/modelo na imagem local e as verificações da API num contentor apenas de leitura, sob a identidade de Staging.

O commit usado foi `ad89dfd59c9e4a4e9e4b8f1249f3e5c0cbd637a0`, com a tree completa `558ae694cafaac8c2e080d34caa114dd2c6ab2a6`. Os contentores temporários, a imagem de teste e o diretório de trabalho foram removidos. Este exercício de componentes não publicou imagens no GHCR nem fabricou artefactos de release no GitHub.

## 15. Preparação do ambiente base da VM2

A VM2 tem o endereço `10.17.0.230` e destina-se à inferência em produção. A inspeção direta anterior à preparação confirmou acesso à máquina, 2 CPU, aproximadamente 4 GiB de memória e cerca de 15,3 GiB livres. Existia conectividade para GitHub/GHCR, mas faltavam Docker, `jq`, o utilizador de produção e os diretórios do Runner.

### 15.1 Software e configuração instalados

Foi usado o repositório apt oficial Docker stable para Ubuntu. Primeiro simulou-se a instalação e confirmou-se que apenas seriam acrescentados pacotes; depois instalaram-se as versões concretas resolvidas. Foram instalados 7 pacotes novos, sem atualizar ou remover pacotes existentes, sem atualização geral do sistema operativo e sem reiniciar a máquina.

| Pacote | Versão instalada |
| --- | --- |
| `docker-ce` | `5:29.9.2-1~ubuntu.22.04~jammy` |
| `docker-ce-cli` | `5:29.9.2-1~ubuntu.22.04~jammy` |
| `containerd.io` | `2.4.2-3~ubuntu.22.04~jammy` |
| `jq` | `1.6-2.1ubuntu3.2` |
| `acl` | `2.3.1-1` |
| Dependências | `libjq1`, `libonig5` |

Docker e containerd foram confirmados como active e enabled. Esta etapa preparou o ambiente de execução necessário; não instalou nem configurou o serviço da aplicação.

| Utilizador/caminho | Configuração |
| --- | --- |
| `runner-production` | Utilizador de sistema não root, UID observado 998; grupo principal próprio, membro adicional de `docker`, sem pertença ao grupo `sudo` |
| Shell do utilizador | `/usr/sbin/nologin` |
| `/opt/actions-production` | Propriedade do utilizador de produção, modo 0750 |
| `/opt/actions-production/_work/_temp` | Propriedade do utilizador de produção, modo 0750 |
| `/srv/releases` | Propriedade de root; ACL de utilizador e ACL predefinida permitem leitura, escrita e acesso ao utilizador de produção; restantes utilizadores sem acesso |

A pertença ao grupo Docker concede um elevado nível de controlo sobre a máquina, mesmo sem pertença ao grupo sudo. O seu uso pelos Runners deve continuar limitado a tarefas de confiança. [Documentação oficial do Docker](https://docs.docker.com/engine/install/linux-postinstall/)

### 15.2 Resultados da validação real

- O novo script de verificações prévias passou sob `runner-production`, incluindo ferramentas, Docker, diretórios de releases/temporários, espaço e inodes.
- Esse utilizador escreveu e leu um marcador num subdiretório temporário de releases; outro utilizador não conseguiu lê-lo. Marcador e diretório foram removidos.
- Foi executada a imagem base fixada sob esse utilizador, com UID 10001, sistema de ficheiros raiz apenas de leitura, sem rede e com recursos limitados; o teste passou.
- No final não ficaram contentores de teste e os diretórios de releases e temporários estavam vazios.
- Não foram encontrados serviços à escuta nas portas verificadas: 80, 443, 8000 e as portas relacionadas com a API TCP do Docker.
- A observação final indicou cerca de 14,86 GiB livres.
- A enumeração de serviços confirmou a inexistência de um serviço GitHub Actions Runner.

Assim, **a base da VM2 está preparada, mas o Production Runner ainda não está registado nem iniciado e a aplicação ainda não foi instalada**.

A verificação de rede do GHCR usou um pedido HTTPS sem autenticação e recebeu 401. Isto demonstra conectividade e TLS, mas não valida permissão de leitura de imagens privadas da aplicação. O teste Docker usou a imagem base pública de Python fixada, sem descarregar a imagem definitiva da aplicação no GHCR.

Estas configurações foram aplicadas diretamente no servidor. Não são infraestrutura automaticamente aplicada por este PR: o procedimento de preparação da VM2 não foi incluído como código-fonte, pelo que clonar o repositório não recria automaticamente o software, o utilizador ou as ACL.

### 15.3 Dois problemas de validação resolvidos durante a preparação

A verificação da simulação apt interpretou inicialmente o sufixo `[amd64]` de pacotes novos como uma versão já instalada e interrompeu o procedimento antes da instalação. Depois de confirmar que o apt indicava 0 atualizações, a expressão foi restringida ao marcador de versão antiga imediatamente a seguir ao nome do pacote. A instalação continuou mantendo a verificação efetiva de atualizações e remoções.

Na verificação final de serviços de Runner, `systemctl` devolveu um estado diferente de zero por não encontrar correspondências. Foi então enumerada a lista completa de serviços e filtrada posteriormente. Confirmaram-se 0 serviços de Runner, em conformidade com o âmbito desta etapa, que não incluía o seu registo.

## 16. Recursos temporários e verificações prévias

[runtime_workspace.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/runtime_workspace.py) gere apenas subdiretórios diretos criados pela própria tarefa e identificados por marcadores:

- Os tipos permitidos são training, staging e deployment.
- Antes de remover, verifica diretório principal, prefixo do nome, marcador, ligações simbólicas e proprietário dos ficheiros.
- Se a criação do marcador falhar, remove o diretório acabado de criar, evitando recursos incompletos.
- A limpeza de contentores verifica o nome completo e a etiqueta `laia.job`, recusando remover contentores de outras tarefas.

Os Workflows usam `always()` para agendar a limpeza. Em Staging, tenta-se limpar separadamente cada um dos dois contentores e agregam-se depois os resultados. O código não executa Docker prune global, não remove em massa releases históricas e não inicia serviços de limpeza em segundo plano.

[runner_preflight.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/runner_preflight.py) verifica as condições do servidor, sem instalar software ou aplicar reparações. Por predefinição, verifica ferramentas, acesso ao Docker, pelo menos 1 CPU/1 GiB, condições de escrita nos diretórios de releases e temporários e um mínimo de 2 GiB e 10 000 inodes livres no armazenamento relevante. Os limiares podem ser ajustados por argumentos.

Estas verificações estabelecem se o utilizador de execução tem agora as condições básicas necessárias. O dimensionamento do modelo definitivo e a instalação/ligação do GitHub Runner exigem verificações próprias.

## 17. Commits e PR criados

| Commit | Conteúdo | Estado de integração |
| --- | --- | --- |
| [`da975b4`](https://github.com/LAIA-Project/LAIA/commit/da975b4419c5d429a587fca9111b440bcddf2f62) | `fix(ci): preserve shared release directory ACL permissions` | Incluído em `develop` através do PR #9 posterior |
| [`7c7171c`](https://github.com/LAIA-Project/LAIA/commit/7c7171cc84074b821bab93f340e0682e58436d7d) | `ci: isolate Iris builds and validate trusted releases` | PR #9 integrado |
| [`ad89dfd`](https://github.com/LAIA-Project/LAIA/commit/ad89dfd59c9e4a4e9e4b8f1249f3e5c0cbd637a0) | Commit de merge do PR #9 | Estado atual de `develop` |
| [`3328d86`](https://github.com/LAIA-Project/LAIA/commit/3328d86f25df21164f41a7645e8e1e2e28b64115) | `ci: harden release selection and verified rollback` | Enviado; incluído no PR #10 aberto |
| [`9530a15`](https://github.com/LAIA-Project/LAIA/commit/9530a1576e6b8781cfb4be90dacd08172c80cedf) | `test(ci): allow cold starts during rollback checks` | Enviado; head atual do PR #10, com CI aprovado |

O [PR #9](https://github.com/LAIA-Project/LAIA/pull/9) foi integrado em `develop` por BrunoSuDu em 2026-10-24, às 17:10:25 UTC. O merge pelo próprio autor foi tratado como uma exceção única explicitamente aprovada, sem alterar permanentemente a política de revisão da equipa.

O [PR #10](https://github.com/LAIA-Project/LAIA/pull/10) continua aberto, com destino a `develop` e sem merge automático ativado. A lista de revisões consultada contém apenas uma revisão `COMMENTED` de um bot, sem `APPROVED` de outro membro. O comentário do bot não substitui a aprovação de um colega.

A descrição do PR #10 já foi atualizada com a validação do código, a correção do arranque a frio e a configuração base da VM2 realizada separadamente, explicitando que o Runner ainda não foi registado e a aplicação ainda não foi instalada.

## 18. Estado das branches, revisão e limitações atuais

| Branch | SHA consultado no GitHub | Observação |
| --- | --- | --- |
| `codex/cicd-release-hardening` | `9530a1576e6b8781cfb4be90dacd08172c80cedf` | Referência principal deste documento, já enviada |
| `develop` | `ad89dfd59c9e4a4e9e4b8f1249f3e5c0cbd637a0` | Inclui o PR #9, ainda sem o PR #10 |
| `main` | `ffb0809bb36d7f7fb8a3b2311becf7d24a1a5d1b` | Mantém os Workflows antigos da branch predefinida; não foi alterada nesta fase |

A API reportou `protected: false` em `develop` e `main`. A consulta de Rulesets devolveu uma limitação do plano para o repositório privado atual; a consulta administrativa anterior de branch protection também encontrou uma limitação de permissões da integração. A política documentada ainda não equivale a proteção imposta pelo GitHub. A disponibilidade da funcionalidade está descrita na [documentação oficial de rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets).

A política da equipa continua a exigir branch de trabalho, PR para `develop`, revisão por outro membro e CI obrigatório. O merge deve ser decidido pela completude e validação de cada PR; não exige que uma pessoa termine toda a sua responsabilidade de CI/CD num único bloco. Neste repositório, é ainda necessário confirmar os efeitos da cadeia automática antiga que pode ser acionada ao integrar em `develop`.

Nesta fase não se alteraram o plano, a visibilidade do repositório, a proteção de branches ou a branch predefinida, nem se integrou autonomamente o PR #10.

A Git tree identifica todo o conteúdo versionado. Um commit futuro com documentação, como este relatório, também altera a tree. A evidência de Staging de uma tree antiga não deve ser usada diretamente para publicar uma tree diferente; a aceitação seguinte deve corresponder à versão final revista.

## 19. Ficheiros principais e ordem de leitura

| Ordem sugerida | Ficheiro | Finalidade |
| --- | --- | --- |
| 1 | [1_ci.yml](../../.github/workflows/1_ci.yml) | Compreender o que é verificado automaticamente em cada PR |
| 2 | [Dockerfile](../../Dockerfile), [.dockerignore](../../.dockerignore), [prepare_build_context.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/prepare_build_context.py) | Compreender os ficheiros incluídos na imagem e a origem do modelo |
| 3 | [2_delivery.yml](../../.github/workflows/2_delivery.yml) | Compreender o código testado, o treino isolado e a release candidata |
| 4 | [release.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/release.py) | Compreender identidade, proveniência, seleção e recuperação |
| 5 | [3_staging.yml](../../.github/workflows/3_staging.yml), [smoke_api.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/smoke_api.py) | Compreender a validação do serviço |
| 6 | [4_deployment.yml](../../.github/workflows/4_deployment.yml), [rollout.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/rollout.py) | Compreender deployment e recuperação após falha |
| 7 | [runner_preflight.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/runner_preflight.py), [runtime_workspace.py](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/scripts/runtime_workspace.py) | Compreender condições do ambiente e limites da limpeza |
| 8 | [Testes de integração Docker](https://github.com/LAIA-Project/LAIA/blob/9530a1576e6b8781cfb4be90dacd08172c80cedf/tests/test_rollout_docker.py) e restantes testes | Verificar as implementações através de cenários normais e de falha |

A lógica de negócio de `app.py` e `train.py` da demonstração Iris não foi reescrita nesta fase, e o modelo histórico do repositório não foi substituído. Os novos testes e builds de release usam explicitamente os modelos produzidos para cada execução.

## 20. Trabalho pendente e interfaces de colaboração

### 20.1 Adaptações de código seguintes a cargo de brunodu

| Área | Implementação necessária em CI/CD | Entrega necessária dos responsáveis |
| --- | --- | --- |
| Integração do treino definitivo | Obter a versão de dados indicada, chamar o treino, verificar saídas, ajustar ambiente/recursos e empacotar o componente completo de previsão | Comando de treino executável, dependências, acesso aos dados, artefactos do modelo/pré-processamento e necessidades de recursos |
| Critérios de qualidade do modelo | Ler o relatório de avaliação e permitir a promoção apenas com os limiares acordados; interromper se faltar o relatório ou se falhar | Formato do relatório, métricas, limiares e respetiva justificação |
| Testes da API definitiva | Substituir os exemplos Iris por entradas válidas/inválidas de `/classify`, ordem em lote, registos repetidos, categorias desconhecidas e os três rótulos exigidos | Contrato, exemplos, regras de erro e interface de verificação de saúde |
| Rastreabilidade de releases | Acrescentar versão dos dados, identificação da configuração, hashes dos artefactos completos e identificação da experiência/modelo | Campos reais de versão dos sistemas de dados, modelos e rastreabilidade |
| Produção e monitorização | Configurar arranque, variáveis de ambiente/referências a credenciais, recursos e persistência; verificar saúde após deployment/recuperação e ligação à monitorização | Arranque e semântica de saúde da API; endereço de monitorização, métricas e campos de ligação entre previsões e rótulos reais |

O enunciado exige voos BTS elegíveis de 2022–2023 e informação disponível antes da partida programada. Os rótulos são `on_time` (menos de 15 minutos), `moderate_delay` (15 a menos de 60 minutos) e `severe_delay` (pelo menos 60 minutos). A implementação de dados, modelo e API terá de cumprir esses requisitos; o sucesso da demonstração Iris não os valida. Consultar o [enunciado do projeto](../assignment/mlops_project_flight.v1.1.pdf).

### 20.2 Configuração e aceitação real ainda pendentes

1. Obter a revisão exigida de outro membro para o PR #10 e decidir a integração em `develop` através do processo controlado.
2. Resolver com o administrador as condições de plano/permissões da proteção e aplicar CI obrigatório, revisões e controlo das alterações a ficheiros sensíveis.
3. Mediante aprovação específica, instalar/registar o Production Runner com o utilizador `runner-production` e a etiqueta `flight-production`, configurando o serviço e o seu arranque.
4. Definir como colocar os arquivos de confiança na VM2 e realizar um exercício de recuperação; a entrada de recuperação local existente ainda não constitui um backup entre VM.
5. Decidir em reunião a integração de `main`, a entrada em vigor dos Workflows da branch predefinida e os limites do acionamento em produção.
6. Validar a cadeia automática completa CI → Delivery → GHCR → Staging com a versão final revista do código.
7. Verificar na VM2 o deployment definitivo, o reinício e a recuperação de saúde, incluindo rollback real após falha e integração com a monitorização.

Os algoritmos do modelo, a engenharia de atributos, a lógica de negócio da API e a análise de monitorização continuam com os respetivos responsáveis. CI/CD deve consumir interfaces explícitas, verificar automaticamente, empacotar/publicar e comunicar corretamente os resultados de falha e recuperação.

## 21. Índice de evidências e âmbito de utilização

| Evidência | Conclusão suportada |
| --- | --- |
| [PR #9](https://github.com/LAIA-Project/LAIA/pull/9) | A primeira fase de reforço do build e da validação já entrou em `develop` |
| [CI de develop 40114910085](https://github.com/LAIA-Project/LAIA/actions/runs/40114910085) | O CI do push após o merge do PR #9 passou |
| [Delivery 40115004958](https://github.com/LAIA-Project/LAIA/actions/runs/40115004958) | A definição antiga falhou ao gerar candidate por falta de `jq` |
| [Staging 40115096504](https://github.com/LAIA-Project/LAIA/actions/runs/40115096504) | Foi ignorado após falha a montante; não demonstra aceitação bem-sucedida |
| [PR #10](https://github.com/LAIA-Project/LAIA/pull/10) | Alterações de seleção de releases, recuperação, verificações prévias e testes enviadas, ainda sem merge |
| [Primeiro CI do PR 40129129670](https://github.com/LAIA-Project/LAIA/actions/runs/40129129670) | O ambiente real do GitHub revelou o problema do prazo de arranque nos testes |
| [CI final do PR 40130747214](https://github.com/LAIA-Project/LAIA/actions/runs/40130747214) | Todas as verificações do PR associado a `9530a15` passaram |
| Verificações diretas na VM1 no mesmo dia | Resultados reais dos utilizadores, ACL, ferramentas e componentes Iris |
| Preparação e verificações diretas na VM2 no mesmo dia | Software, utilizador, diretórios, Docker, permissões e estado sem aplicação instalada; configuração aplicada diretamente no servidor |

Na preparação técnica deste relatório, voltaram a ser consultados o código e o estado do GitHub; não foram repetidos o treino, o build, a preparação dos servidores ou o deployment em produção. Os resultados das VM vêm das operações efetivamente executadas antes e representam verificações pontuais, não monitorização contínua. Esta tradução mantém o momento de referência e as evidências da versão original.

A [nota anterior de validação do CI](5_CI_VALIDATION_AND_COMMISSIONING.md), a [nota de permissões](../vm/4_VM1_RELEASE_PERMISSIONS_2026-10-24.md) e os planos existentes preservam o processo e as conclusões dos respetivos momentos. Algumas referências a trabalho pendente podem anteceder as verificações mais recentes deste relatório. Para avaliar a integração atual, deve considerar-se o momento explícito das evidências e o estado mais recente no GitHub e nos servidores.

Este relatório foi acrescentado separadamente e traduzido sem reescrever os registos históricos nem retomar o registo automático da conversa. A criação ou tradução do documento não autoriza commits, push, merge de PR ou deployment.
