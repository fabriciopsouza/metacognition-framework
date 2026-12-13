# Especificação: skill pacote-publicacao, kit de geradores e perfil do publicador

Tarefa T-20261212-2339 (orquestrador multi-IA) · versão 9 · 13/12/2026 · faixa F2 (rota: risco irreversível por sinal de
nome; gate humano antes do merge) · autor Claude Opus 5.5.

Momento 1: r1 Codex REPROVADO (24 achados); r2 Sonnet REPROVADO (11); r3 Codex REPROVADO (18). Depois da 3ª reprovação:
porta do consultor tentada, `negado: teto semanal atingido (12); acao: teto: seguir sem conselho e registrar; esperar a
janela de 7 dias ou decisao do dono`. Redesenho (regra do dono: 3 reprovações exigem redesenho ou decisão; ordem do dono de
01/12/2026 autoriza mais rodadas): esta v4 separa a prova do mecanismo (CI, dado fictício, binária) da prova no pacote real
(local), e classifica cada regra em ESTÁTICO, EVIDÊNCIA ou HUMANO, sem prometer semântica por heurística. r4 Sonnet
REPROVADO (0 altos, 6 médios, 4 baixos; recomendação da QA: "só uma v5 pontual"); a v5 tratou os 10. r5 Codex REPROVADO (2 altos, 6 médios, 2 baixos; recomendação: "v6 pontual"); esta v6 trata os 10.
Se a r6 reprovar, o laço para e vai ao dono (3 reprovações depois do redesenho). r6 Sonnet REPROVADO (1 alto, 2
médios, 5 baixos). Laço parado e decisão levada ao dono; aplicada a ordem permanente dele ("seguir recomendado sempre",
06/12/2026; 07/12/2026: com a trava de rodadas disparada, redesenhar pela opção de menor risco e seguir com uma rodada
nova, sem perguntar): D-12 = v7 pontual e uma última rodada (r7 Codex); se ela deixar só médio ou baixo, a construção
segue e os achados viram checklist do momento 3. r7 Codex REPROVADO (2 altos, 5 médios, 2 baixos, todos pontuais;
"não recomendo redesenho"). D-13, pela mesma ordem permanente (menor risco e seguir): os 9 tratados nesta v8, no código e
no canário (91 verificações); a construção segue e a revisão do momento 3 (Codex e Sonnet, revisor novo, com o código) fecha
o que restar, sem nova rodada só da especificação.

Momento 3 (código): pré-revisão Codex e edge-case-hunter Sonnet aplicados; r1 Codex REPROVADO (13 altos), r2 Sonnet REPROVADO
(2 altos), r3 Codex REPROVADO (11 altos, quase todos contornos da análise de SQL por expressão regular). D-14, pela ordem
permanente do dono (trava de rodadas disparada: redesenhar pela opção de menor risco e seguir): a análise de SQL passa a
ser léxica e única (tokenizador com texto, comentário, crase e profundidade de parênteses), usada na detecção de `;`, no
inventário de leituras (só fontes da cláusula FROM de uma consulta, com apelidos do escopo) e na detecção de filtro ou CASE
constante; o que segue semântico (junção identidade, tautologia que depende de coluna) é HUMANO declarado. Destino intacto
passa a ser provado script a script. r4 Sonnet REPROVADO (3 altos) e r5 Codex REPROVADO (5 altos), contornos menores a cada
rodada. D-15, pela mesma ordem: gramática de SQL fechada e conservadora (o que o tokenizador não garante entender reprova:
aspas triplas reconhecidas, crase com escape recusada, pipe recusado, fonte entre parênteses só com SELECT ou WITH, apelido
por ramo de consulta composta, caminho de coluna só com duas partes); identidades óbvias (IF ou CASE de resultados iguais,
UNNEST de array constante) não contam como transformação; identidade construída de propósito por quem escreve o manifesto é
limite HUMANO, coberto pela prova da regra (verificação que bloqueia, com sabotagem executada). r6 Sonnet REPROVADO (1 alto:
comentário de linha terminado em \r; 1 médio: FROM sem SELECT depois de WITH), recomendação "corrigir sem redesenho":
corrigidos com teste; CASE sem ELSE passa a contar o NULL implícito; limites declarados: array dentro de STRUCT se lê com
UNNEST (caminho de três partes é leitura), nome de função conta como coluna em UNNEST. r7 Codex REPROVADO (1 alto: subconsulta de fonte herdava apelido lateral;
2 médios: FROM de EXTRACT com WEEK(MONDAY) e FROM sem SELECT no início de escopo), corrigidos com teste. r8 Sonnet REPROVADO (1 médio: FROM de função por lista negra), corrigido por lista
branca, com teste. r9 Codex REPROVADO (4 altos: tabela alheia no próprio dataset, campo homônimo de palavra-chave
depois de ponto, gravação por hard link), corrigidos com teste. r10 Sonnet REPROVADO (2 altos: `delete` sem ponto e
literal `1.` antes de FROM), corrigidos com teste por classe (palavras não reservadas e literais antes de FROM e JOIN). r11 Codex REPROVADO (1 alto: CTE
global; 2 médios), corrigidos com teste: CTE por escopo. r12 Sonnet REPROVADO (1 médio: CTE valia no próprio corpo), corrigido: CTE só
depois do corpo e só na lista WITH; tabela temporária só depois do ';'; CTE recursiva não suportada (declarado). r13 Codex REPROVADO (2 altos de visibilidade de apelido, 1 médio de teste),
corrigidos com teste. D-16, pela opção de
menor risco, fecha a classe de visibilidade de apelidos (r4, r5, r7, r13): todo nome com ponto em posição de fonte é tabela;
array de coluna se lê só com UNNEST(...) (falso positivo possível em SQL válido, do lado seguro, com remédio declarado na
SKILL.md); com ela, o rastreio de apelidos saiu do kit. r14 Sonnet: nenhum dano real; só código morto de apelido (médio),
removido sem mudança de comportamento. r15 Codex: remoção sem regressão; 4 altos novos fora do inventário de
leituras (CTE não usada, categorias e regra por forma, tipo físico diferente de BASE TABLE, SQL em evidências), corrigidos com
teste. r16 Sonnet REPROVADO (1 alto: a CTE não usada era detectada pela contagem do nome, contornável com apelido
homônimo), corrigido: resolução de fonte com grafo de uso por declaração (CTE interna homônima não marca a externa; CTE
usada só por CTE não usada não conta); expressão de destruição sem uso removida. r17 Codex REPROVADO (1 alto: janela em CTE descartada pela principal passava na R1; 1 médio: A1a classificava `evidencias/**` como `nao_regerado` depois de copiá-las, divergente da política executada, que as tem como `identico`; 1 baixo: teste do grafo indireto). Terceira reprovação seguida: redesenho D-17; A1a corrigido no texto; grafo conferido direto no canário. r18 Sonnet APROVADO COM RESSALVAS (3 baixos de texto: junção com CTE de coluna descartada no limite humano da R1; SKILL.md alinhada ao D-17; consulta principal entre parênteses declarada como falso positivo), aplicadas.

Bloco D-19 (13/12/2026, depois do merge do PR #240): rastreio de tabelas do GCP, regra do dono para toda tabela localizada (documentar,
validar, registrar, pipeline a ser agendada e GAPS), recebida da coordenação das sessões; desenho na seção 4.5, prova no A6.
D-18 é a decisão do perfil, registrada na biblioteca do cliente. Rodadas deste bloco: seção 10, parágrafo D-19.

## 1. Objetivo

Um agente monta, confere e entrega o pacote de objetos de dados que um terceiro (o publicador) publica na camada final
(Refined) do cliente, sem repetir os erros já vividos: réplica da camada anterior, critério do publicador lido depois do
envio, chave fora do padrão, rótulo copiado, origem em view, carga sem asserção, verificação sem sabotagem, decisão
empurrada ao publicador.

