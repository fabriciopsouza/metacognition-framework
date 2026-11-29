# Backlog — Gaps e otimizações futuras (FASE C do trabalho noturno 2026-05-27)

> Itens adiados explicitamente do intake do plano de otimização (`docs/_intake/2026-05-27-plano-otimizacao-framework.md`) e dos rounds qa-critic da v1.8.0 e v1.9.0. Cada item registra: **descrição · origem · gatilho de reativação · status atual**.
>
> Política de uso: NÃO implementar daqui sem antes (a) ter dado real de uso justificando a necessidade, OU (b) ter eval do bloco vigente pago. Régua §0 (ADR-007) aplica a cada candidato.

---

## Adversariais arquiteturais aceitos como gap (não correção; mitigação por convenção)

### A1. Race condition no `history.md` (humano vs orquestrador)
- **Origem:** qa-critic round 1 ADR-007 + qa-critic código round 1 v1.9.0 (adversarial).
- **Descrição:** o firewall declara single-writer = orquestrador (PMO), append-only, mas é **convenção textual**. Se o mantenedor edita manualmente o `history.md` por outro PC enquanto o orquestrador faz append em paralelo, há merge conflict não-gerenciado.
- **Mitigação atual:** convenção append-only com timestamp ISO por entrada; resolução via `git merge` padrão.
- **Gatilho para promover a fix técnico:** ≥2 conflitos reais observados em sessões multi-PC do mantenedor.
- **Status:** aceito como limitação conhecida.

### A2. Limite hard `N=2` no algoritmo pesquisa-cascata sem enforcement técnico
- **Origem:** qa-critic código round 1 v1.9.0 (adversarial).
- **Descrição:** o companion declara "LIMITE HARD: N=2 rodadas no máximo" mas é regra textual lida pelo agente. Um agente que não leia o companion completo pode exceder.
- **Mitigação atual:** filtro de entrada do passo 1 já rejeita carregamento indevido; ataque anti-raso obrigatório no passo 7 catalisa o fechamento.
- **Gatilho para promover a fix técnico:** caso real de loop excedendo 2 rodadas observado em campo.
- **Status:** aceito como limitação genérica de framework baseado em regras textuais (não é específico deste companion).

---

## Gaps do intake adiados (intake §3)

### G2. Orquestração multi-spec + Git Working Tree
- **Origem:** intake §3 ("adiar até necessidade comprovada + eval pago").
- **Descrição:** rodar múltiplas specs em paralelo via `git worktree`, cada uma em sub-pasta isolada.
- **Gatilho:** ≥3 specs concorrentes em um mesmo bloco de squad real (não hipotético).

### G3. Gate de análise (analyze) antes de implementar
- **Origem:** intake §3.
- **Descrição:** etapa formal de análise pós-spec e pré-implementação que valida coerência cross-arquivo.
- **Gatilho:** falha de integração entre módulos detectada pelo qa-critic ≥2× no mesmo bloco.

### G4. EARS obrigatório nas specs
- **Origem:** intake §3.
- **Descrição:** sintaxe EARS (Easy Approach to Requirements Syntax) como gate de cada requisito da spec.
- **Gatilho:** ambiguidade de requisito identificada pelo qa-critic ≥3× em specs de domínio.

### G5/G7. Regulado: Golden Datasets / OOS / freeze
- **Origem:** intake §3 ("adiar para bloco regulado").
- **Descrição:** datasets de referência imutáveis + out-of-sample tests + freeze de modelo/spec antes da produção.
- **Gatilho:** primeiro cliente farma/saúde/financeiro do framework (já anotado em `feedback_v170_template_regulado` na memória).

### G6. Flag `--quick` em comandos
- **Origem:** intake §3.
- **Descrição:** modo "rápido" que pula etapas custosas em tarefas pontuais reconhecidas.
- **Gatilho:** ≥3 vezes que o mantenedor pediu skip explícito de etapa em sessão pontual.

### G10. Model Harness Fit (guardrail)
- **Origem:** intake §3 ("adiar — 1 linha de guardrail").
- **Descrição:** verificar coerência entre o modelo escolhido e a complexidade da task antes de delegar.
- **Gatilho:** caso real onde modelo errado (sub/sobre-dimensionado) gerou retrabalho.

