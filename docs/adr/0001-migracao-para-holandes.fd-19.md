# FD-19 · Publicação e reversão

**Autorização:** `0xsbcntrl` autorizou a publicação neste atendimento em 13/12/2026, às 20:33 UTC, depois de confirmar o candidato FD-18. Antes do corte, o repositório reportava `has_pages: false`, o ambiente `github-pages` e a variável de publicação não existiam, e a URL final respondia HTTP 404. Os PRs #1 (FD-16 → `main`) e #2 (candidato → FD-16) estavam abertos.

**Publicado:** [Frank Dutch](https://0xsbcntrl.github.io/frank-dutch/), commit `9431230461719e9a76b48c49ce08a34f797020c2`, [execução #49161142953](https://github.com/0xsbcntrl/frank-dutch/actions/runs/49161142953), concluída em 13/12/2026 às 20:54 UTC. A variável de publicação foi removida após a verificação para evitar novos deploys por push. O site continuou respondendo HTTP 200.

## Antes do corte

- Destino: `https://0xsbcntrl.github.io/frank-dutch/`, via GitHub Actions. Não mexer em DNS, configurar domínio próprio nem redirecionar o site coreano. O alias `/frank-dutch/en/` para a home EN é do próprio Hugo.
- A referência é o [candidato aprovado na FD-18](0001-migracao-para-holandes.fd-18.md), fonte `4955e42b05ffe2e2f23950633cb5e636023b922b`. Uma cópia do ZIP e dos hashes foi preservada em `~/.local/share/frank-dutch/releases/fd-18/`, fora de `/tmp` e do Actions. Antes do corte, confirme que o responsável pelo rollback consegue acessar essa cópia ou guarde-a também no armazenamento da equipe. SHA-256 do ZIP: `9eabd8fe6f178b64539c661b0ee34becb4ad845d3b0806247c0b56e295b8f236`.
- [O workflow](../../.github/workflows/pages.yml) só envia para Pages se o build limpo tiver exatamente os mesmos caminhos e bytes do candidato FD-18 (manifesto SHA-256 `4a04ebb372a1f31b0391222fef9d7f2007b73780e603ee4295e4709200c83078`). Mantenha `FRANK_DUTCH_PAGES_ENABLED` ausente até ter autorização. Para outro release, atualize a referência em [`scripts/verify-publication.py`](../../scripts/verify-publication.py) depois do novo aceite e arquive o ZIP do último release antes de trocar a versão.

## Publicar após autorização

1. Registre quem autorizou, quando e qual candidato foi autorizado. Integre as mudanças aprovadas e a verificação de publicação à `main` com Pages desativado. Confira no Actions que o build passou e o upload/deploy para Pages foi pulado.
2. Registre os valores atuais em **Settings → Pages**, **Environments → github-pages** e nas variáveis do Actions. Em [**Settings → Pages**](https://github.com/0xsbcntrl/frank-dutch/settings/pages), selecione [**GitHub Actions** como fonte](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site#publishing-with-a-custom-github-actions-workflow). Deixe o domínio próprio vazio.
3. Crie a variável de repositório `FRANK_DUTCH_PAGES_ENABLED=true` e dispare **GitHub Pages** em `main` (`gh workflow run pages.yml --ref main --repo 0xsbcntrl/frank-dutch`). Confirme no Actions que o SHA da execução é o esperado e que a conferência do manifesto passou **antes** do upload e do deploy.
4. Execute a verificação abaixo. Registre URL, SHA publicado, link da execução do Actions, data/hora e resultados. Só marque a FD-19 concluída com o teste no endereço final.

## Verificar no endereço final

Com Node 22 e Playwright 1.63.0 com Chromium instalado (`PLAYWRIGHT` aponta para o módulo):

```sh
base=https://0xsbcntrl.github.io/frank-dutch/
approved=$(mktemp -d)
unzip -q "$HOME/.local/share/frank-dutch/releases/fd-18/candidate.zip" -d "$approved"
python3 scripts/verify-publication.py "$approved" --url "$base"
FD16_LIVE_EMBED=1 node tests/fd-16-preview.cjs "$base" --candidate
```

A comparação HTTP confere HTML, CSS, JS, índices, clipes e narrações contra o ZIP. O teste de navegador confere prefixo, idiomas, canônicas, sitemap, `robots.txt`, alias EN, 404, ausência de telemetria herdada e o iframe com crédito e fallback na mesma aba. A abertura do original no teste de fallback usa uma resposta simulada; confira o link também no navegador sem interceptação.

No navegador, com um perfil novo e o cache ligado:

1. Abra as homes EN e pt-BR. Siga para **Primeiros sons**, toque `maan`, siga para **Primeiras palavras** e abra o recall `Eén huis blijft staan.`; ouça a resposta completa.
2. Em *De drie biggetjes*, abra `huizen`, ouça a palavra e selecione o primeiro exemplo (`Ik zie drie huizen.`). Ouça a narração das duas partes. Guarde `huizen`, use o seletor de idioma e confirme que `huis` aparece no caderno, com a glosa no idioma selecionado.
3. Faça uma recarga normal (não force a limpeza do cache) na lição, no conto e no caderno. Repita áudio, popup e troca de idioma. Abra a referência, confira crédito e iframe, use o fallback para abrir a fonte na mesma aba. Confira que uma rota inexistente devolve 404. Na aba Network, procure erros de mídia/bundles e requisições ao GTM/Analytics.
4. Num perfil de teste separado, repita o cenário de [caderno legado da FD-11](0001-migracao-para-holandes.fd-11.md): salve valores de teste em `localStorage['frank-korean.words.v1']` e `sessionStorage['frank-korean.featured-story']` e recarregue o caderno. A lista holandesa começa vazia e as duas chaves devem continuar intactas. Se houver leitores do caderno coreano, avise no anúncio nos dois idiomas: “The Dutch notebook starts empty. Your Korean words stay where you saved them.” / “O caderno de holandês começa vazio. Suas palavras em coreano continuam onde você as salvou.”

## Reverter a primeira publicação

Reverta se a navegação escapar do prefixo, o seletor quebrar, faltar áudio ou se HTML e recursos não forem da mesma versão. Faça o mesmo se aparecer telemetria herdada. Como o destino estava vazio, a versão anterior é **sem site publicado**.

1. Remova a variável `FRANK_DUTCH_PAGES_ENABLED`. Cancele execuções de Pages pendentes ou em andamento e confirme que nenhuma pode publicar após a retirada.
2. Em **Settings → Pages**, [retire a publicação (*Unpublish site*)](https://docs.github.com/en/pages/getting-started-with-github-pages/unpublishing-a-github-pages-site). Como a configuração inicial não tinha Pages, [remova também a configuração do site Pages](https://docs.github.com/en/rest/pages/pages#delete-a-apiname-pages-site) (`gh api --method DELETE repos/0xsbcntrl/frank-dutch/pages`). Não apague o repositório. Restaure as configurações anteriores de ambiente; se o `github-pages` foi criado só no corte, remova-o após encerrar as execuções. Não há DNS para restaurar.
3. Confirme com a conta administradora que `gh api repos/0xsbcntrl/frank-dutch --jq .has_pages` retorna `false`, e que `curl -sS -o /dev/null -w '%{http_code}\n' -H 'Cache-Control: no-cache' "$base"` volta a `404` após a propagação. Registre o horário, a causa e o resultado. Guarde o ZIP aprovado para retomar o corte sem regenerar voz nem juntar saídas de builds distintos.

## Evidência pré-corte

Com Hugo 0.170.1, os 85 arquivos do build limpo coincidiram com o ZIP preservado. Servidos sob `/frank-dutch/`, os 85 passaram também na comparação HTTP. Chromium passou FD-16 (40 destinos internos, 404, fallback controlado e uma página digitalizada do Internet Archive carregada no iframe) e FD-11 (EN → pt-BR e pt-BR → EN, narração, popup, exemplos, recall e caderno sem importação legada). Alterar um byte de um pack numa cópia descartável bloqueou a aprovação do build e falhou na comparação HTTP apontando o arquivo afetado. Desligar o servidor de preview retirou a cópia do ar; o ZIP aprovado continuou íntegro. Isso testa a recuperação local e a preservação do artefato. Não retiramos o site de produção para ensaiar o rollback.

## Evidência no endereço final

- O artefato baixado do job de publicação e os 85 arquivos servidos em produção coincidiram com o ZIP aprovado. O build de `main` anterior ao corte passou com deploy pulado ([execução #49161046439](https://github.com/0xsbcntrl/frank-dutch/actions/runs/49161046439)).
- Chromium 153 verificou nos dois idiomas, em sessão nova e com recarga normal sem desativar o cache: homes, lições, áudio gravado, recall, popup, exemplo, as duas narrações, seletor e caderno. O teste com chaves coreanas mostrou uma lista holandesa vazia e preservou os valores antigos intactos.
- FD-16 passou em produção: 40 destinos internos, alias EN, sitemap, canônicas, 404, iframe ao vivo e fallback. O link para a fonte original respondeu HTTP 200 na mesma aba também sem simulação. Não houve requisição à telemetria herdada. Logs e roteiro de navegador preservados junto ao candidato.