## 2. Fontes (lidas em 12 e 13/12/2026)

Caminhos e nomes do cliente ficam no repositório do pacote de referência e na biblioteca do cliente (isolamento).

| Fonte | O que deu |
|---|---|
| Orientações do cliente para pacote ao publicador, v1.3 (R1 a R18 com "como conferir"; seção 3: registrar na ET o resultado de cada regra) | perfil; matriz da seção 5 |
| Aprendizados da migração de fontes, seções 1, 3 (fase 5, passos 19 a 22) e 4.6 a 4.9 | fases da skill; piso do kit (seção 4.2) |
| Revisão do pacote v1 contra os 8 critérios do publicador | origem de cada regra |
| Pacote de referência v2, commit `db0f6ea` do repositório dele, e o gerador de referência (562 linhas) | estrutura dos SQL; prova A1 |
| Evidências do dev do pacote de referência (JSON), em sete estruturas de valor: lista de códigos que reprovaram; mapa código → PASSA/FALHA/INFORMA; objeto `{erro: "ABORTA...", tabela_intacta: true}`; texto `"ABORTA: ..."`; booleano de objeto alheio intacto; objeto `{A: ação, B: ação}`; ação em texto (`"CARREGAR"`). Nenhuma registra hash do script executado | leitores da seção 4.3 e limite do nível EVIDÊNCIA |
| Moldes ET e EF do cliente (títulos de nível 1 lidos do docx em 13/12/2026) e a ET e a EF do pacote de referência (títulos medidos: a ET usa variantes e uma seção a mais) | `molde` do perfil com variantes e seções extras permitidas |
| IA consultora do cliente (12/12/2026; trecho conferido: guia de arquitetura, p. 180 e 181) | `management` com traço; valores organizacionais só pelo cadastro oficial de pessoas |
| Linha de base (12/12/2026): o gerador de referência reproduz os 21 arquivos gerados, iguais ao blob do `db0f6ea` | A1 lê blobs do git |
| Regra permanente do dono (checklist que pessoas executam: xlsx no molde da Parte C) e `tools/runbook_analise.py` (só as fases do CRISP) | checklist na fase "6 Implantação" |
| Regra 13 do dono (código no assunto; corpo termina com `Código: <código> · Projeto <nome>`) | verificador do e-mail |

## 3. Entregas, repositórios e lista fechada

| Repositório (branch) | Arquivos |
|---|---|
| metacognition-framework (`construcao/T-20261212-2339-pacote-publicacao`) | novos: `.agent/skills/pacote-publicacao/SKILL.md`, `.agent/skills/pacote-publicacao/kit/pacote.py`, `tools/test_pacote_publicacao.py`, `tools/fixtures/pacote_publicacao/manifesto.json`, `tools/fixtures/pacote_publicacao/perfil.json`, `tools/fixtures/pacote_publicacao/evidencias.json`, esta especificação; modificados: `capabilities.json`, `CAPABILITIES.md` (gerado), `CHANGELOG.md` |
| biblioteca do cliente (branch própria `registro/2026-12-12-perfil-publicador-<slug>`) | `governanca/perfil-publicador-<slug>.json`; entrada GOV-05 em `governanca/padroes-arquitetura-dados-e-documentacao.md`; linha no `README.md` |
| pacote de referência (branch própria) | `manifesto/manifesto.json`, `manifesto/A1-POLITICA.json`, `manifesto/A1-RESULTADO.md`; só acréscimo |

O teto de 3 a 6 arquivos é da regra 1 do orquestrador para as histórias dele; aqui 10 no framework, declarado (kit sem
canário não se prova; skill sem kit não executa). Nenhum token real do cliente entra no framework.

## 4. Desenho

### 4.1 Manifesto do objeto (JSON, versão 1)

Fonte única do pacote; o kit não tem regra de negócio. Família de saída → entrada:

| Saída | Entradas |
|---|---|
| SQL do dataset | `pacote` (código, versão, marca, `codigo_projeto`, `nome_projeto`), `ambientes`, `dataset`, `rotulos`; perfil `publicador.nome` e `plataforma.regiao` |
| SQL do objeto (forma A view, forma B tabela; `formas` escolhe) | `objeto`, `colunas`, `regra_sql` (marcadores `{origem}` e `{colunas}`) |
| SQL da tabela de conferência e da conferência por forma | `conferencia` (tabela, prefixo, descrição, CTEs, verificações com código, formas, tipo, textos, condição, modo, `categoria`; contrato por forma, lista independente; o kit recusa divergência), `impressao_sql` |
| carga (forma B) | `colunas_grao`, `chaves_origem_sql`, `regra_sql`, `carga` |
| disparo por forma, P0 | `impressao_sql`, `origens`, `prerequisito` |
| DE-PARA (md e csv) | `colunas`, `fora`, `de_para` |
| documentos | `documentos[arquivo]` = blocos `{"texto": ...}` (prosa autoral) e `{"gerado": <tipo>}` |
| checklist de envio (JSON e xlsx) | `pacote`; perfil `publicador` |
| verificador | `origens[].documentacao`, `origens[].validacao`, `origens[].registro` e `lacunas` (4.5); `produto`, `medicoes`, `rotulos.conferencia`, `orquestracao`, `frescor`, `provas`, `sabotagens`, `conferencias_manuais`, `desvios`, `papeis` (qual arquivo é README, ET, EF, AVISO, aceite), `email` (caminho do e-mail), `objeto.alias_linha` (apelido da linha escolhida na janela), `perfil` (slug, versão e caminho gravados pelo `iniciar`) |

Blocos gerados e onde são obrigatórios (o `verificar` regera cada bloco do manifesto e reprova bloco ausente ou diferente do
regerado, o que impede bloco congelado):

| Tipo | Conteúdo | Obrigatório em |
|---|---|---|
| `verificacoes` | código (ou faixa), o que confere, formas, esperado; F1 e COB com o tamanho do contrato | README, EF |
| `sabotagens` | verificações cobertas (códigos da entrada, faixa declarada vira "X a Y"), mutação, resultado, referência | aceite |
| `rotulos` | chave, valor, fonte, data e evidência da conferência no cadastro | ET |
| `colunas` | nome, tipo e descrição | AVISO |
| `conformidade` | resultado de cada regra do perfil (id, nível, resultado, evidência); gravado por `verificar --gravar-et`; o `verificar` reprova o bloco desatualizado | ET |

### 4.2 Perfil do publicador (JSON, versão 1)

Lido pelo kit e pela skill, nunca copiado para eles. Blocos: `versao`; `publicador` (nome, slug, papel); `regras` (id,
texto, origem, como conferir, `verificadores` com parâmetros, `nivel`: ESTÁTICO, EVIDÊNCIA ou HUMANO, `admite_desvio`,
`prova_no_publicador`); `nomes`; `rotulos` (obrigatórios, com traço, de cadastro, fonte); `molde` (caminho e títulos de
nível 1 da ET e da EF, variantes aceitas por título, seções extras permitidas); `frescor`; `comunicacao` (frases
proibidas com `{publicador}`; marcadores do e-mail: linha de assunto, separador do corpo); `plataforma`; `gatilhos`.

