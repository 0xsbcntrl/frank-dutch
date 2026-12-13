# FD-16 · Destino, preview e reversão

## Destino e acessos

Consulta de 13/12/2026, sem alteração de Pages, DNS ou variáveis:

| Origem | Controle verificado | Decisão |
| --- | --- | --- |
| `https://0xsbcntrl.github.io/frank-dutch/` | A conta `0xsbcntrl` é dona e tem acesso administrativo ao [repositório Frank Dutch](https://github.com/0xsbcntrl/frank-dutch). A API reporta `has_pages: false`; o endereço de projeto responde 404. | `baseURL` pretendida: `https://0xsbcntrl.github.io/frank-dutch/`, com prefixo `/frank-dutch/`, sem domínio próprio. `0xsbcntrl` é a conta responsável por configurar Pages e autorizar o corte em FD-19. O `baseURL` de `hugo.toml` ainda é o do build legado, não o de lançamento. |
| `https://korean.akitaonrails.com/` | O [Pages de `akitaonrails/frank-korean`](https://api.github.com/repos/akitaonrails/frank-korean/pages) declara esse domínio verificado, com HTTPS. O DNS aponta para `akitaonrails.github.io`; o site responde 200. A conta `0xsbcntrl` não tem acesso de escrita ou administração nesse repositório, e não foi verificado acesso à zona `akitaonrails.com`. | Manter o site coreano separado. O mantenedor do repositório `akitaonrails/frank-korean` responde pelo Pages antigo; o operador da zona DNS não foi confirmado. Não contar com alterações na origem antiga. |
| `http://127.0.0.1:8416/frank-dutch/` | Servidor de preview ligado só em loopback; a saída usa o mesmo prefixo do destino pretendido. | Artefato baixável no Actions, não um site publicado. Para baixá-lo, é preciso acesso à execução no GitHub. Não serve como cópia de rollback. |

**Telemetria:** o cabeçalho deste repositório não carrega mais `GTM-W7CS7PFM`. Não há substituto aprovado nem alteração no site coreano independente.

## Mapa de URLs

Os caminhos holandeses abaixo são relativos a `/frank-dutch/`. O prefixo `pt-br/` replica as rotas de conteúdo e não altera as chaves de estudo.

| Caminho | Tratamento |
| --- | --- |
| Raiz, `lessons/`, `lessons/pronunciation/sounds/`, `lessons/everyday/first-words/`, `stories/`, `stories/drie-biggetjes/`, `vocabulary/` e equivalentes `pt-br/` | Manter as páginas do piloto. Os índices de lição `lessons/pronunciation/` e `lessons/everyday/` também existem nos dois idiomas. |
| `sitemap.xml`, `en/sitemap.xml`, `pt-br/sitemap.xml`, `404.html` e recursos referenciados (CSS/JS, arte, áudio e índices) | Manter sob o prefixo de projeto. O preview tem `noindex`; a política de indexação e o `robots.txt` de produção serão verificados no candidato FD-18. |
| `en/` na nova origem | Manter o alias que o Hugo já gera para a home EN. Não é uma migração do site coreano. |
| Aulas coreanas (ex.: `/lessons/hangul/alphabet/`), contos coreanos (ex.: `/stories/persimmon/`), fontes, mídia e dados coreanos | Não publicar nem redirecionar na origem holandesa. As URLs continuam no site coreano enquanto o mantenedor o operar. Nenhum redirecionamento entre domínios; nenhum conto é encaminhado para outro sem relação. A limpeza de artefatos é FD-17. |
| Rascunhos FD-12 a FD-15 | Fora do artefato do piloto. Só acrescentar rotas ao candidato se o lote for aprovado para o lançamento. |

## Preview e provas

O [workflow de Pages](../../.github/workflows/pages.yml) monta um build limpo do piloto em PRs e em execuções manuais. Depois do teste no navegador, anexa `frank-dutch-preview-<sha>` à execução por 14 dias. A etapa usa `upload-artifact`, não `upload-pages-artifact`, e roda antes da suíte legada. Para abrir o ZIP, extraia em uma pasta e sirva-a com `python3 scripts/serve-preview.py <pasta-extraída>`. Não mova o HTML para outro prefixo.

O upload de Pages e o deploy exigem o repositório exato, ref `main`, evento `push` ou `workflow_dispatch`, e `FRANK_DUTCH_PAGES_ENABLED=true`. A variável não existe no remoto na data da consulta. Mesmo com ela, a etapa de upload recusa a saída legada ou uma home de preview marcada `noindex`. Não criar a variável antes de FD-18 e da autorização de FD-19.

Para reproduzir sem GitHub Actions, com Hugo 0.170.1, Go 1.24+, Python 3.11+ e Node 22:

```sh
out=$(mktemp -d)
hugo --environment pilot --baseURL http://127.0.0.1:8416/frank-dutch/ \
  --destination "$out" --minify --panicOnWarning
python3 scripts/serve-preview.py "$out"
```

Em outro terminal, com Chromium do Playwright instalado:

```sh
export PLAYWRIGHT=/caminho/para/node_modules/playwright
node tests/fd-16-preview.cjs
FD16_LIVE_EMBED=1 node tests/fd-16-preview.cjs
```

- Chromium carregou EN e pt-BR sob o prefixo, conferiu canônicas, alternates, sitemaps, 42 URLs internas, 404 e ausência de telemetria. Com iframe bloqueado, mostrou o crédito e a nota de indisponibilidade, devolveu o foco e abriu a fonte na mesma aba. Na rodada ao vivo, uma página digitalizada do Internet Archive foi decodificada dentro do sandbox real. A transcrição original do Wikisource respondeu 200 separadamente. O teste FD-08 também reproduziu os dois spreads até o fim, sem sobreposição.
- Um segundo build limpo, com a `baseURL` pretendida, gerou canônicas EN/pt-BR e sitemap no endereço de projeto, sem a tag herdada. Isso valida a geração de URLs, não o host remoto. `node --test` passou (23 testes). No build legado limpo, `unittest` mantém o erro já registrado `KeyError: 'subway'` (45 passaram, 6 ficaram desabilitados sem Playwright).
- `actionlint` passou. A expressão efetiva de publicação foi avaliada localmente com contexto de PR, push e execução manual, incluindo PR com opt-in e ref `main`: PR produz preview e não autoriza deploy. Não houve push nem execução de PR no GitHub nesta entrega. Falta anexar a primeira execução do PR com o ZIP e o job `deploy` marcado como `skipped`, e aprovar o destino antes de fechar a tarefa.

## Reversão

Não existe um artefato anterior de Frank Dutch no destino: é uma primeira publicação. Antes do corte, `0xsbcntrl` deve registrar as configurações de Pages e do ambiente `github-pages` e guardar o ZIP aprovado da FD-18 com SHA do commit e SHA-256 do ZIP, fora da retenção curta do Actions. Para desfazer a primeira publicação, desativar a variável de publicação, cancelar execuções pendentes e retirar a publicação em **Settings → Pages**, restaurando o estado sem Pages. Não tocar no DNS nem no projeto coreano. Em lançamentos seguintes, guardar também o ZIP do último release aprovado para republicá-lo sem misturar arquivos de builds diferentes.

O último deploy coreano encontrado foi [o de `d76380a`](https://github.com/akitaonrails/frank-korean/actions/runs/49010149230/job/150747249553). A execução não lista um artefato baixável; o commit é apenas uma referência, não uma cópia dos bytes publicados. Caso alguém proponha mudar essa origem no futuro, é necessário que o mantenedor com acesso exporte e confirme primeiro o artefato e a configuração de Pages/DNS. Isso não é pré-requisito para o corte separado do Frank Dutch.
