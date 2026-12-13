# FD-15 · Dois contos depois do piloto

No preview holandês com `--buildDrafts`, a biblioteca lista **Os três porquinhos**, **Brabo e o gigante Antigoon** e **A senhora de Stavoren**, nessa ordem em EN e pt-BR. Brabo entra em **Primeiras histórias**; Stavoren abre **Leitores em crescimento**. A1 e A2 são alvos editoriais das adaptações, não classificações na interface. Sem `--buildDrafts`, só o conto do piloto aparece. O destaque da home continua apontando para Os três porquinhos em ambos os idiomas. O deploy público não muda.

## Fontes, adaptação e trilha

| Conto | Fonte e escolhas | Pré-requisito |
| --- | --- | --- |
| [Brabo e o gigante Antigoon](../../fixtures/fd-03/content/stories/brabo-en-antigoon.md) | Lenda de Antuérpia, Flandres, Bélgica. A página da [Grote Markt](https://visit.antwerpen.be/en/grote-markt) descreve a cena da fonte de Jef Lambeaux. O texto curto repete o pedido de dinheiro e troca o desfecho violento pela fuga do gigante. A nota explica a diferença e apresenta a ligação com o nome da cidade como parte da lenda. A leitura é em holandês dos Países Baixos. A prévia creditada é [Brabo Fountain, da Wikipédia](https://en.wikipedia.org/wiki/Brabo_Fountain). | FD-12, [números e pedidos](../../fixtures/fd-03/content/lessons/everyday/numbers-and-orders.md): reconhecer `alstublieft` num pedido. `geld` e `reus` são palavras novas, com dois exemplos cada. |
| [A senhora de Stavoren](../../fixtures/fd-03/content/stories/vrouwtje-van-stavoren.md) | Lenda da Frísia, Países Baixos. A adaptação usa o resumo do [Fries Museum](https://www.friesmuseum.nl/collectie/objecten-verhalen/de-frouwe-van-starum), que apresenta o conto a partir da seleção publicada por Mindert Wijnstra em 1997: partida, volta com grãos, descarte e morte na pobreza. A prévia creditada do Wikisource é a [balada impressa pela viúva de J. B. Ulrich](https://nl.wikisource.org/wiki/Echt_verhaal_van_het_Vrouwtje_van_Stavoren), com o anel no peixe e o assoreamento da entrada do porto, episódios que ficaram fora do texto de estudo. O original do museu bloqueia iframe (`X-Frame-Options: DENY`). | FD-14, [plataforma do trem](../../fixtures/fd-03/content/lessons/travel/train-platform.md): reconhecer `vertrekt` com outro meio de transporte. `schip` e `graan` são palavras novas, com dois exemplos cada. |

As [cenas de Brabo](../../fixtures/fd-03/static/art/brabo-en-antigoon-1.svg) e as [de Stavoren](../../fixtures/fd-03/static/art/vrouwtje-van-stavoren-1.svg) são SVGs originais desenhados pelo assistente para o projeto. Não reutilizam fotos da fonte, a pintura do museu nem desenhos de edições comerciais. Cada imagem tem texto alternativo em EN e pt-BR.

## Gravações

Os dois idiomas compartilham os mesmos MP3. Os spreads reúnem 14 gravações distintas da voz neerlandesa usada na FD-02, a `0.95`, com 75 ms adicionados no início e 270 ms no fim de cada linha. A menor cauda medida após a última amostra acima de −60 dBFS foi de 287 ms. O [manifesto das linhas](../../fixtures/fd-15/lines/manifest.json) registra roteiro e hash. A revisão `elevenlabs-fd15-lines-v1` identifica os novos spreads sem invalidar os do piloto.

| Conto | Spread 1 | Spread 2 |
| --- | --- | --- |
| Brabo | [8,688 s](../../fixtures/fd-15/audio/passages/45115b0a1b726ff08289.mp3) | [11,160 s](../../fixtures/fd-15/audio/passages/fe81ba5a52cd382e6b2e.mp3) |
| Stavoren | [13,248 s](../../fixtures/fd-15/audio/passages/8345bef1190c7dedf8a7.mp3) | [14,496 s](../../fixtures/fd-15/audio/passages/d250e2c6d9dde4c1f420.mp3) |

Três revisores de áudio (Gemini 3.5 Flash Lite, 3.5 Flash e 3.6 Flash) ouviram os spreads sem o roteiro. Os três recuperaram o texto de Stavoren e ouviram a tônica em `Sta-VO-ren`; todos ouviram `BRA-bo` e não apontaram cortes. Dois ouviram a tônica final em `Antigoon` e transcreveram `alstublieft`; o terceiro divergiu nesses pontos e ouviu `de man` no lugar de `een man`. A dica segue a leitura majoritária. A escuta no candidato final continua prevista na FD-18.

## Reproduzir a validação

```sh
PLAYWRIGHT=/caminho/para/node_modules/playwright \
  python -m unittest discover -s tests -p test_fd_12_expansion.py -v
```

A suíte compara os derivados com uma coleta nova: 136 chaves de leitura, 118 entradas de áudio e seis MP3 de spreads. Os quatro MP3 novos recompõem as linhas na ordem do HTML; os dois antigos mantêm os bytes da FD-08. A reembalagem offline dos clipes também foi idêntica byte a byte. Em Chromium a 320 CSS px, partindo da biblioteca, o teste abre as traduções, ouve um exemplo do popup e toca cada spread até o fim nos dois idiomas. Com as prévias bloqueadas, confirma o crédito, a nota de indisponibilidade, a volta do foco e a abertura da fonte original na mesma aba. Uma rodada adicional com `FD15_LIVE_EMBED=1` exibiu o título dos dois documentos embutidos no iframe.

Passaram os 23 testes Node e as 32 provas Python do preview, com as seis provas de navegador rodadas separadamente. O build legado limpo passou; a suíte legada mantém a falha preexistente `KeyError: 'subway'` (19 de 20 testes passaram).