Validação do perfil pelo kit (rc 2 se reprovar): `versao` e `publicador.slug` presentes; `regras` não vazia; ids únicos;
cada regra com ao menos um verificador; `falhas` lista ids de regra do perfil; verificador conhecido ou `manual`; parâmetros obrigatórios de cada verificador
presentes. Piso do kit (lições dos aprendizados, independente do publicador): o perfil tem de usar `produto_declarado`,
`sem_replica`, `origem_tabela_fisica`, `descricao_colunas`, `rotulos`, `carga_assert`, `contrato_codigos`, `guarda_objeto`,
`sabotagem_por_verificacao`, `email_codigo`, `checklist_envio`, `pk_sufixo`, `sem_decisao_do_publicador` e `sql_regerado`;
faltando um, rc 2 com "perfil sem o piso".

### 4.3 Kit `pacote.py` (biblioteca padrão; BigQuery é a única plataforma, limite declarado)

| Comando | Faz | Saída |
|---|---|---|
| `iniciar <projeto-alvo> <objeto> --biblioteca <raiz> --publicador <slug>` | entrada da skill: resolve e valida o perfil; cria `<projeto-alvo>/<objeto>/manifesto.json` mínimo (ou lê o existente) e grava nele `perfil` (caminho e versão); imprime as fases (a) a (h) | rc 0; rc 2 com "biblioteca não encontrada", "perfil ausente: perguntar ao dono" ou "perfil inválido" |
| `resolver-perfil --biblioteca <raiz> --publicador <slug>` | acha `governanca/perfil-publicador-<slug>.json` e valida | caminho e versão; rc 2 como acima |
| `gerar <manifesto> <saida> (--perfil \| --biblioteca --publicador)` | SQL, carga, disparos, P0, DE-PARA, documentos, cópia do manifesto, `checklist-envio.json` e o xlsx dele (por `tools/runbook_analise.py gerar` e `conferir` do framework; sem openpyxl, rc 2) | rc 0; recusa saída não vazia |
| `medir-sql <manifesto> [--ambiente]` | SQL de medição: tipo físico, linhas, carimbo máximo por dia, nulos e repetição da chave natural | texto SQL; o resultado volta em `medicoes` com conta (papel), ambiente, data, consulta e resultado |
| `verificar <pacote> (--perfil \| --biblioteca --publicador) [--gravar-et]` | lê o `manifesto.json` do pacote (com as provas e os hashes) e roda cada regra do perfil | JSON por regra: nível, resultado (PASSA, FALHA, PENDENTE_PUBLICADOR, PASSA_COM_DESVIO, PASSA_HISTORICO), motivo; `falhas` = ids em FALHA, `historicas` = ids em PASSA_HISTORICO; rc 1 se houver FALHA ou PASSA_HISTORICO (bloqueia o envio) |
| `hash <arquivo>` | sha256 do SQL executado, para a entrada da prova no `manifesto.json` do pacote, gravado no momento da execução | texto |
| `comparar --gerado <pasta> --git <repo> --ref <commit> --politica <json>` | inventário fechado: blobs do commit ∪ arquivos gerados; classe por caminho | rc 0 só se todo caminho tem classe e a cumpre |

Semântica das classes da política: `identico` (bytes iguais); `identico_salvo` (lista de trocas literais `[de, para, n]`;
cada `de` ocorre exatamente `n` vezes no original; aplicadas, bytes iguais); `secoes` (mesmos títulos na mesma ordem,
salvo as seções novas listadas, que só podem existir no gerado; seções listadas em `livres` podem diferir; o resto, bytes
iguais); `nao_regerado` (existe no original e não existe no gerado; cópia no gerado reprova); `novo` (só no gerado).

Evidências (`provas` e `sabotagens`): cada entrada tem `caso` (único no pacote), `forma`, `script` (caminho do SQL do
pacote que a execução usou; tem de existir), `mutacao`, `arquivo` (JSON do pacote), `chave` e `leitor`. A mesma chave de
arquivo não prova dois casos. Leitores: `lista_codigos` (lista; passa se contém o código), `mapa_status` (mapa; passa se o
código está `FALHA`), `erro_aborta` (objeto; `erro` começa por `ABORTA`, contém o trecho esperado do caso e
`tabela_intacta` é verdadeiro), `texto_aborta` (texto que começa por `ABORTA`), `verdadeiro` (booleano verdadeiro, para
"objeto alheio intacto"), `acao_por_forma` (objeto `{A, B}`) e `acao` (texto), estes dois com a ação esperada fixada pelo kit
por ramo (ramos 1 a 6 → `CARREGAR` na B e `CONFERIR` na A; ramo 0, normal → `AGUARDAR`). Trecho esperado de cada caso da
carga, fixado pelo kit porque as mensagens do `ASSERT` são do kit: chave repetida → "chave repetida ou nula"; chave trocada
→ "chaves diferentes das da origem"; origem vazia → "origem vazia" ou "chaves diferentes das da origem" (regra que agrega
sem grupo devolve uma linha com a origem vazia; quem aborta é o `ASSERT` do conjunto de chaves; contraexemplo no CI). Arquivo ou chave ausente, tipo de valor errado ou leitor
desconhecido: FALHA. Script admissível por obrigação (normalizado entre `dev` e `prd`): carga → a carga da forma B; disparo → o
disparo de cada forma da prova (`acao` vale para uma forma só); sabotagem → a conferência da forma da prova; guarda → o
próprio script alterador. Matriz obrigação × leitores aceitos: R14 carga → `erro_aborta`; R16 disparo → `acao_por_forma` ou
`acao`; R17 guarda → `texto_aborta`, `erro_aborta` ou `verdadeiro` (este só para "objeto alheio intacto", junto de uma prova
`ABORTA` do mesmo script); R18 sabotagem → `lista_codigos` ou `mapa_status`; leitor fora da matriz da obrigação: FALHA.

Prova nova (de pacote que o kit gerou) traz `sha256` do SQL executado, igual ao sha256 do `script` no pacote; diferente ou
ausente: FALHA. Prova histórica sem hash só é aceita com `historica: true` e com `pacote.historico_de: <commit>` no
manifesto (pacote anterior ao kit, regerado para prova); sem esse campo, FALHA. A regra que depende dela sai como
PASSA_HISTORICO no relatório local (A2-l), nunca como PASSA; no CI as provas do fixture levam hash e uma delas é testada
com o SQL alterado depois da execução (reprova). Nível EVIDÊNCIA = consistência de forma e de vínculo (caso, forma,
script, hash, arquivo, chave, valor esperado), não autenticidade: o JSON histórico não traz hash do script (o vínculo é o caminho do script, normalizado entre
`dev` e `prd`, e o commit em que os dois estão), e `medicoes`, `script`, `mutacao` e `desvios` são texto do agente: limite
HUMANO declarado, com o passo 3 da checklist (remedir na data do envio) como controle.

Perfil em uso: o `iniciar` grava no manifesto `perfil` (slug, versão e sha256 do conteúdo). O `gerar` e o `verificar`
recusam com rc 2 manifesto sem `perfil` e perfil lido com slug, versão ou sha256 diferentes do gravado (troca de critério
com a mesma versão reprova); trocar de perfil exige rodar `iniciar` de novo, o que fica registrado no manifesto.

Vocabulário do protocolo do kit (D-11): `COB`, `F1`, os resultados `PASSA`, `FALHA` e `INFORMA`, as ações `CARREGAR`,
`CONFERIR` e `AGUARDAR`, a palavra `ABORTA` e os seis ramos do disparo são convenção do kit (o mecanismo de conferência e de
disparo que ele gera), não regra de negócio de um objeto nem critério de um publicador; ficam no kit e na SKILL.md.

Desvio: só em regra com `admite_desvio`; exige decisão literal do solicitante, data dd/mm/aaaa e o texto da decisão presente
na ET; troca a FALHA por PASSA_COM_DESVIO, listado. Sem data, sem o texto na ET ou em regra que não admite: FALHA.

### 4.4 Skill (fases)