### R2/R4/R5. Revisões propostas pelo intake §2
- **R2:** Git Working Tree para isolamento (variante de G2).
- **R4:** Scorer-Critic-Commander — **DESCARTADO** pelo intake §3 (inflação; qa-critic já cobre).
- **R5:** Memory Flush + locking — **SIMPLIFICADO** pelo intake §3 (single-writer elimina o problema; já cobrado via ADR-007 ex-G9).

---

## Pendências documentais (não-bloqueantes)

### D1. Hook project-level project-side `inject-start-session.ps1` redundante com global
- **Origem:** ADR-006 §"Convivência com ADR-004" + qa-critic v1.8.0 C12.
- **Descrição:** após v1.8.0, hook project-level continua existindo como redundância benigna (`additionalContext` duplicado). Cleanup foi adiado para "ADR-007 candidato" — agora renomeado como **ADR-008 candidato**.
- **Gatilho:** v1.8.0 estável em ≥2 PCs (validado por commit/push de outras máquinas do mantenedor).
- **Status:** RESOLVIDO 2026-05-27 via guard em `inject-start-session.ps1` (commit `cd0bc3e`) — hook de projeto faz `exit 0` quando o global existe, preservando o caso pré-bootstrap. Gatilho antecipado por observação direta do mantenedor. NÃO virou ADR (fix trivial, §0); some assim da contenda "ADR-008 candidato" (que fica só com D2/check-execution-mode).

### D2. `check-execution-mode.ps1` permanece project-level (não promovido a global)
- **Origem:** ADR-006 §"Convivência com ADR-005".
- **Descrição:** o gate de modos do ADR-005 continua sendo hook do projeto-framework, não global. Por desenho: o gate reconfirma modo quando o **mecanismo de sync** muda, não quando o usuário abre projeto qualquer.
- **Gatilho:** caso onde o mantenedor abre projetos com mecanismos de sync independentes e precisa de reconfirmação cross-projeto.

### D3. Eval seções G/H/I em design-time
- **Origem:** intake §1.3, §6.
- **Descrição:** eval-set dos papéis está escrito mas não executado em runtime.
- **Gatilho:** intake §5.2 — "pagar a dívida de eval pendente antes de declarar qualquer bloco pronto". Próximo ciclo pago.

### D4. Cross-platform port dos hooks PowerShell
- **Origem:** ADR-001/004/005/006/007 — todos PowerShell-only.
- **Descrição:** porte `.sh` da cadeia de hooks + paridade Linux/macOS.
- **Gatilho:** mantenedor usando Linux/macOS regularmente (hoje só Windows).

---

## Débitos registrados pelo dono

### DB1. Biblioteca de artefatos reutilizáveis entre projetos (consultas, com índice semântico)
- **Situação (26/09/2026):** parte agnóstica **quitada** pelo ADR-120 (B3e do plano B3): modelo, método, verificador,
  busca única e regra global. Migrar e preencher a biblioteca de cada empresa é trabalho das sessões de domínio.
- **Origem:** pedido do dono em 26/09/2026, numa sessão de domínio: consultas a um sistema corporativo escritas,
  testadas e medidas num projeto eram reescritas do zero em outro, porque cada uma vivia só na pasta do projeto
  que a criou.
- **Descrição:** lugar único fora dos projetos, com índice (pergunta que a consulta responde, fonte, onde roda,
  última execução com evidência), regras de escrita aprendidas com erro e um dicionário semântico de tabelas e
  campos com fonte e data. O projeto referencia a biblioteca, e a biblioteca aponta para a consulta no projeto
  enquanto ela está em uso lá, sem cópia. A consulta se muda para a biblioteca quando um segundo projeto a reusa.
  Leitura obrigatória antes de escrever consulta nova.
- **Instância de domínio:** a primeira foi criada a pedido do dono em 26/09/2026, fora deste repositório. A referência
  está no execution-report privado da sessão. O núcleo não foi alterado.
- **Gatilho para promover ao núcleo:** um segundo domínio ou ferramenta reusar uma consulta pela biblioteca, ou
  uma consulta ser reescrita apesar de a biblioteca já tê-la.
- **Status:** registrado; núcleo agnóstico intocado.

---

## Princípio de uso deste backlog

