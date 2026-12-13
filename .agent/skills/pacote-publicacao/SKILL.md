---
name: pacote-publicacao
description: "Ativar quando o dono pedir para montar, conferir ou entregar um pacote de objetos de dados que um terceiro (o publicador) publica na camada final (Refined) do cliente: 'pacote de publicação', 'montar pacote para o publicador', 'pacote para o publicador' seguido do nome dele. Resolve a empresa e o perfil do publicador na biblioteca dela, exige os critérios antes do desenho, declara produto e grão sem réplica da camada anterior, mede as origens, gera SQL, ET, EF, DE-PARA, AVISO, README, e-mail e checklist por script a partir de um manifesto, exige carga em transação com ASSERT, conferência com contrato de códigos e uma sabotagem por verificação, e reprova por script o pacote fora do perfil. NÃO ativar para publicar em produção, enviar e-mail ou dar acesso a terceiro: isso é do dono."
version: 1.0.0
source: "pedido do dono de 12/12/2026 (tarefa T-20261212-2339 do orquestrador multi-IA); especificação docs/specs/pacote-publicacao/spec.md; lições de uma migração de fonte e de um pacote recusado pelo publicador (registradas na biblioteca da empresa)"
last_review: 2026-12-13
role_order: null
consumes:
  - "biblioteca de conhecimento da empresa resolvida pela regra de isolamento, com o perfil do publicador em governanca/"
  - "projeto alvo (repositório do pacote) e o nome do objeto"
produces:
  - "manifesto.json do objeto (fonte única do pacote)"
  - "pacote gerado: SQL de dataset, objeto, conferência, carga, disparos e pré-requisito; DE-PARA; documentos; e-mail; checklist em xlsx"
  - "JSON do verificador por regra do perfil e o bloco de conformidade na ET"
pass_criteria: "PASS sse: (1) o perfil veio da biblioteca pelo `pacote.py iniciar`, registrado no manifesto com slug, versão e sha256; (2) `pacote.py verificar` dá rc 0 (nenhuma FALHA nem PASSA_HISTORICO, e o rastreio de tabelas sem FALHA) com esse perfil; (3) cada verificação que pode falhar tem sabotagem executada no desenvolvimento, com prova que traz o sha256 do SQL executado; (4) o e-mail tem o código padronizado no assunto e no rodapé e pergunta ao publicador só fato; (5) nada foi enviado, publicado em produção ou liberado a terceiro sem a frase literal do dono."
confidence_required: true
enforcement:
  ide: "kit .agent/skills/pacote-publicacao/kit/pacote.py (verificar reprova o pacote fora do perfil, rc 1); canário tools/test_pacote_publicacao.py (sabotagens, leitores, comparador, isolamento de nomes, resolução do perfil e texto desta skill)"
  chat: "self-declared: sem o kit, o agente segue as fases e declara o que não foi conferido por script"
shared_refs:
  - _shared/confidence-classification
  - _shared/anti-hallucination
  - _shared/output-format
  - _shared/action-safety
---

# pacote-publicacao — pacote de objetos de dados para um publicador terceiro

## Definições

- **Publicador**: o terceiro que publica na camada final do cliente. Publica e informa impedimento normativo; não decide
  o desenho. Quem decide é o solicitante (o dono ou a área dele).
- **Perfil do publicador**: JSON na biblioteca da empresa (`governanca/perfil-publicador-<slug>.json`) com as regras do
  publicador, cada uma com o verificador do kit que a confere, o nível (ESTÁTICO, EVIDÊNCIA, HUMANO), o padrão de nomes, os
  rótulos, o molde da ET e da EF, o frescor e a comunicação. A skill nunca copia o perfil: lê.
- **Manifesto**: JSON do objeto, fonte única do pacote. Tudo o que é do objeto (nomes, colunas, regra, textos, rótulos,
  medições, provas) mora nele; o kit não tem regra de negócio.
- **Kit**: `kit/pacote.py` desta skill (biblioteca padrão do Python; plataforma BigQuery).
- **Protocolo do kit**: os códigos `COB` (cobertura do contrato) e `F1` (impressão da origem), os resultados `PASSA`,
  `FALHA` e `INFORMA`, as ações `CARREGAR`, `CONFERIR` e `AGUARDAR` dos disparos, a palavra `ABORTA` das guardas e os seis
  ramos do disparo são convenção do kit, iguais para todo publicador.

## Entrada

Comando: `/pacote-publicacao <projeto-alvo> <objeto>`, que roda:

`python <framework>/.agent/skills/pacote-publicacao/kit/pacote.py iniciar <projeto-alvo> <objeto> --biblioteca <raiz da biblioteca da empresa> --publicador <slug>`

O `iniciar` resolve e valida o perfil, cria ou lê `<projeto-alvo>/<objeto>/manifesto.json` e grava nele o perfil em uso
(slug, versão, sha256). Gerar ou verificar com outro perfil dá rc 2.

## Fases