Gatilhos na descrição: "pacote de publicação", "montar pacote para o publicador", "pacote para o publicador <nome>".
Comando de entrada: `/pacote-publicacao <projeto-alvo> <objeto>` → `pacote.py iniciar`. O gatilho literal com o nome do
publicador é regra local do dono (D-09).

| Fase | Faz | Avança quando |
|---|---|---|
| (a) | resolver a empresa pela biblioteca (regra 9 do dono; sem resolução, perguntar e parar); `iniciar` | `iniciar` rc 0 |
| (b) | ler os critérios no perfil; critério novo fora do perfil vai à sessão dona da biblioteca antes de desenhar | nenhum critério conhecido fora do perfil |
| (c) | produto, grão, regra e consumo; sem regra, só com exceção decidida pelo solicitante (R1) | `produto` completo |
| (d) | `medir-sql`; tipo físico em produção pela conta publicadora (medição ou P0); documentar, validar e registrar cada origem e cada auxiliar (4.5) | `medicoes` e os três blocos de cada tabela preenchidos |
| (e) | manifesto e `gerar` (inclui o xlsx da checklist) | rc 0 |
| (f) | carga, conferência e uma sabotagem por verificação com FALHA possível, executadas no desenvolvimento do projeto alvo pela regra dele; evidências no pacote | `provas` e `sabotagens` preenchidas |
| (g) | e-mail curto com código: o solicitante decide, o publicador publica, pergunta só de fato; `verificar --gravar-et` | `verificar` rc 0 (nem FALHA nem PASSA_HISTORICO, nem FALHA em `rastreio_tabelas`) |
| (h) | checklist de envio preenchida pelo dono; envio só com frase literal do dono | passo de autorização marcado Feito |

Passos da checklist (fixos no kit, nesta ordem; responsável; evidência; bloqueio): 1 VERIFICAR O PACOTE (agente; `verificar`
rc 0, falhas e históricas vazias; bloqueia os seguintes); 2 CONFERIR AS PENDÊNCIAS DECLARADAS (agente; cada uma com dono e prazo); 3
REMEDIR OS NÚMEROS DO ENVIO (agente; números com a data do envio); 4 REVISAR O E-MAIL (dono; código e pergunta só de fato); 5
OBTER A AUTORIZAÇÃO DO DONO (dono; frase literal registrada; bloqueia o 6); 6 ENVIAR O E-MAIL (dono); 7 REGISTRAR O ENVIO
(agente; linha no registro de envio com o código).

### 4.5 Rastreio de tabelas do GCP (regra do dono de 13/12/2026; D-19)

Obrigação do dono em todo trabalho com dado do GCP: toda tabela localizada é documentada, validada e registrada, e
produz-se a pipeline a ser agendada, apontando para os dados do GCP e apontando os GAPS e necessidades, na hora ou, no
máximo, ao final do trabalho. O GAP explica o que falta; não dispensa nenhum dos quatro passos. No pacote, a regra é do
kit, não do perfil do publicador, e sai no JSON do `verificar` como `rastreio_tabelas`: resultado, motivo, uma linha por
tabela (tabela · documentado (onde) · validado (veredito) · registrado (onde) · pipeline (objeto) · GAPS e necessidades) e
`gaps_pacote`. A tabela de rastreio vai à saída ao dono e ao PR ou handoff do trabalho (SKILL.md, regra 7 e saída).

| Passo | Onde no manifesto | O kit confere (forma e vínculo; o conteúdo fica com o humano, regra 3 da skill) |
|---|---|---|
| alcance | `origens`, `auxiliares` (tabelas localizadas que o pacote não lê, como a da referência), `rastreio`, `medicoes` e as leituras dos SQL | todo SQL do pacote tem ambiente reconhecido (sufixo `.prd.sql` ou `.dev.sql`, em minúsculas, de ambiente declarado; o P0 conta como produção), e SQL sem ambiente reprova; toda tabela lida pelos SQL de produção e de desenvolvimento está em `origens` (no ambiente dela) ou em `auxiliares`; toda medição é de uma origem; auxiliar com nome qualificado `projeto.dataset.tabela`; nenhuma tabela repetida; `rastreio` = `{completo: true, quem, data}`, a declaração humana de que nenhuma tabela localizada no trabalho ficou fora (o que o kit não vê, como consulta de análise, é HUMANO) |
| documentar | `documentacao` e `chave_natural` de cada tabela | `o_que`, `grao`, `regra_leitura`, `fonte` e `uso` com texto; `campos_usados` e `chave_natural` listas não vazias de identificadores |
| validar | `validacao` de cada tabela | `referencia` com texto; `veredito` em VALIDADO, COM RESSALVA ou NÃO VALIDADO; `ressalva` com texto se COM RESSALVA; GAP da própria tabela se NÃO VALIDADO (GAP do pacote ou de outra tabela não serve); `data` válida; `evidencia` = `{arquivo, sha256}`: arquivo JSON de `evidencias/` dentro do pacote, sha256 igual ao do arquivo, e nele a lista `rastreio` com exatamente um registro cuja `tabela` é o nome qualificado `projeto.dataset.tabela` e cujos `veredito`, `referencia` e `data` são iguais aos declarados, campo a campo e sem normalização (D-20). A tentativa frustrada também tem registro |
| registrar | `registro` de cada tabela | `onde` (catálogo do projeto) com texto; `data` válida |
| pipeline a ser agendada | `orquestracao`, `frescor`, `conferencia` | os verificadores do kit `orquestracao` (responsável, local, ordem dos SQL essenciais por forma, tempestividade por origem) e `frescor` (nível, cadência com evidência, alerta, preservação) dão PASSA, com texto de verdade em cada campo (nulo reprova, também nas regras do perfil que os usam), e a cadência tem valor; chamados pelo kit qualquer que seja o perfil; em cada forma, ao menos uma verificação que bloqueia e compara o objeto com a origem (`cobertura` ou `linha_a_linha`): o canário |

GAP = item de `lacunas`: `{origem, o_que, dono, proximo_passo}`, com `origem` = tabela de `origens` (nome curto ou
qualificado), tabela de `auxiliares` (qualificada) ou `pacote`, e os três textos preenchidos. Resultado: FALHA se falta um
passo (com ou sem GAP), se NÃO VALIDADO vem sem GAP da tabela, se `auxiliares` ou `lacunas` não é lista, ou se há GAP ou
auxiliar malformado; GAP se há GAP declarado; PASSA se não há. Com FALHA, o `verificar` sai rc 1; GAP não bloqueia e vai na
linha da tabela (ou em `gaps_pacote`, se do pacote). Entrada malformada nesta regra é FALHA, nunca PASSA.

Limites: o kit confere forma e vínculo, não lê o catálogo nem a referência (o conteúdo é HUMANO, como na regra 3 da
skill); tabela localizada fora dos SQL do pacote só entra pela mão de quem monta (`auxiliares`), sob a declaração
`rastreio`; a documentação fica no `manifesto.json` do pacote, e o bloco gerado na ET é débito (D-19b); só BigQuery (D-06).

## 5. Matriz regra × verificador × nível

Os ids R1 a R18 são os do perfil do cliente; no canário, o perfil fictício usa os mesmos verificadores com outros ids.

