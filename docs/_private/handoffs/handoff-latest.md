# Handoff — v1.91.0 · 2026-11-20T20:42:34-03:00 · papel-alvo: developer

> Pacote P14 (ADR-012) gerado DETERMINISTICAMENTE do estado do repo por `tools/handoff.py` (ADR-076).
> Teste binario (P14): a proxima sessao comeca SEM perguntar nada de volta?

## [modelo sugerido] (regra papel+risco — ADR-076)
- **Proxima sessao: `claude-fable-5-2`** (fable). Motivo: alto-risco/regulado/irreversivel -> tier max (fable) + gate humano (HITL).

## [modo] analise de dados (ADR-134)
- **Modo vigente na proxima sessao:** acompanhado (sessao nova comeca acompanhada; ADR-134)
- **Sessao de origem:** acompanhado (padrao, sem ordem de autonomo)
- Tarefa com dado: carregar a skill `analise-dados` e gravar a linha de modo no diario da analise.

## [P14] Artefato consumivel — com versao
- Repo na versao **v1.91.0** (topo do CHANGELOG). Branch `main` @ `fee64ca`.

## [P14] Localizacao
- origin: https://github.com/fabriciopsouza/metacognition-framework
- branch/commit: `main` @ `fee64ca` · (sem PR aberto para esta branch)
- raiz absoluta desta copia: `C:\Users\fabriciosouza\metacognition-framework` (paths relativos abaixo ancoram AQUI)

## [P14] Acesso
- Nao-protegido (recovery = conta GitHub): 9 commit(s) NAO-pushado(s), 1 arquivo(s) nao-commitado(s)

## [P14] Prompt pronto-para-colar
- **Papel:** developer · **Modelo:** `claude-fable-5-2`
- **Objetivo (do 'Proximo passo'):** B3a-2, planilhas de confirmação e de verificação. Depende das decisões 1 a 3 do dono sobre a
- **Produz/decide:** execute o objetivo acima ate o criterio de aceite citado; rode `tools/run_canaries.py` antes de fechar.

## [P14] Pendencias e premissas herdadas
- (em aberto) **Pedido novo chegando no meio do trabalho deve ir para uma FILA ESCRITA, nao para a memoria do
- (em aberto) **REFORÇADO PELO DONO EM 21/08/2026, terceira vez:** *"este deve ser o comportamento em TODOS
- (em aberto) **PRIORIDADE MÁXIMA DO PRÓXIMO BLOCO — o squad e a crítica adversarial não são determinísticos
- (em aberto) **Quitação do override da régua §0 do ADR-102** (aberto em 13/08/2026): o padrão documental
- (em aberto) **[2026-08-07] Débitos de fechamento do bloco v1.77.0 — 3 achados, NADA aplicado.** Handoff completo (com comando de re-validação e predicado "aplicar SÓ SE" po
- (em aberto) **ADR-097 itens 4 e 5 do §Mecanismo** (aberto em 16/08/2026, ao aceitar o ADR): a camada-mestra

## Extensoes (ADR-016 — evita re-derivar)
- **5 arquivos mais recentes:**
  1. .claude/settings.nonadmin.json
  2. CHANGELOG.md
  3. _meta/qa/adr-047-emenda1-bootstrap-preserva-settings.json
  4. _meta/qa/adr-047-emenda1-bootstrap-preserva-settings.md
  5. behaviors/manifest.json
