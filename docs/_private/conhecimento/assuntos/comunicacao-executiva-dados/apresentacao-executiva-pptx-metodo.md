# Método para apresentação executiva em PPTX — reutilizável e aperfeiçoável

> Saber puro de assunto (sem dado de empresa). Como produzir uma apresentação executiva de automação/
> processo em PowerPoint que um gestor entende rápido, com narrativa de risco→solução→prova→ação.
> Origem: aplicação a um projeto de automação de processo regulado, 10/2026; o refinamento visual
> final é humano — este arquivo guarda a especificação que gera a base e o checklist.

## especificação de apresentação executiva de automação de processo
- **Tipo:** runbook
- **Pergunta:** Como montar, a partir de um deck inicial de quem conduz o processo, uma apresentação executiva curta que vende uma automação como gestão de risco?
- **Classe:** conceito
- **Fonte:** Minto, Pyramid Principle (https://www.barbaraminto.com/); Duarte, HBR 2012 (https://www.duarte.com/blog/how-to-effectively-present-to-senior-executives/); princípios de action title e slide antes/depois (síntese de material público de design de apresentação, acessado 09/10/2026)
- **Verificado em:** 09/10/2026
- **Confiança:** INFERIDO
- Arco narrativo, na ordem dos slides: título → dor (como é hoje) → risco (o que a dor custa) → solução (o fluxo) → prova (antes×depois) → ação (próximos passos); fecho opcional.
- Conclusão primeiro (pyramid): o slide de risco abre com a afirmação-tese ("isto é gestão de risco"), não com contexto.
- Uma ideia por slide; poucos slides de narrativa (cerca de 6) mais telas/anexos ao final; poucas palavras por slide.
- Títulos-afirmação (action title): o título entrega a conclusão, não é rótulo. Ex.: "A automação cobra sozinha, no prazo certo, com rastro para auditoria" em vez de "Fluxo".
- Dado medido, nunca inventado: todo número vem de fonte citável; sem medição, sem número.
- Gancho de gestão de risco: nomear a exposição (regulatória, financeira, operacional) ancorada em dado (nº de vencidas, atraso mediano) — é o que move o decisor.
- Fluxo como visual, não parágrafo: diagrama ou chips com setas, uma raia por papel; texto corrido mínimo.
- Antes×Depois como momento de prova: duas colunas de mesma altura, contraste de cor (alerta vs. marca).
- Próximos passos como chamada à ação (3 a 4 itens) mais uma frase-síntese do ganho; substitui o slide "Obrigado".

## regra de preservação do material de quem conduz (não sobrescrever)
- **Tipo:** runbook
- **Pergunta:** Como enriquecer o deck de outra pessoa sem destruir o trabalho dela?
- **Classe:** regra de negócio
- **Fonte:** incidente real 09/10/2026 (texto colado por cima de imagem de tela cheia ficou ilegível)
- **Verificado em:** 09/10/2026
- **Confiança:** CONFIRMADO por aplicação no caso 09/10/2026
- Nunca escrever por cima de imagem de tela cheia; medir posição e tamanho de cada imagem antes.
- Se a imagem ocupa quase todo o slide, inserir slide NOVO para o conteúdo próprio, em vez de sobrepor.
- Preservar os slides originais de quem conduz (viram prova visual ou anexo) e intercalar os slides de método, não cobri-los.
- Gerar sempre uma cópia com sufixo de revisão, nunca editar o original.
- Reaproveitar o template e o tamanho do deck original (16:9, cores da marca) para consistência.

## geração programática do PPTX com python-pptx — o que funciona e o que evitar
- **Tipo:** runbook
- **Pergunta:** Como gerar ou editar o PPTX por script de forma confiável?
- **Classe:** configuração
- **Fonte:** python-pptx 1.0.x (https://python-pptx.readthedocs.io/); aplicação real 09/10/2026
- **Verificado em:** 09/10/2026
- **Confiança:** CONFIRMADO por aplicação no caso 09/10/2026
- Abrir o deck base e usar o layout mais vazio para slides novos, removendo placeholders herdados.
- Reordenar slides manipulando a lista interna de ids (remover todos e re-inserir na ordem) — não há API pública de mover slide.
- Medir imagens pelo tipo picture e por posição/tamanho em EMU para decidir onde cabe texto.
- Cores da marca como RGB; chips como retângulo arredondado e setas como shape de seta.
- Posicionamento por script não garante alinhamento fino; o ajuste visual final é humano, e isso é pendência declarada, não "pronto".
- Imagens em alta resolução incham o arquivo (dezenas de MB); orientar a compactar antes de enviar.
- Verificar o resultado relendo os textos por slide antes de entregar.

## diagrama de processo para a apresentação — fonte e fidelidade
- **Tipo:** runbook
- **Pergunta:** De onde tirar o fluxo que vai no slide, e como mantê-lo fiel ao processo atual?
- **Classe:** regra de negócio
- **Fonte:** aplicação real 09/10/2026 (o fluxo divergia entre o primeiro desenho e o processo vigente)
- **Verificado em:** 09/10/2026
- **Confiança:** CONFIRMADO por aplicação no caso 09/10/2026
- A fonte do fluxo é o runbook ou o código vigente, não o primeiro desenho; processos evoluem e o diagrama antigo pode estar desatualizado. Extrair da fonte canônica atual e datar a versão.
- Preferir raias por papel (quem faz o quê) e cor por estado ou urgência; marcar os laços de retorno.
- Representar o ciclo de aprovação com honestidade: se aprovado não é concluído, o diagrama mostra a etapa de monitoramento e eficácia, sem encerrar no aprovado.
- Mermaid serve para rascunho e validação rápida; para embutir no PPTX precisa virar imagem, senão usar chips desenhados no próprio PPTX.