| Regra | Verificador | Nível | O script confere | Fica com humano | Teste de reprovação (CI) |
|---|---|---|---|---|---|
| R1 | `sem_replica` | ESTÁTICO + EVIDÊNCIA | `produto.regra` não vazia; `regra_sql`, depois de neutralizar predicado constante (`WHERE TRUE`, `WHERE <lit> = <mesmo lit>`) e `CASE` de ramo constante, tem transformação cujo efeito chega ao resultado (D-17): de linha (filtro, agrupamento, agregação fora de janela, junção, união, `SELECT DISTINCT`, UNNEST de coluna) na consulta principal ou em CTE e tabela derivada lidas no FROM do caminho dela; de valor (janela, `CASE`, `IF`) só na lista SELECT da principal; toda CTE declarada é usada como fonte pela consulta principal, direto ou por outra CTE usada (cada referência resolvida na declaração do próprio escopo); `produto.verificacao_regra` aponta código do contrato com sabotagem; ou exceção com motivo, decisão literal, data e motivo presente na ET | que a regra é de negócio; junção identidade; outras tautologias (`WHERE 1 < 2`, `x IS NULL OR x IS NOT NULL`, `EXISTS` não correlacionado); junção ou vírgula com CTE ou tabela de uma linha cuja coluna é descartada | réplica com `WHERE 2 = 2`; transformação só em CTE não usada (inclusive com apelido ou CTE interna homônima); janela, `CASE` ou subconsulta escalar calculadas em CTE ou tabela derivada e descartadas pela principal; exceção válida passa |
| R2 | `produto_declarado` | ESTÁTICO | descrição, grão, consumo; regra ou exceção; seções de `produto.onde` existem na ET e no README | — | grão vazio |
| R3 | `origem_tabela_fisica` | ESTÁTICO + EVIDÊNCIA | referências de leitura dos SQL de produção, com e sem crase (`FROM`, `JOIN`), tiradas as do destino e do `INFORMATION_SCHEMA`, ⊆ origens; referência não reconhecida reprova; cada origem com medição da conta publicadora `BASE TABLE`, ou P0 cobrindo-a (PENDENTE_PUBLICADOR); medição `VIEW` reprova | execução do P0 | S6; origem sem crase fora das origens |
| R4 | `view_prefixo` | ESTÁTICO | prefixo; forma A exige justificativa | camada e consumo | prefixo trocado |
| R5 | `pk_sufixo` | ESTÁTICO | chave com prefixo e sufixo do perfil; DDL da tabela com `PRIMARY KEY (<chave>) NOT ENFORCED`; contrato com verificação de chave única | — | S1 |
| R6 | `indicador_bool` | ESTÁTICO | indicador com o tipo do perfil, manifesto e DDL | — | S2 |
| R7 | `nomes_padrao` | ESTÁTICO | prefixo, tipo, qualificadores, última palavra | anexo citado pelo título | qualificador fora |
| R8 | `descricao_colunas` | ESTÁTICO | descrição não vazia, acima do mínimo, fora das genéricas; DDL com `OPTIONS(description=...)` em toda coluna | lastro e unidade | S3 |
| R9 | `rotulos` | ESTÁTICO + EVIDÊNCIA | obrigatórios; com traço sem `_`; valor de cadastro com fonte, data e evidência e igual ao aplicado; rótulos de toda DDL iguais ao manifesto | consulta ao cadastro | S4; valor só na DDL |
| R10 | `orquestracao` | ESTÁTICO | responsável e local da DAG, ordem dos SQL (existentes), tempestividade e detecção de fim por origem | — | sem responsável |
| R11 | `frescor` | ESTÁTICO | regime nos níveis; cadência com classificação; nível indesejável com justificativa; alerta e preservação declarados | — | regime sem medição |
| R12 | `origens_permitidas` | ESTÁTICO | origens de produção fora dos padrões proibidos | fonte externa por raw e trusted | origem de trabalho |
| R13 | `sem_decisao_do_publicador` | ESTÁTICO | nenhuma frase proibida nos documentos e no e-mail | — | frase plantada |
| COM | `email_codigo` | ESTÁTICO | linha de assunto (marcador do perfil, `Re:` aceito) com `[<código>]` válido da regra 13, igual a `pacote.codigo` e com PROJ = `pacote.codigo_projeto`; o código completo também no README do pacote; a última linha não vazia do corpo (entre os separadores do perfil) é exatamente `Código: <mesmo código> · Projeto <nome_projeto>` | sequência do dia; PROJ registrado no projeto de origem; envio | rodapé divergente; texto depois do rodapé; código ausente do README; e-mail no formato do pacote de referência passa |
| R14 | `carga_assert` | ESTÁTICO + EVIDÊNCIA | transação; substituição completa (`DELETE ... WHERE TRUE` e `INSERT` da regra); `ASSERT` antes do `COMMIT` para destino não vazio ("destino não vazio" não prova "origem não vazia" quando a regra agrega sem grupo; por isso a prova do caso origem vazia, executada com a origem vazia, é obrigatória e é ela que mostra o `ABORTA`), chave única e não nula e conjunto de chaves nos dois sentidos; nenhum `ASSERT TRUE`; três casos de prova distintos (chave repetida, chave trocada, origem vazia) com `erro_aborta` | execução | S7; a mesma chave para dois casos |
| R15 | `contrato_codigos` | ESTÁTICO | `COB` com a lista do contrato, `res IN ('PASSA', 'FALHA', 'INFORMA') AND obt IS NOT NULL`, cada código uma vez e total igual; verificações com as categorias do perfil (cobertura, linha a linha, soma com não nulos); toda coluna da linha escolhida (`<alias>.<campo>`, fora a partição e o que a própria regra calcula) na ordenação da janela | — | código fora do contrato; categoria ausente |
| R16 | `disparo` | ESTÁTICO + EVIDÊNCIA | seis ramos com a ação e `ELSE 'AGUARDAR'`; aprovação = `COB` PASSA e nenhuma FALHA; ramo da impressão com `IS DISTINCT FROM`; prova para cada um dos 14 pares ramo (0 a 6) × forma presente | execução | ramo ausente |
| R17 | `guarda_objeto` | ESTÁTICO + EVIDÊNCIA | guarda `ABORTA` de cada objeto alterado antes da primeira alteração em todo script; P0 com `BASE TABLE`; prova de objeto alheio intacto | execução | guarda removida |
| R18 | `sabotagem_por_verificacao` | EVIDÊNCIA | toda verificação `bloqueia`, F1 e `COB` com sabotagem cuja prova (`lista_codigos` ou `mapa_status`) reprova o código; verificação `informa` isenta (declarada) | — | S8; leitor com tipo errado |
| ET/EF | `molde_secoes` | ESTÁTICO | títulos de nível 1 do molde como subsequência ordenada (normalização: numeração, caixa, espaço em volta de `/`, hífen interno; variantes do perfil); extras só os permitidos; blocos gerados obrigatórios presentes e iguais ao regerado; bloco `conformidade` atual | aderência visual ao docx | seção ausente; bloco congelado |
| SQL | `sql_regerado` | ESTÁTICO | o conjunto de caminhos dos SQL de `sql/` e `carga/` é igual ao regerado (SQL a mais ou ausente reprova) e cada SQL é igual, byte a byte, ao regerado do `manifesto.json` do pacote com o perfil em uso (edição à mão depois do `gerar` reprova); a mutação legítima de uma sabotagem do A2 feita no gerado reprova também aqui, e o esperado dela lista os dois ids | — | SQL de prd editado à mão (réplica no corpo da view) |
| ENV | `checklist_envio` | ESTÁTICO | os 7 passos na ordem, o 5 antes do 6; xlsx presente e `runbook_analise.py conferir` rc 0 | marcação pelo dono | passo 5 removido |

## 6. Critério de aceite e prova

**CI** = canário `tools/test_pacote_publicacao.py`, só dado fictício (formas A e B, objeto mínimo, vocabulário próprio). **Local** = roteiro do PR com o pacote
de referência e a biblioteca do cliente; saída em `manifesto/A1-RESULTADO.md` do pacote de referência.