1. Não promover item sem **gatilho disparado em campo** (não em hipótese).
2. Cada promoção exige **ADR próprio** + qa-critic adversarial.
3. Régua §0 aplica: o item promovido deve passar (a)(b)(c) — adição pura é rejeitada.
4. Items DESCARTADOS pelo intake (R4 acima) não são reabertos sem evidência nova contradizendo o motivo do descarte.

## Referências

- Intake: [`docs/_intake/2026-05-27-plano-otimizacao-framework.md`](../_intake/2026-05-27-plano-otimizacao-framework.md)
- ADR-006 §"Convivência com ADR-004" e §"Convivência com ADR-005"
- ADR-007 §"Pendências e follow-ups"
- WORKING-CONTEXT noturno: [`docs/_intake/WORKING-CONTEXT-2026-05-27.md`](../_intake/WORKING-CONTEXT-2026-05-27.md)

---

## Débito de comportamento do agente (26/10/2026)

### DB-26-10-A. Pergunta ao dono sobre o que já está respondido trava o trabalho
- **Descrição:** ao fechar um bloco, o agente terminou a resposta com "Sua ação: diga 'segue'" e parou, embora o dono
  tivesse ordenado, na mensagem imediatamente anterior, seguir com Opus autor e Sonnet revisor e "Siga sempre pelo
  recomendado!". A pergunta repetiu o que já estava respondido e travou a fila.
- **Fala do dono (26/10/2026, literal):** "pq pergunta o que esta respondido previamente? INCLUIR COMO DEBITO, so se a
  duvida ou clareza REALMENTE nao for suficiente, ou se ocorrer mudança de rumo, etc caso contrario NAO PODE TRAVAR O
  TRABALHO perguntando algo que JA ESTA RESPONDIDO, e logo acima."
- **Regra a incorporar:** pergunta ao dono só quando (a) a clareza realmente não basta, (b) há mudança de rumo, ou
  (c) a ação é irreversível sem recomendação clara. Ordem permanente ("siga a recomendada") ou instrução na conversa
  vale para os blocos seguintes da mesma fila: o agente executa o próximo item recomendado e informa no fechamento.
  O molde "Sua ação" do CLAUDE.md global (seção 4) não pode virar pedido de licença para o que já foi autorizado.
- **Onde mexe:** CLAUDE.md global (seção 4, fechamento; seção 6, plano aprovado), hook `resposta_executiva.py`
  (acusar "Sua ação" que repete autorização já dada na conversa), skill de orquestração.
- **Origem:** sessão de aplicação num projeto privado (referência no registro privado do mantenedor).
- **Gatilho de reativação:** imediato (ordem do dono).
- **Status:** aberto.

## Débitos de uma validação de dados com revisão multi-modelo (27/11/2026)

### DB-27-11-A. Ledger de QA grava no repositório errado
- **O que acontece:** `tools/qa_evidence.py --junction` grava em `_meta/qa/junctions/` do framework mesmo quando a sessão
  trabalha em outro repositório. Aconteceu em toda junção de uma rodada longa (mais de 5 vezes), e o agente moveu o arquivo
  à mão a cada vez.
- **Correção proposta:** gravar no repositório do artefato (raiz git do `--artefato`), com o framework só como último recurso
  e aviso visível.
- **Onde mexe:** `tools/qa_evidence.py` e seu canário.
- **Origem:** sessão de validação de dados, 27/11/2026.
- **Gatilho de reativação:** próxima sessão de melhoria do framework.
- **Status:** aberto.

### DB-27-11-B. Suíte local passa de 10 minutos e o status sai "sem saída"
- **O que acontece:** `tools/post_canary_status.py` roda a suíte inteira; com o limite padrão do shell, ela é cortada e o
  status `canarios-local` vai como `failure` "sem saída", travando o merge sem causa visível.
- **Correção proposta:** documentar a execução em segundo plano no próprio script e na mensagem de falha; distinguir "suíte
  cortada por tempo" de "suíte reprovou".
- **Onde mexe:** `tools/post_canary_status.py`, `tools/run_canaries.py`.
- **Origem:** sessão de validação de dados, 27/11/2026.
- **Gatilho de reativação:** próxima sessão de melhoria do framework.
- **Status:** aberto.

