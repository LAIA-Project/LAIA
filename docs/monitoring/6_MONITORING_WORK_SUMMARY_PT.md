# Resumo — trabalho de monitoring (Bruno)

Autor do trabalho: Bruno Su Du (GitHub `BrunoSuDu`). PRs: #24, #31, #36, #38, #39.
Resumo escrito a 7 de dezembro de 2026 a partir dos commits, PRs e registos de interação.

## Pedido ao Copilot

> Atualiza o README.md com o trabalho de monitoring do resumo abaixo e garante que tudo entra no relatório. No README, reescreve a secção "Monitoring", que está desatualizada (é anterior ao v4): arquitetura VM2 → VM3, `/classify` e `/labels` com `mode`, métricas globais, por companhia e por aeroporto de origem, drift, janelas e retenção, alertas, dashboard e links para `docs/monitoring/`. No relatório (`docs/report/`), cria uma secção de monitoring com a arquitetura, as métricas, a evidência de validação (datas e números), o incidente da mudança de IP e as limitações. Usa apenas os factos deste resumo e dos ficheiros em `docs/monitoring/`. Não inventes números nem copies os valores antigos do `0_ARCHITECTURE.md`.

## Arquitetura

- **VM2 (produção):** cada pedido/predição do `/classify` fica gravado num spool SQLite durável antes da resposta; se a gravação falhar, a API responde 503 `monitoring_unavailable`. A identidade do voo (data, companhia, nº de voo, origem, destino, hora prevista) é só metadado: não entra no modelo nem altera a resposta.
- **Envio VM2 → VM3:** shipper com HTTPS, token e CA privada (certificados por IP); entrega at-least-once, deduplicação por request ID, e o checkpoint só avança depois do ACK. Se o VM3 cair, a API continua a responder e os eventos ficam em fila.
- **VM3 (central):** ledger SQLite com `/ingest`, `/report` e `/metrics` (tokens de escrita e de leitura separados), Prometheus, Grafana, Alertmanager, blackbox (probe independente ao endpoint) e um receiver privado de notificações.
- **CI/CD:** o CI valida as regras de alerta (promtool) e arranca o stack completo num teste isolado; o Deployment prepara o runtime de monitoring no VM2, o rollout exige `ready` e `monitoring_ready`, e o alias `production` só avança se o deploy e a verificação do envio passarem.

## Leaderboard e labels atrasados

- `/classify` aceita `request_id` e `mode` (`live`/`sandbox`, `manual` por omissão), até 2000 linhas / 8 MiB; uma linha inválida recebe `on_time` como fallback em vez de rejeitar o lote.
- `/labels` (callback da leaderboard) junta labels e outcomes por `mode` + `request_id` + posição; é idempotente e responde 200 com contagens. Há também import de labels BTS (CSV/JSONL) pela identidade do voo: cancelados/desviados e voos sem predição são ignorados e reportados, e conflitos são rejeitados.
- Ledger em schema v4; o sandbox fica separado das métricas live.

## Métricas, drift e alertas

- Por modo: accuracy, macro-F1 (3 classes), matriz de confusão, recall de `severe_delay` e cobertura de labels, global, por companhia e por aeroporto de origem. Grupos pequenos ficam `insufficient_support`, com os alertas suprimidos.
- Drift: cada janela é comparada com a janela anterior do mesmo tamanho (`--baseline-previous-window`), não com os dados de treino. Usa total variation nas variáveis categóricas e na distribuição das predições, distância KS nas numéricas, e conta categorias novas face à janela anterior. São medidas descritivas, não testes estatísticos.
- Janelas: live 3 dias, sandbox 1 h, serviço 6 h; atraso dos labels em p50/p95; retenção de 30 dias (live/manual) e 24 h (sandbox).
- 13 regras de alerta, das quais 9 estão ativas: endpoint em baixo, exporters, relatório desatualizado, fallback acima de 20 %, backlog/atraso do envio VM2 → VM3 e alertas de modelo/drift do relatório. As 4 regras de host (node exporter, CPU, memória, disco) estão definidas, mas não disparam: não há node exporter instalado nos VMs e `deploy/monitoring/targets/nodes.json` está vazio. Dashboard Grafana com filtro por modo.