| # | Onde | Prova (comando · esperado) |
|---|---|---|
| A1a | local | `gerar` do manifesto do pacote de referência; cópia de `evidencias/**` do `db0f6ea`; `verificar --gravar-et` (a conformidade da ET sai com o resultado real das regras); `comparar --git <pacote> --ref db0f6ea --politica manifesto/A1-POLITICA.json` · rc 0. Política escrita antes da execução, uma classe por caminho: dos 21 arquivos do gerador de referência, 20 `identico_salvo` com a troca literal da autoria (a menção ao gerador antigo na linha "Gerado por" dos 18 SQL de ambiente e do P0, e na linha de cabeçalho do DE-PARA md, trocada pela do kit), e 14 desses SQL com uma segunda troca, a única mudança funcional aceita: a marca da guarda no `LIKE` com o sublinhado escapado (18 ocorrências no total, contagem exata por arquivo; correção Q1-11 do momento 3, porque o `_` sem escape casa qualquer caractere e a guarda reconheceria também marca parecida); texto exato só na política do pacote e o CSV `identico`; README e aceite `secoes` sem seção nova nem livre; ET `secoes` com as novas `## Anexo gerado: rótulos` e `## Anexo gerado: conformidade com o perfil`; EF `## Anexo gerado: verificações`; AVISO `## Anexo gerado: colunas`; e-mail v4 `identico`; `evidencias/**` `identico` (copiadas dos blobs do `db0f6ea` para o `verificar`; a igualdade byte a byte prova a cópia); `nao_regerado`: HISTORICO, DESENHO, e-mail v3, docx da ET (D-04), `.gitignore`; `novo`: `manifesto.json`, `checklist-envio.json`, `checklist-envio.xlsx` |
| A1a-s | CI | comparador sobre um repositório git temporário fictício: arquivo a mais, arquivo ausente, byte alterado, troca com contagem errada, cópia de `nao_regerado` no gerado → rc 1 cada; caso limpo rc 0 |
| A1b | local | três mutações numa cópia do manifesto, cada uma regerada e comparada arquivo a arquivo com o gerado sem mutação (`manifesto.json` fora da lista e conferido igual à entrada mutada; `checklist-envio.xlsx` fora da lista, porque o gerador de runbook grava a data de criação, e conferido por `runbook_analise.py conferir`): m1 descrição de uma coluna → exatamente as DDL da view e da tabela (dev e prd), DE-PARA md e csv, AVISO; m2 valor do rótulo `owner` → exatamente dataset, view, tabela, tabela de conferência e as duas conferências de dev e de prd, e a ET; m3 código de uma verificação (verificação, contrato e sabotagem) → exatamente as duas conferências de dev e de prd, README, EF e aceite |
| A2 | CI | esperado de cada ensaio = o conjunto de ids da tabela S (S7 tem dois); sequência de cada ensaio: `gerar` (do manifesto, mutado ou não) → mutação do gerado, só na S7 → provas com o hash dos SQL desse gerado → `verificar --gravar-et` (grava a conformidade mesmo com FALHA) → `verificar`. Pacote limpo: rc 0, `falhas` vazia. S1 a S8 (tabela abaixo): rc 1 e `falhas` exatamente o conjunto da tabela. Bloco de conformidade adulterado à mão depois do `--gravar-et`: teste à parte (reprova a regra do molde). Mais os testes de reprovação da seção 5 e quatro casos por leitor (positivo, valor incorreto, chave ausente, tipo errado) |
| A2-l | local | relatório, não portão: o `verificar` com o perfil real no pacote de referência regerado mais `evidencias/` do `db0f6ea` é registrado como está (cada FALHA vira achado ao solicitante, sem ajustar esperado nem fabricar evidência); binário só o delta: cada S1 a S8 aplicada como na tabela S (S7 no gerado, as demais no manifesto; S2 com coluna nova `<prefixo>_ind_novo` STRING) acrescenta exatamente o seu conjunto de ids ao resultado registrado (diferença de conjuntos), ou, se o id já estava em FALHA na linha de base, o caso sai INCONCLUSIVO no relatório (a sensibilidade fica provada só no CI) |
| A3 | CI | arquivos novos do framework (skill, kit, canário, fixtures, especificação) sem casamento com `tools/sensitive-denylist.txt`; a pasta da skill também sem padrões de dataset e tabela concretos (`rw_`, `td_`, `rf_` seguidos de nome; `ft_`, `dm_`, `vw_`, `fn_` com duas partes; `projeto.dataset.tabela`) e sem e-mail; sabotagem por categoria numa cópia → reprova. Limite: pessoa fora da denylist não é pega no CI |
| A3b | local | identificadores do perfil real e do manifesto (objetos, colunas, datasets, projetos, publicador, empresa, `pessoas`) ausentes dos arquivos novos, das linhas acrescentadas aos modificados (`git diff`), das mensagens de commit e do título e do corpo do PR. Identificador concreto = nome com `_`, `-` ou `.` de 4 ou mais caracteres, nome próprio da empresa, do publicador e das pessoas; termos do protocolo do kit (D-11) e palavras comuns do português ficam fora da comparação pela lista `a3b_isencoes` da política do pacote, fixada antes da execução |
| A4 | CI | duas bibliotecas fictícias com o mesmo publicador e parâmetros diferentes (sufixo da chave; chaves com traço): `iniciar` grava perfis distintos no manifesto e `verificar` dá vereditos distintos para o mesmo pacote; o manifesto iniciado por uma biblioteca, verificado com o perfil da outra → rc 2 (versão divergente); manifesto sem `perfil` → rc 2; perfil com a mesma versão e conteúdo trocado (sha256 diferente) → rc 2; biblioteca inexistente, sem perfil, perfil inválido (`regras` vazia, id repetido, sem verificador, verificador desconhecido) e perfil sem o piso → rc 2; hash da skill e do kit igual antes e depois. Canário estático da SKILL.md: comando de entrada = `iniciar --biblioteca --publicador`; nenhum caminho de perfil fixo em todo o texto; fases (a) a (h) na ordem; parada com perfil ausente; frase literal do dono antes de envio |
| A4-l | local | `resolver-perfil --biblioteca <biblioteca do cliente> --publicador <slug>` rc 0; o perfil real tem R1 a R18 com os verificadores da seção 5; `molde_secoes` passa nos títulos medidos da ET e da EF do pacote de referência |
| A5 | CI e local | `gerar` produz o xlsx e `runbook_analise.py conferir` dá rc 0 (fixture e pacote de referência); sem o passo 5 → `verificar` reprova com o id de `checklist_envio` |
| A6 | CI | rastreio de tabelas (4.5), com uma origem e uma auxiliar na fixture: limpo PASSA, rc 0 e uma linha por tabela com as seis colunas; para a origem e para a auxiliar, cada bloco ausente → FALHA, também com GAP, e cada campo obrigatório vazio ou ausente → FALHA; NÃO VALIDADO sem GAP, com GAP só do pacote ou de outra tabela → FALHA, com GAP da tabela → GAP, rc 0 e o GAP na linha; COM RESSALVA sem ressalva → FALHA, com ressalva → passa; veredito fora do conjunto; evidência em texto solto, ausente, fora de `evidencias/`, que sobe de pasta, em caminho absoluto, que não é JSON, com JSON inválido, com sha256 diferente, sem a lista `rastreio`, sem registro da tabela, com dois registros, com veredito, referência ou data diferentes do declarado (inclusive NÃO VALIDADO no registro para VALIDADO declarado), só pelo nome curto, ou de homônimo de outro projeto → FALHA; `auxiliares` ou `lacunas` que não é lista, auxiliar sem projeto ou repetindo a origem, GAP sem o que falta, sem dono, sem próximo passo ou de origem não declarada → FALHA; GAP válido da origem, da auxiliar e do pacote → GAP (o do pacote em `gaps_pacote`); declaração ausente, falsa ou sem quem → FALHA; medição de tabela fora das origens → FALHA; pipeline sem responsável, com responsável, local, cadência da origem, alerta ou preservação nulos, com a ordem só do dataset, sem tempestividade, sem cadência ou sem valor dela, sem alerta (também com GAP), sem verificação que bloqueia ou sem canário de dados na forma B → FALHA; tabela lida fora das origens nos SQL de produção ou só nos de desenvolvimento, SQL sem sufixo de ambiente ou com sufixo em maiúsculas → FALHA; cada caso confere também o motivo; segunda origem lida e completa → PASSA, sem registro → FALHA; FALHA só nesta regra dá rc 1; a SKILL.md manda a tabela ao PR ou handoff |
| A6-l | local | relatório, não portão: o `verificar` no pacote de referência registra `rastreio_tabelas` como está; a frente do pacote preenche os blocos e declara os GAPS |

