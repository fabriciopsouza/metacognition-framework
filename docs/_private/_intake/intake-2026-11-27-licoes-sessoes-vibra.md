# Intake — lições de método de duas sessões, 27/11/2026

**Forma:** OWNER (privado, ADR-062). Só método, sem dado de negócio. Registrado no PC VBR (EAP9CQXC64).
**Pedido do dono, 27/11/2026, literal (repassado pelas duas sessões):** "os erros e aprendizados deve ser compartilhado com nossos
frameworks e repositorios: framework metacognition, Orquestrador multi ia, etc".
**Situação:** só registrado. Integração ao núcleo depende de aprovação do dono (ADR-111); nada foi alterado no framework.

## Fonte A — sessão orquestrador-multi-ia-1-b7 (entrega de dado para decisão executiva)

Fonte: `C:\Users\zdvn\orquestrador-multi-ia-1\docs\QA-E-BUSCA-DE-BUGS.md`, seção "O que a entrega de dado ensinou (27/11/2026)",
branch `docs/licoes-entrega-dado-2026-11-27`, lida em 27/11/2026. Débito correspondente: D26 em `docs\DEBITOS.md` (D25, D27 e D28
são correlatos; o D27 é o mesmo tema do item 8 da Fonte B).

| # | Lição | Regra proposta |
|---|---|---|
| A1 | Unidade presumida por coincidência numérica | Nunca inferir unidade; separar por unidade e não somar unidades diferentes |
| A2 | Número de 1 base, 1 sentido e 9 dias apresentado como da entrega toda | Todo número traz base, período e sentido; o não medido é declarado |
| A3 | Campos de grandezas diferentes tratados como iguais (achado pelo dono, não pela QA) | Antes de comparar, perguntar unidade e base de cada número; pergunta de domínio cedo |
| A4 | Export com corte tratado como período inteiro (achado pelo dono) | Conferir aviso de corte; usar só dias completos |
| A5 | Filtro de chave só numérica perdeu chaves alfanuméricas | Toda sobra de casamento de chaves é investigada antes de virar ressalva |
| A6 | Formatação aplicada ao texto inteiro | Formatar só o número |
| A7 | Marca de confiança acima da prova, inclusive no registro da biblioteca | Marca por frase sai da prova citada; registro de conhecimento passa pela mesma QA |
| Aa | Circuit breaker de 3 reprovações levou ao redesenho aprovado | Evidência de que ADR-118 funciona |
| Ab | Overwrite-guard barrou edição em arquivo não lido | Evidência de que ADR-037 funciona [INFERIDO: só no recado da sessão, sem registro na fonte] |
| Ac | Tela do mesmo sistema prova a cópia, não a regra de negócio | Regra exige segundo sistema |

Proposta da origem: checklist do autor para "número que vai a decisão", rodado antes da QA.

## Fonte B — sessão vibra-kb-rag-24 (frente G2G, report cross-IA 028)

Fonte lida: `C:\Users\zdvn\wt\vkr-frente-g2g\docs\cross-ai\reports-improve-cross-ai-028-agente-publicado-linha-de-base-e-ambiente.md`
(itens 1 a 7 ao framework; 8 e 9 ao orquestrador, o 9 também ao framework). Vai ao main do vibra-kb-rag depois da revisão.

| # | Lição | Regra proposta |
|---|---|---|
| B1 | Instrução colada à mão diferia em 6 linhas do arquivo versionado | Aplicar em plataforma externa só por script, com trava de hash e conferência por leitura |
| B2 | Falhas da versão candidata já existiam na vigente | Linha de base na versão vigente antes de corrigir; 3 rodadas por caso nas duas versões; amostra declarada; repetições arquivadas |
| B3 | Exemplo literal na instrução virou resposta | Proibir exemplo literal de entidade em instrução de agente; usar marcadores; gate textual |
| B4 | "Procure as parecidas" levou a `LIKE` | Resolução aproximada declara método, limiar e conduta para 0, 1 e N; teste dos três ramos |
| B5 | Troca de vocabulário publicada só com contagem | Ensaio de publicação lista nomes que saem, entram e mudam, com justificativa |
| B6 | Instrução geral coexistia com gate de frase literal | Instrução geral não satisfaz gate de frase literal |
| B7 | Barra invertida em heredoc virou caractere de controle num doc commitado | Gate: reprovar caractere de controle (exceto tab, LF, CR) em texto versionado |
| B9 | Gate local acusa falha por módulo opcional ausente | Classificar falta de módulo como aviso de ambiente, separado de falha de teste |

## Fonte C — sessão gui-a-35 (projeto Gui.A)

Fonte lida em 27/11/2026: `C:\Users\zdvn\gui-a\docs\licoes\2026-11-27-licoes-processo.md`, seção "Metacognition-framework" (M1 a M4;
O1 a O3 são do orquestrador).

| # | Lição | Regra proposta |
|---|---|---|
| C1 | ADR com conceito novo escrita sem ler pesquisas e ADRs do repositório dono do agente | Antes de ADR que toca artefato de outro repositório, procurar em `pesquisas/` e `docs/adr/` do dono e perguntar à sessão dona se há elicitação inicial |
| C2 | Lista de reteste digitada à mão esqueceu 9 de 31 itens; grep contou linha de ressalva | Lista e contagem saem do arquivo original por script e pela coluna de status, nunca por grep de texto livre |
| C3 | Git Bash no Windows corrompe barra invertida e acento em heredoc com python inline | Para esse texto, usar Edit/Write (mesma causa de B7 [INFERIDO pelo autor do intake; a fonte não cita B7]) |
| C4 | Biblioteca da empresa é repositório aninhado; `conhecimento.py encerramento` falhou por arquivos de outra sessão | Fato: o worktree tem de ser do repositório aninhado. Sugestão da origem: o encerramento separar arquivos desta sessão dos alheios |

## Triagem preliminar (a decidir pelo dono)

- A1–A7, Ac: fundir na Parte B do `_shared/output-format/SKILL.md` (checklist único existente) + pontos de ataque do qa-critic.
- B7, B9: candidatos a mecanismo determinístico (gate de repositório).
- B1, B2, B5: candidatos a regra de publicação/teste de agente.
- B3, B4: molde de instrução de agente.
- B6: emenda de regra de confirmação interativa (ADR-111).
- C1: emenda de file-first (traceability). C2: mesma família de A5 (contagem por script). C3 + B7: um gate de caractere de
  controle cobre o sintoma; a regra Edit/Write cobre a causa. C4: avaliar se o `tools/conhecimento.py encerramento` deve ignorar
  arquivos alheios (decisão de projeto; defeito do script não provado).