## Deploy e evidência

- **06/11 (#24):** VM3 comissionado (6 serviços healthy) e VM2 com spool e shipper; o nginx da produção foi corrigido (upstream 8001 → 8000, de 502 para 200). Teste cross-VM isolado: envio TLS, reenvio deduplicado, restart sem duplicar, label idempotente e escondido até à hora de disponibilidade. 7 targets up, 11 regras, dashboard com 17 painéis, alertas firing/resolved entregues ao receiver. Localmente: 492 testes passados, validação full-stack (120 predições + 120 labels atrasados → alerta por aeroporto de origem entregue) e teste com o serviço central parado (a API continuou a responder e a fila foi drenada sem duplicados).
- **08/11 (#31):** imagem de monitoring do VM2 substituída depois da reorganização dos pacotes; Deployment repetido com sucesso.
- **24/11 (#36, #38):** contrato da leaderboard, ledger v4, correções da revisão e checklist de cutover ([5_V4_CUTOVER_CHECKLIST.md](5_V4_CUTOVER_CHECKLIST.md), em chinês). 771 testes passados / 24 skipped; ruff, mypy e promtool sem erros.
- **25/11 (#39):** imagem v4 construída a partir de `ccb85f0` e carregada no VM2 e no VM3; backup do ledger v3 verificado (74 pedidos, 10 050 predições); VM3 migrado para v4, com o nginx a aceitar 16 MB; release promovida para `main` com Deployment bem-sucedido.
- **30/11 (incidente):** os VMs mudaram de IP (laia-dev `10.17.0.155`, laia-prod `10.17.0.162`, laia-monitor `10.17.0.152`). O nginx do VM2 estava em falha desde 26/11 13:08 UTC por fazer bind ao IP antigo, por isso o `/classify` não respondia na porta 80. Foi corrigido o nginx do VM2 (`/health` 200 com `monitoring_ready`), foram emitidos certificados novos com a mesma CA e foram atualizados o nginx/targets/Grafana do VM3, o `MONITOR_URL` do VM2 (shipper sem backlog), o `MLFLOW_TRACKING_URI` no GitHub e o `allowed-hosts` do MLflow no VM1. O novo `http://10.17.0.162/classify` passou no sandbox da leaderboard (`/classify` OK, `/labels` delivered).

## Limitações

- Thresholds (`deploy/monitoring/thresholds.json`) ilustrativos, ainda não calibrados.
- Sem ROC/PR: o ledger guarda classes, não probabilidades.
- O drift não tem referência dos dados de treino: só compara cada janela com a anterior.
- Sem métricas nem alertas de CPU/memória/disco dos VMs, porque o node exporter não está instalado.
- Notificações só para o receiver privado (sem email/chat).
- Imagem de monitoring construída e carregada à mão, fora do CI.
- IPs fixos nas configurações (nginx, certificados, targets): a mudança de IP deixou a produção inacessível de 26/11 a 30/11 e a recuperação foi manual.
- Não testados de forma planeada: reboot dos VMs, carga representativa e restore off-host.

## Documentação e código

- [0_ARCHITECTURE.md](0_ARCHITECTURE.md), [1_LOCAL_MONITORING.md](1_LOCAL_MONITORING.md), [2_VALIDATION.md](2_VALIDATION.md), [3_VM_DEPLOYMENT.md](3_VM_DEPLOYMENT.md), [4_VM_VALIDATION_2026-11-06.md](4_VM_VALIDATION_2026-11-06.md) e [5_V4_CUTOVER_CHECKLIST.md](5_V4_CUTOVER_CHECKLIST.md). Atenção: o `0_ARCHITECTURE.md` ainda descreve o v3, com schema 3 e janelas de 7 dias / 5 min.
- Configuração em `deploy/monitoring/`, código em `laia_flights/monitoring/` e `scripts/monitoring/`, testes em `tests/monitoring/`.