Sabotagens do A2 (mutação completa e regeneração válida, `gerar` rc 0, salvo S7; isolamento provado pela lista exata):

| S | Onde | Mutação | Id esperado em `falhas` (id da regra do perfil que usa o verificador) |
|---|---|---|---|
| S1 | manifesto | `objeto.chave` e o `nome` da coluna da chave → `<prefixo>_cod_chave` (inédito, válido pelo padrão) | `pk_sufixo` |
| S2 | manifesto | coluna nova `<prefixo>_ind_novo` STRING, expressão literal sem `<alias>.`, descrição válida | `indicador_bool` |
| S3 | manifesto | descrição de uma coluna → `""` | `descricao_colunas` |
| S4 | manifesto | valor de `management` com `_` no lugar de `-`, em `rotulos.pares` e na conferência do cadastro | `rotulos` |
| S5 | manifesto | `regra_sql` → `SELECT {colunas} FROM <origem>.<tabela> AS e WHERE TRUE`; `produto` mantido | `sem_replica` |
| S6 | manifesto | medição da conta publicadora com `VIEW` para uma origem | `origem_tabela_fisica` |
| S7 | gerado | em cada `01_carga.*.sql`, as três instruções `ASSERT` fora de comentário removidas inteiras (da linha que começa por `ASSERT` à linha da mensagem `AS '...';`) | `carga_assert` e `sql_regerado` (o SQL deixou de ser o regerado) |
| S8 | manifesto | sabotagem de uma verificação `bloqueia` removida | `sabotagem_por_verificacao` |

Nenhuma escrita no GCP nesta construção.

## 7. Plano operacional e mapa de impacto

1. Framework: worktree e branch; commits por caminho explícito; `python tools/run_canaries.py`; `build_capabilities.py`;
   `build_limits.py --check`; PR.
2. Biblioteca: perfil e GOV-05; `conhecimento.py verificar`; PR.
3. Pacote de referência: manifesto, política e resultado; PR (só acréscimo).
4. Momento 2: pré-revisão pela rota. Momento 3: Codex em rodada ímpar, Sonnet em par, revisor novo; edge-case-hunter e
   contorno ativo.
5. Gate humano antes de qualquer merge. Depois: quadro de coordenação e mensagem às frentes que preparam pacote ao
   publicador (interno; nada sai para fora).

Mapa de impacto: `capabilities.json` e `CAPABILITIES.md` (registro com mutação); `CHANGELOG.md`; `LIMITS.md` não muda
(`--check` confere); nenhum índice de skills de processo além do diretório (conferido); cópia global das skills do dono
(`%USERPROFILE%\.claude\skills`) fora do git: pendência depois do merge; README e guias: nada a atualizar.

## 8. Fora do escopo

Envio, publicação em produção, DAG, acesso a terceiro, alteração dos arquivos existentes do pacote de referência, docx da ET
no molde (D-04), execução no GCP, outra plataforma.

## 9. Decisões

| D | Decisão | Escolhida | Quem |
|---|---|---|---|
| D-01 | onde mora o kit | pasta da skill; canário em `tools/` (descoberta do `run_canaries.py`) | autor |
| D-02 | documentos | prosa autoral no manifesto e blocos gerados obrigatórios e regerados na verificação; A1b prova a derivação em todos os documentos | autor |
| D-03 | manifesto do pacote de referência | no repositório do pacote, só acréscimo | autor |
| D-04 | docx da ET | fora nesta entrega; o gerador do projeto segue gerando o docx da ET md; débito | dono, pela recomendação (ordem permanente) |
| D-05 | checklist | gerador de runbook existente, fase "6 Implantação" | autor |
| D-06 | plataforma | BigQuery | autor |
| D-07 | linha "Gerado por" | aponta o kit; trocas declaradas em A1a | autor |
| D-08 | token do publicador na denylist | não acrescentar: o nome real entraria no framework (r7, M3-29); a checagem local A3b, com os identificadores reais fora do framework, cobre | autor, pela recomendação da QA (menor risco); revertida a escolha da v7 |
| D-09 | gatilho literal com o nome do publicador | regra local do dono, texto pronto: "Pacote ao publicador <nome> (ou "pacote <nome>"): carregar a skill pacote-publicacao com a biblioteca da empresa e o publicador <slug>" | dono (recomendação: acrescentar) |
| D-10 | conformidade do pacote histórico | relatório medido (A2-l), não portão; FALHA vira achado ao solicitante | autor (redesenho da r3) |
| D-11 | vocabulário do protocolo do kit (seção 4.3) | no kit, documentado na SKILL.md; o perfil parametriza só critérios do publicador | dono, pela recomendação (ordem permanente "seguir recomendado sempre", 06/12/2026) |
| D-12 | seguir depois da r6 | v7 pontual e r7 Codex; só médio ou baixo na r7: construir com os achados no checklist do momento 3 | dono, pela recomendação (mesma ordem; 07/12/2026: seguir sem perguntar) |
| D-13 | seguir depois da r7 | tratar os 9 achados no código e no canário e construir; o momento 3 revisa especificação e código juntos | dono, pela ordem permanente (07/12/2026: redesenhar pela opção de menor risco e seguir sem perguntar) |
| D-14 | análise de SQL depois da r3 do momento 3 | léxica e única (seção 0), no lugar das expressões regulares | dono, pela ordem permanente (07/12/2026) |
| D-15 | gramática de SQL depois da r5 do momento 3 | fechada e conservadora; identidade construída de propósito é HUMANO | dono, pela ordem permanente (07/12/2026) |
| D-16 | caminho de coluna como fonte | não aceito: todo nome com ponto em fonte é tabela; array de coluna só por UNNEST | dono, pela ordem permanente (07/12/2026) |
| D-17 | transformação que conta na R1, depois da r17 do momento 3 (terceira reprovação seguida) | só a que chega ao resultado: de linha no caminho das linhas (principal e CTE ou tabela derivada lidas no FROM dele); de valor só na lista SELECT da principal; subconsulta de expressão não conta sozinha; janela em CTE lida só como coluna, subconsulta escalar na lista SELECT e consulta principal inteira entre parênteses reprovam (falsos positivos do lado seguro, remédio na SKILL.md). Alternativa descartada: linhagem de coluna (maior superfície, mais rodadas) | dono, pela ordem permanente (07/12/2026: redesenhar pela opção de menor risco e seguir sem perguntar) |
| D-19 | rastreio de tabelas do GCP (regra do dono de 13/12/2026, recebida da coordenação das sessões; nome técnico pedido pelo dono) | do kit, fora do perfil: três blocos por tabela (origens e auxiliares), todos obrigatórios, com evidência vinculada por arquivo, sha256 e trecho (forma da evidência substituída pela D-20); declaração humana de completude; GAP explica o que falta e não dispensa passo; NÃO VALIDADO exige GAP da tabela; a pipeline é o próprio pacote (verificadores `orquestracao` e `frescor` mais canário de dados por forma); resultado `rastreio_tabelas` com a tabela de rastreio, rc 1 com FALHA, e a tabela no PR ou handoff; bloco gerado na ET fica como débito (D-19b) | dono (a regra); autor (a forma, ajustável pelo dono) |
| D-20 | evidência da validação no rastreio, depois da 3ª reprovação seguida do bloco (momento 1 r1 e r2, momento 3 r1) | pela opção de menor risco (ordem permanente do dono): registro estruturado em JSON de `evidencias/` (tabela qualificada, veredito, referência e data em campos próprios, um por tabela, comparados sem normalização) no lugar do trecho livre com leitura do veredito; universo de SQL fechado por sufixo de ambiente; campo nulo não conta como texto na orquestração e no frescor | dono, pela ordem permanente (07/12/2026) |