### DB-27-11-C. Prescrição do revisor é hipótese, não ordem
- **O que acontece:** uma revisão adversarial mandou trocar um filtro de data; o autor aplicou, e o confronto com a fonte
  real mostrou que a forma original estava certa. A revisão seguinte mandou outra margem, também errada.
- **Correção proposta:** na skill `qa-critic`, toda correção prescrita traz a evidência executada que a sustenta; sem ela,
  o autor testa contra a fonte antes de aplicar e registra o resultado.
- **Onde mexe:** `.agent/skills/qa-critic/SKILL.md`, `.claude/agents/qa-critic.md`.
- **Origem:** sessão de validação de dados, 27/11/2026.
- **Gatilho de reativação:** próxima sessão de melhoria do framework.
- **Status:** aberto.

### DB-27-11-D. Comparador declarou "sem divergência" sobre cobertura pequena
- **O que acontece:** um motor de confronto limitava a comparação ao trecho que a fonte trouxe e dizia "sem divergência"
  com 2% do universo comparado. Normalizador que não entende um valor devolvia vazio, e vazio dos dois lados contava como
  igual. A revisão em modelo de tier superior achou os dois furos; a de tier inferior, não.
- **Correção proposta:** na skill `validation-reporting`, cobertura (linhas fora do trecho, corte da fonte, regra sem caso)
  é saída obrigatória e impede "validado"; valor ininteligível nunca é igual a outro.
- **Onde mexe:** `_shared/validation-reporting/SKILL.md`.
- **Origem:** sessão de validação de dados, 27/11/2026.
- **Gatilho de reativação:** próxima sessão de melhoria do framework.
- **Status:** aberto.


## Lições de campo de uma sessão de aplicação (26 e 27/11/2026, anonimizadas)

> Origem: sessão de aplicação do framework num projeto privado de análise de dados, com revisão alternada entre duas
> famílias de modelo. Cada item separa observação [O] (registrada no repositório privado do projeto) de hipótese [H].
> Pedido do mantenedor: erros e aprendizados das sessões vão aos frameworks. Só o que é agnóstico de domínio.

### L1. Entrada de gerador fora do repositório quebra a reprodução em outro PC
- **Descrição:** [O] o gerador de um material dependia de um molde numa pasta pessoal sincronizada; a pasta foi reorganizada
  e a geração falhou no PC novo. Correção: molde versionado. [H] o checklist da revisão não tem item que pegue isso antes.
- **Regra a incorporar:** na skill `developer` e na revisão, "toda entrada lida pelo gerador está no repositório ou é
  declarada como dado externo com caminho por máquina".
- **Gatilho de reativação:** imediato. **Status:** aberto.

### L2. Frase causal mais forte que a evidência, achado recorrente da revisão externa
- **Descrição:** [O] em várias rodadas da mesma sessão, o revisor de outra família reprovou ou ressalvou por afirmações categóricas ("limitante só
  em X", "o acesso voltou em tal dia", "rodou por causa de Y") sustentadas só por indício. O selo de confiança no slide
  não reduziu a força da frase.
- **Regra a incorporar:** no checklist do `qa-critic`, conferir cada frase causal ou exclusiva contra a evidência citada e
  exigir a classificação ao lado da frase, não só no cabeçalho.
- **Gatilho de reativação:** imediato. **Status:** aberto.

### L3. Corrigir um artefato e esquecer os textos derivados dele
- **Descrição:** a premissa refutada saiu do material principal, mas continuava no texto pronto dos pedidos de dados e no
  e-mail aos destinatários, que alimentam o mesmo material. Achado só ao responder uma pergunta do dono.
- **Regra a incorporar:** no mapa de impacto (CLAUDE.md global, seção 7), incluir "textos prontos derivados (pedidos,
  e-mails, notas, anexos)" e buscar pela premissa antiga em todo o pacote antes de fechar.
- **Gatilho de reativação:** imediato. **Status:** aberto.

### L4. Escape de barra invertida corrompe caminho Windows sem aparecer no diff curto
- **Descrição:** [O] texto Python passado por heredoc no Git Bash chamado pelo agente chegou com barra simples onde havia
  barra dupla, e a string Python transformou `\r`, `\a` e `\v` em controle em três caminhos. [H] a camada que perdeu a
  barra não foi isolada (shell, ferramenta do agente ou o próprio literal). A varredura de bytes achou; o diff resumido não.
