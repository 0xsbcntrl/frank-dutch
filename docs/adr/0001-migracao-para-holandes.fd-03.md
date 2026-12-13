# FD-03 · Build limpo de coleta

Com Hugo 0.170.1 e Go (as mesmas dependências do build Pages), rode na raiz do repositório:

```sh
saida=$(mktemp -d)
hugo --environment collection --panicOnWarning --destination "$saida"
```

Não use `--minify`: os coletores que leem atributos entre aspas precisam do HTML não minificado. Inspecione `lessons/everyday/first-words/index.html`, `stories/index.html` e `stories/scene-fixture/index.html` em `$saida`. As mesmas páginas existem sob `pt-br/`.

O ambiente `collection` monta as duas árvores e o SVG de `fixtures/fd-03/`. Não precisa do corpus, de mídia ou de dados derivados coreanos, de dicionário ou de sintetizador. O HTML tem os controles e atributos que servem de entrada para os geradores; não carrega o leitor JS, e o player da cena ainda não tem `src`. Use um destino temporário separado de `public/`.

A CI de Pages usa explicitamente `production` e não monta essas árvores. Se uma página marcada `collection_only` for copiada para o corpus publicado, o build falha. Fora da coleta, os recursos do leitor são obrigatórios: índices sem pacotes ou clipes, catálogo sem verbetes e mapa de glosas vazio falham antes de emitir as URLs com fingerprint. A validação de cobertura do novo corpus fica nas tarefas de catálogo, dicas e áudio. A coleta não substitui nem autoriza publicar o piloto.

## Sintaxe e chaves

- Em `example` e `scene`, `|` separa trechos. Trecho sem `~` é texto corrido sem popup: em `Ik zie drie|huizen.~huis~house`, só `huizen` precisa de verbete. `~` continua separando superfície, lema opcional e glosa; a versão localizada pode acrescentar a glosa-chave inglesa após a glosa visível. Em `scene`, a linha `---` continua separando o roteiro da tradução.
- O botão mantém apóstrofos iniciais de `’s avonds` e `’t`, hífens e o ponto final de abreviações como `d.w.z.`. Aspas externas e pontuação de frase ficam fora do botão, mas continuam na linha, no atributo de dica e em `data-passage`. O lema pode ser explícito: `staat~opstaan~get up`.
- O HTML guarda o texto a ler e os valores brutos dos atributos. Na entrada do índice ou na consulta, normalize a chave em **NFC**, remova espaços nas bordas e colapse cada sequência de espaços ECMAScript (`\s`) em um espaço ASCII. Faça isso depois de decodificar entidades HTML. Não faça conversão de caixa nem remova acentos: `e\u0301e\u0301n` e `één` formam a chave `één`; `een` e `Eén` continuam distintos. Use `static/study-key.mjs` ou `scripts/study_key.py` e os [vetores compartilhados](../../tests/fixtures/study-keys.json). O texto exibido e o roteiro de narração não são substituídos pela chave. Preserve as quebras de linha de `data-passage`.

## Trechos do HTML gerado

Lição pt-BR (`lang="pt-br"` no documento, `lang="nl"` no texto de estudo):

```html
<p class="korean-line" lang="nl">Ik zie drie <button type="button" class="word is-focus" lang="nl" data-word="huis" data-gloss="casa" data-gloss-key="house" aria-haspopup="dialog">huizen</button>.</p>
<p class="gloss-line">Vejo três casas.</p>
<p class="pronunciation-hint" data-phrase-pronunciation="Ik zie drie huizen."></p>
<button class="audio" type="button" data-say="Ik zie drie huizen." data-audio-library="examples">Ouvir a frase</button>
```

Cena EN:

```html
<audio controls preload="none" aria-label="Listen to this passage" data-passage="Ik lees ’s avonds.
Ik zie ’t huis.
“Ik zie een huis,” zegt het biggetje.
Hij staat vroeg op.
De tv-gids ligt op tafel.
Ik kom om 8 uur, d.w.z. over één uur.
Ik zit op de bank.
Ik werk bij een bank."></audio>
<p class="korean-line" lang="nl">Hij <button type="button" class="word" lang="nl" data-word="opstaan" data-gloss="get up" data-gloss-key="get up" aria-haspopup="dialog">staat</button> vroeg op.</p>
```

O [teste de integração](../../tests/test_fd_03_collection.py) monta a coleta em um diretório sem `static/`, `data/` ou as árvores de conteúdo coreanas. Confere a paridade EN/pt-BR e exercita as falhas de recall vazio e de publicação. Para reproduzir só os testes desta entrega:

```sh
python3 -m unittest discover -s tests -p test_fd_03_collection.py
node --test tests/study-key.test.mjs
```