## 10. Tratamento das rodadas

r1 e r2: tratadas na v3 (histórico do arquivo). r3: M3-01 cópia do manifesto fora das listas e conferida (A1b) · M3-02 xlsx
no `gerar` · M3-03 marcadores do e-mail no perfil e teste com o formato do pacote de referência · M3-04 D-10 · M3-05
evidência com caso, forma, script e leitor; chave não reutilizável; ação esperada fixada pelo kit · M3-06 validação e piso
do perfil · M3-07 neutralização ampliada, `verificacao_regra`, R2 com exceção, testes · M3-08 referências com e sem crase ·
M3-09 R14 por substituição completa, R15 e R16 com as propriedades da fonte · M3-10 leitores (quatro na v4; sete desde a v5) · M3-11 variantes e
extras no perfil; A4-l nos títulos medidos · M3-12 tabela S1 a S8 com mutação completa · M3-13 m3 e bloco regerado na
verificação · M3-14 A3b sobre linhas acrescentadas, commit e PR · M3-15 bloco `conformidade` na ET · M3-16 `iniciar` como
entrada; acionamento externo em D-09 · M3-17 semântica das classes · M3-18 passos enumerados; PROJ e código conferidos;
sequência com o humano. r4: M4-01 xlsx fora das listas do A1b, conferido · M4-02 sete estruturas e leitores · M4-03
EVIDÊNCIA definida, trecho esperado por caso, limite HUMANO · M4-04 perfil em uso conferido e hash · M4-05 fixture com as
formas A e B · M4-06 D-11 · M4-07 delta e id de regra · M4-08 caminho do gerador antigo só na política do pacote · M4-09
ordem da conformidade (as outras regras primeiro; a regra do bloco compara só as outras; o `gerar` grava o marcador) ·
M4-10 tautologias como HUMANO, `email` e `papeis` no manifesto, S7 fora de comentário. r5: M3-19 sequência fixa do
A2 e teste à parte do bloco adulterado · M3-20 hash do SQL em prova nova; histórica só no relatório (PASSA_HISTORICO) ·
M3-21 vínculo obrigatório do perfil com sha256 · M3-22 matriz obrigação × leitores e quatro casos por leitor · M3-23 prova
do caso origem vazia obrigatória · M3-24 20 `identico_salvo` e o CSV `identico` · M3-25 título do PR e identificador
concreto · M3-26 código no README e rodapé como última linha · M3-27 INCONCLUSIVO · M3-28 histórico corrigido. r6: M6-01 regra `sql_regerado` no piso e sabotagem de prd editado à mão · M6-02
`historico_de` obrigatório e PASSA_HISTORICO bloqueante · M6-03 o `verificar` lê o `manifesto.json` do pacote; o hash
entra na prova no momento da execução (`pacote.py hash`); o bloco do aceite não traz hash · M6-04 os dois casos no A4 ·
M6-05 contraexemplo de agregação sem grupo · M6-06 isenções do A3b em arquivo do pacote de referência, fixadas antes ·
M6-07 piso ampliado · M6-08 D-11 pela ordem permanente. r7: M3-29 D-08 revertida · M3-30 rc 1 com PASSA_HISTORICO, fase (g) e passo 1 exigem
rc 0; teste do comando · M3-31 conjunto de caminhos antes dos bytes; testes de SQL a mais e ausente · M3-32 conjunto
esperado por sabotagem e delta por conjuntos · M3-33 script admissível por obrigação; testes de script e forma trocados ·
M3-34 A1a com `--gravar-et` antes da comparação · M3-35 14 pares; teste de um par ausente · M3-36 `a3b_isencoes` na
política · M3-37 contagem.

D-19 (bloco do rastreio de tabelas): momento 1 r1 Codex REPROVADO (3 altos: tabela fora dos SQL de produção, ordem
dos SQL sem vínculo, evidência sem vínculo; 5 médios: canário por forma, identidade e GAP geral, casos por campo, casos de
pipeline e de duas tabelas, tabela no PR ou handoff), tratados nesta versão: `auxiliares`, SQL de desenvolvimento, medições e
declaração `rastreio`; verificadores `orquestracao` e `frescor`; evidência `{arquivo, sha256, chave}` (substituída pela D-20); canário de dados por
forma; nome qualificado e `gaps_pacote`; A6 por campo; SKILL.md, regra 7 e saída. r2 Sonnet REPROVADO (1 médio: a trava
de NÃO VALIDADO só pegava a grafia exata; 2 baixos: homônimo reaproveitando a chave e conferência textual frouxa da
SKILL.md), tratados com teste: veredito lido normalizado, nome qualificado no homônimo, conferência da fase (d), da regra 7 e
da saída. Com o código já construído e revisto junto, segue o momento 3 (r1 Codex, família oposta à da última rodada do
momento 1), sem rodada só da especificação (mesmo critério da D-13). Momento 3 r1 Codex REPROVADO (3 altos: trecho recortado
da evidência escondia a negação, homônimo de outro projeto aceitava a mesma prova, nulo aceito como texto na pipeline; 3
médios: SQL sem sufixo de ambiente fora do rastreio, leitura normalizada do veredito, casos do A6 sem isolar o motivo; 1
baixo: fase (d) sem auxiliares). Terceira reprovação seguida: D-20 (redesenho pela opção de menor risco) e A6 com o motivo
conferido em cada caso. Momento 3 r2 Sonnet APROVADO COM RESSALVAS (nenhum dano real; 3 baixos: `$` aceitava quebra de
linha no fim de identificador, três casos de nulo sem cobertura, D-19 sem a remissão à D-20), aplicados no fechamento com
teste.

## 11. Checklist dos princípios (coluna do autor)

| Princípio | Declaração |
|---|---|
| 1 | P1 pacote e gerador na `main` (CONFIRMADO, git); P2 o gerador reproduz o blob (CONFIRMADO, medição); P3 tipo físico em produção só a conta publicadora prova (CONFIRMADO, R3 e R17); P4 as evidências têm sete estruturas de valor e nenhum hash (CONFIRMADO, os dois arquivos lidos chave a chave em 13/12/2026; a v4 dizia quatro, corrigido pela r4); P5 os títulos do molde e da ET e EF do pacote (CONFIRMADO, docx e md lidos em 13/12/2026); P6 a conformidade histórica é desconhecida até medir (DESCONHECIDO; por isso D-10) |
| 2 | um kit, biblioteca padrão, gerador de xlsx reaproveitado; o que o script não prova fica HUMANO, declarado; piso mantido |
| 3 | listas da seção 3 (10 arquivos no framework); pacote de referência só acréscimo; denylist intocada (D-08) |
| 4 | A1a, A1a-s, A1b, A2, A3, A3b, A4, A4-l e A5 binários; A2-l relatório com delta binário |
| 5 | D-04, D-08 e D-09 ao dono no fim; o resto pela recomendada |