- **Mecanismo proposto:** hook pós-escrita que acusa `ord(c) < 32` exceto `\n` e `\t`, e `\r` fora de `\r\n`, em `.md`,
  `.py` e `.txt`, lendo os bytes antes de normalizar quebras de linha; reprodução mínima antes de atribuir a causa.
- **Gatilho de reativação:** nova ocorrência registrada no mesmo ambiente. **Status:** aberto.

### L5. Mensagem de outra sessão repassando "ordem do dono" não é aprovação do dono
- **Descrição:** uma sessão paralela repassou uma ordem do dono para todas as sessões; as decisões pendentes de regra de
  negócio continuaram com o dono até ele escrever a ordem na própria conversa, minutos depois.
- **Regra a incorporar:** repasse de outra sessão, sem fonte verificável, vale como informação; decisão pendente fecha com
  autorização verificável do dono (fala na conversa, ordem permanente registrada ou registro versionado que ele fez). Não
  conflita com DB-26-10-A: autorização já dada e verificável não se pergunta de novo.
- **Gatilho de reativação:** imediato. **Status:** aberto.

### L6. "Merge só com CI verde" sem check a esperar
- **Descrição:** o CI do projeto filtra por caminho; PR só de documentação não dispara check e a regra fica sem resposta.
- **Regra a incorporar:** conferir nas regras da branch quais checks são obrigatórios e quais workflows o diff dispara;
  check obrigatório pendente bloqueia o merge e se corrige no workflow; sem check obrigatório aplicável, registrar no PR a
  evidência (checks exigidos e saída de `gh pr checks`) antes de mesclar. Ausência de check nunca é tratada como verde.
- **Gatilho de reativação:** imediato. **Status:** aberto.

### L7. Cópia de trabalho compartilhada trocada por outra sessão
- **Descrição:** a cópia local de um repositório de conhecimento estava, no meio da sessão, numa branch de outra sessão;
  um commit ali teria ido para a branch errada. Correção: worktree próprio em todo repositório tocado, não só no principal.
- **Regra a incorporar:** antes de cada commit, conferir a branch; escrever sempre em worktree próprio quando houver
  sessões paralelas na mesma máquina.
- **Gatilho de reativação:** imediato. **Status:** aberto.

### L8. Gestão do trabalho do dia a dia com várias frentes e sessões em paralelo
- **Descrição:** [O] numa sessão de aplicação (28/11/2026), cerca de 17 frentes estavam abertas e 8 sessões vivas na mesma
  máquina; quase toda frente terminava na mesma fila, o teste ou a decisão do dono (5 testes e cerca de 8 decisões em
  espera). O dono relatou não saber para qual frente olhar. [H] o gargalo é a atenção do dono, não a capacidade dos agentes:
  abrir mais frentes alonga o prazo de cada uma sem aumentar a vazão.
- **Mecanismo proposto (Kanban com limite de trabalho em andamento):**
  1. painel único de frentes gerado por script (handoffs, quadro de coordenação, PRs abertos): trilha, coluna, sessão dona,
     próximo passo e link; o ponteiro de handoff volta a ser só ponteiro;
  2. colunas Fila · Em construção · Aguarda dono · Publicado · Congelado, com no máximo 3 itens em construção e 4 aguardando o
     dono; o boot avisa quando o limite passa;
  3. trilha × sessão: a trilha dura e fica registrada no repositório; a sessão é descartável e encerra no fim do bloco (PR,
     merge, handoff);
  4. fechar antes de abrir: item perto do fim tem prioridade sobre trabalho novo; melhoria de item entregue vai para a fila;
  5. teste do dono por amostragem quando o teste automatizado já repetiu os casos (3 repetições): 5 ou 6 casos de aceite;
     checklist completo só em mudança de regra em ambiente regulado;
  6. janela do dono: uma página diária com a fila de testes e decisões de todas as frentes, em ordem, com link, texto exato
     a colar e onde devolver o resultado;
  7. o mesmo painel alimenta o status report semanal e a skill `painel-status`.
- **Origem:** pedido do dono em 28/11/2026, para valer no framework e no orquestrador ("integrar o método ao framework e ao
  orquestrador, como backlog, para organizar as tarefas do dia a dia"). Par no orquestrador: débito D45.
- **Gatilho de reativação:** imediato. **Status:** aberto.
