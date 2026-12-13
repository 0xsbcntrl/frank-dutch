# FD-12 · Sons e holandês do dia a dia

As três lições em EN e pt-BR entram no preview com `--buildDrafts`. Sem essa opção, o piloto mantém o percurso da FD-11. O deploy legado não publica as lições novas. Animais, cores e direções ficaram fora do lote aprovado; swatches e bússola não precisaram de alteração.

| Tema | Lição | Prática |
| --- | --- | --- |
| Vogais `i`/`ie` e `oe`/`ui` | `pronunciation/sounds-in-words` | Ouvir os pares `vis`/`vies` e `boek`/`buik`, dizer cada par sem olhar e conferir no cartão. |
| Sílaba forte e `e` átono | `pronunciation/sounds-in-words` | Marcar o ritmo de `tafel` e `banaan` com o dedo; comparar o `e` de `tafel` e `lopen`. |
| `d` e `b` no fim | `pronunciation/sounds-in-words` | Dizer `hond`/`honden` e `krab`/`krabben` e apontar onde se ouve `t` ou `p`. |
| Cumprimentos e tratamento `je`/`u` | `everyday/greetings` | Cumprimentar pela manhã, perguntar como alguém está em dois registros e responder no registro formal. |
| Números de 1 a 10 | `everyday/numbers-and-orders` | Ouvir os números isolados e recitar em dois blocos, com áudio de conferência. |
| `de`/`het`/`een`, plural e pedidos | `everyday/numbers-and-orders` | Escolher o artigo em frases, pedir chá no singular e no plural e pedir dois cafés. O popup de `kopjes` conserva o lema `kopje`, mas toca a forma clicada. |

A navegação segue **Primeiros sons → Sons nas palavras → Primeiras palavras → Cumprimentos → Números e pedidos**. Cada lição nova termina com cartões de prática. O link direto de Primeiras palavras para o conto continua disponível.

## Reproduzir a validação

Os comandos e números abaixo registram a coleção no fim da FD-12. No checkout atual, a coleção inclui a FD-13; siga a [verificação do lote mais recente](0001-migracao-para-holandes.fd-13.md), que também testa o percurso da FD-12 e verifica a preservação de seus clipes.

Na raiz do projeto, com Hugo, Node e uma venv com os requisitos de FD-02 e pt-BR:

```sh
work=$(mktemp -d)
hugo --environment collection --buildDrafts --panicOnWarning --destination "$work/site"
python scripts/build-word-examples.py --site "$work/site" --output "$work/catalog.json"
cmp "$work/catalog.json" static/word-examples.json
python scripts/build-pronunciations.py --site "$work/site" --check
python scripts/generate-audio.py --site "$work/site" --check --output fixtures/fd-12/audio
PLAYWRIGHT=/caminho/para/node_modules/playwright \
  python -m unittest discover -s tests -p test_fd_12_expansion.py -v
```

```text
13 headwords, 14 senses.
Validated 88 Dutch reading keys.
Validated 83 Dutch clip entries.
Chromium at 320 CSS px: EN/pt-BR lesson order, audible contrasts, spoken recall, counting, plural popup and phrase playback passed.
```

O teste também recompila a localização pt-BR e compara as lições, as glosas e o catálogo com os arquivos versionados. O bundle acrescenta 40 clipes aos 43 da FD-08: 38 foram sintetizados para este lote, e dois vieram do acervo aprovado. A geração usa a voz `nl-NL` aprovada, ritmo `0.95` e pausa final de 270 ms. A reembalagem offline, usando FD-08 e o cache das novas gravações, reproduziu o bundle byte a byte. A narração do conto continua vindo de FD-08. A verificação de playback atesta que os clipes tocam; não substitui a escuta editorial antes da publicação.