| Fase | O que fazer | Comando | Avança quando |
|---|---|---|---|
| (a) | Resolver a empresa do projeto pela biblioteca (regra de isolamento do dono; sem resolução, perguntar ao dono e parar). Carregar o perfil do publicador. Com perfil ausente: perguntar ao dono os critérios do publicador e registrar o perfil na biblioteca pela sessão dona dela, antes de seguir | `iniciar` | rc 0 |
| (b) | Ler os critérios no perfil antes de desenhar. Critério do publicador conhecido e fora do perfil vai à sessão dona da biblioteca; não desenhar sobre critério não registrado | leitura do perfil | nenhum critério fora do perfil |
| (c) | Declarar o produto analítico: o que entrega, grão (uma linha por quê), regra em uma frase, consumo. Sem regra de negócio, agregação ou integração, o objeto não vai à camada final (réplica); exceção só com motivo, decisão literal do solicitante e data, registrada na ET | manifesto `produto` | `produto` completo |
| (d) | Medir as origens: tipo físico (tabela, nunca view), linhas, cadência pelo carimbo, nulos e repetição da chave. O tipo físico em produção é provado pela conta publicadora: medição dela, ou o pré-requisito P0 do pacote, que ela roda. Rastrear cada tabela localizada no trabalho (origem lida pelo pacote ou auxiliar, como a da referência): documentar, validar contra a referência e registrar no catálogo do projeto (regra 7) | `medir-sql`; resultado em `medicoes` (conta, ambiente, data, consulta, resultado); blocos `documentacao`, `validacao` e `registro` em `origens` e `auxiliares`; `rastreio` e `lacunas` | `medicoes` e os três blocos de cada tabela preenchidos |
| (e) | Escrever o manifesto e gerar o pacote; a prosa é do autor, as tabelas derivadas (verificações, sabotagens, rótulos, colunas) o kit gera | `gerar` | rc 0 |
| (f) | No ambiente de desenvolvimento do projeto alvo, pela regra dele: carga em transação com ASSERT, conferência, uma sabotagem por verificação que pode falhar, guardas contra objeto alheio, ramos do disparo. Cada prova grava o sha256 do SQL executado (`hash`) e aponta caso, forma, script, arquivo de evidência, chave e leitor | `hash`; provas no `manifesto.json` do pacote | `provas` e `sabotagens` preenchidas |
| (g) | E-mail curto com o código padronizado do dono no assunto e no rodapé: o solicitante decide, o publicador publica, pergunta só de fato (norma, permissão, horário, prazo); alternativa técnica vai pronta como contingência. Gravar a conformidade na ET e verificar | `verificar --gravar-et`, depois `verificar` | rc 0 |
| (h) | Checklist de envio em xlsx (gerada no `gerar`, molde da Parte C): o dono marca; o envio, a publicação em produção e qualquer acesso a terceiro só com a frase literal do dono | `checklist-envio.xlsx` | passo de autorização marcado Feito |

## Regras

1. O verificador decide, não a prosa: pacote com FALHA ou PASSA_HISTORICO no `verificar` não vai ao publicador.
2. SQL do pacote só sai do `gerar`; edição à mão reprova (`sql_regerado`). Mudança vai no manifesto e regera.
3. Nível EVIDÊNCIA confere forma e vínculo da prova (caso, forma, script, hash, chave, valor esperado), não autenticidade:
   medição, mutação e desvio são texto do agente e ficam com o humano, controlados pelo passo de remedição da checklist.
4. Pendência que só o publicador resolve (prova de tipo físico na conta dele) sai PENDENTE_PUBLICADOR e vai no e-mail como
   pergunta de fato.
5. Nenhum nome de empresa, pessoa ou tabela nesta skill nem no kit: tudo vem do perfil e do manifesto.
6. Gramática de SQL fechada: o kit reprova o que não garante entender (sintaxe de pipe, crase com barra invertida, fonte
   entre parênteses sem SELECT, FROM sem SELECT, instrução extra). Array de coluna (inclusive dentro de STRUCT) se lê só com `UNNEST(...)`: todo nome
   com ponto em posição de fonte é tabela; projeto com segmento de dígito seguido de letra vai entre crases. CTE recursiva não é suportada. CTE declarada na regra
   e não usada como fonte pela consulta principal (direto ou por outra CTE usada) reprova. Na regra, a transformação
   conta só se o efeito chega ao resultado: de linha (filtro, agrupamento, agregação fora de janela, junção, união,
   SELECT DISTINCT, UNNEST de coluna) na consulta principal ou em CTE e tabela derivada lidas no FROM dela; de valor
   (janela, CASE, IF) só na lista SELECT final. Subconsulta de expressão (escalar, EXISTS, IN) não conta sozinha.
   Reprovam do lado seguro: janela calculada em CTE e lida só como coluna (calcule-a na lista SELECT final),
   subconsulta escalar de busca na lista SELECT (escreva-a como JOIN) e consulta principal inteira entre parênteses
   (tire os parênteses). Junção com CTE de uma linha cuja coluna é descartada fica com o humano.
   Identidade montada de propósito (função que devolve a própria coluna) é limite HUMANO, coberto
   pela prova da regra com sabotagem executada.

7. Rastreio de tabelas do GCP (regra do dono de 13/12/2026): toda tabela localizada no trabalho é documentada, validada e
   registrada, e a pipeline a ser agendada é o próprio pacote (orquestração, frescor e, em cada forma, uma verificação que
   bloqueia e compara o objeto com a origem). O GAP (`lacunas`: o que falta, dono, próximo passo) explica o que falta e não
   dispensa nenhum passo; NÃO VALIDADO exige GAP da tabela. A evidência da validação é um JSON de `evidencias/`, com o
   sha256, cuja lista `rastreio` tem um registro por tabela (nome qualificado, veredito, referência e data iguais aos
   declarados). Todo SQL do pacote termina em `.prd.sql` ou `.dev.sql`. A declaração `rastreio` (completo, quem, data)
   afirma que nenhuma tabela localizada ficou fora de `origens` e `auxiliares`. O `verificar` devolve `rastreio_tabelas`:
   FALHA dá rc 1.

## Saída ao dono

Pacote, JSON do verificador e checklist com caminho absoluto; o que ficou PENDENTE_PUBLICADOR; o que é HUMANO e não foi
conferido por script; a tabela de rastreio (tabela · documentado · validado · registrado · pipeline · GAPS, de
`rastreio_tabelas.linhas`, mais `gaps_pacote`), que vai também no PR ou handoff do trabalho; o rascunho do e-mail; e o
pedido da frase literal para enviar.
