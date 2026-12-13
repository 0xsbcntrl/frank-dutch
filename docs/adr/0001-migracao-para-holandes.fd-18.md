# FD-18 — Verificação do candidato

**Decisão: candidato aprovado na FD-18.** O responsável pelo aceite confirmou que testou o áudio e os toques rápidos em telefone físico e manteve a aprovação anterior da gravação. Modelo do telefone, sistema e navegador não foram informados. Não houve deploy; a FD-19 ainda depende de autorização de publicação.

## Artefato testado

- Fonte do site: `4955e42b05ffe2e2f23950633cb5e636023b922b` (FD-17). As mudanças da FD-18 são em testes, CI e documentação; não alteram a saída Hugo.
- Base canônica: `https://0xsbcntrl.github.io/frank-dutch/`. Escopo: sons, primeiras palavras, *De drie biggetjes* e caderno, em EN e pt-BR. FD-12–15 continuam em rascunho e não fazem parte deste parecer de lançamento.
- ZIP local: SHA-256 `9eabd8fe6f178b64539c661b0ee34becb4ad845d3b0806247c0b56e295b8f236`. SHA-256 da lista ordenada de arquivos e hashes (`shasum -a 256 ./caminho`): `4a04ebb372a1f31b0391222fef9d7f2007b73780e603ee4295e4709200c83078`. O hash da lista identifica o conteúdo mesmo se outro ZIP usar timestamps diferentes.

## Evidência automatizada

Skills do pstack aplicadas: `test-behavior-not-implementation` para testar o HTML, os links e a reprodução que o leitor recebe; `prove-it-works` para rodar no candidato sem reescrever arquivos e repetir os testes com defeitos injetados numa cópia descartável.

| Verificação | Evidência local |
| --- | --- |
| Build e testes | Node 22.23.1, Hugo 0.170.1, Go 1.26.3 e Python 3.13.18. `node --test`: 23 testes. `python3 -m unittest discover -s tests -v`: 37 testes, sem falhas nem pulos, com Playwright 1.63.0. Os cinco testes de `test_site.py` também passaram rodando dois builds limpos, ambos com os 85 arquivos do inventário aprovado. |
| Teste negativo | Numa cópia descartável, um SVG apontando para fora do prefixo, um lema pt-BR que divergia do EN e um byte alterado num pack foram rejeitados. |
| FD-10 no candidato | Chromium 153.0.8010.12: sequência sem JS, teclado, páginas 404 bilíngues, textos alternativos, toque emulado e reflow a 320 e 640 CSS px. O caso de 640 CSS px simula a largura disponível a zoom de 200% numa janela de 1280 px e inclui uma palavra holandesa longa. |
| FD-11 no candidato | Chromium 153.0.8010.12 e WebKit 26.6, nos dois sentidos de troca de idioma. Recall, áudio de palavra e frase, narrações até o fim, foco, recuperação de rede e caderno. Sessão vazia e sessão com dados coreanos: não importou nem apagou os dados. Dois toques em controles de áudio distintos não deixaram duas fontes ativas na emulação. |
| FD-16 no candidato | Chromium conferiu 40 destinos internos, as canônicas, o sitemap, `robots.txt`, as páginas 404 e os avisos de licença das fontes. Uma página digitalizada do Internet Archive carregou e decodificou no iframe com sandbox. O teste de fallback usa uma resposta controlada para o Wikisource e confirma o crédito, o foco e a abertura do original na mesma aba. A [transcrição original](https://en.wikisource.org/wiki/English_Fairy_Tales/The_Story_of_the_Three_Little_Pigs) foi consultada à parte para conferir a nota do conto. |

O workflow executa toda a descoberta Python e, em PR ou execução manual, testa no Chromium tanto o preview isolado quanto os arquivos exatos do candidato que vai para download. Não reescreve canônicas para o teste no navegador. Os logs e o ZIP desta rodada local estão em `/tmp/fd18-evidence/`; essa pasta não substitui o armazenamento durável do ZIP aprovado, previsto na FD-16.

## Pareceres do lote publicado

Chamadas separadas seguiram os [prompts de revisão](0001-migracao-para-holandes.prompts-de-revisao.md). A versão abaixo é a retornada pela API; não é a autodeclaração do modelo. Os três papéis receberam o HTML do percurso do candidato e os dados de glosas, exemplos e dicas. Os clipes das chamadas de escuta foram extraídos do ZIP identificado acima.

| Papel | Insumo e resultado |
| --- | --- |
| Professor NL · Gemini 3.6 Flash | **Texto aprovado:** ortografia, formas, sentidos, exemplos e dicas do piloto. |
| Professor EN · Gemini 3.6 Flash | **Aprovado:** percurso, traduções, alt, perguntas de recall, popups e nota do conto. |
| Professor PT-BR · Gemini 3.6 Flash | **Aprovado:** percurso, traduções, alt, perguntas de recall, popups e nota do conto. Sugestão não bloqueante: apresentar `een` como artigo indefinido `um/uma` no trecho de Primeiras palavras. |
| Escuta · aceite humano da FD-02 | **Aprovação mantida.** `maan` (`079d6bed7788`) tem os mesmos bytes já aprovados. O responsável pelo aceite confirmou o teste em telefone e decidiu não reabrir o parecer de voz. |

Os 21 clipes publicados coincidem por SHA-256 com os clipes já ouvidos nas revisões [FD-02](0001-migracao-para-holandes.fd-02.md) e [FD-11](0001-migracao-para-holandes.fd-11.md), identificados no manifesto da FD-11. As narrações mantêm os hashes `dbefea02c51f` e `7bda0f4f7d6f`. A checagem de bytes vincula a revisão anterior ao candidato; não substitui ouvir no telefone.

## Como repetir a verificação

```sh
export PLAYWRIGHT=/caminho/para/node_modules/playwright # versão 1.63.0
site=$(mktemp -d)
hugo --environment production --minify --panicOnWarning --destination "$site"
node --test
FD18_CANDIDATE="$site" python3 -m unittest discover -s tests -v
node tests/fd-10-preview.cjs "$site" --candidate
FD11_ENGINES=chromium,webkit node tests/fd-11-preview.cjs "$site" --candidate
python3 scripts/serve-preview.py "$site" # manter em outro terminal
```

```sh
FD16_LIVE_EMBED=1 node tests/fd-16-preview.cjs http://127.0.0.1:8416/frank-dutch/ \
  --candidate --canonical-base=https://0xsbcntrl.github.io/frank-dutch/
```

Em um telefone físico, abra o mesmo ZIP em um preview privado sob `/frank-dutch/`. Em **Primeiros sons**, alterne `man` e `maan`: confirme que se ouve uma sílaba em cada palavra, com vogais distintas e o `n` final. Em **Primeiras palavras**, abra o popup de `huizen` e toque a palavra e a frase `Ik zie drie huizen.`; depois abra o recall e escute `Eén huis blijft staan.`. Toque dois controles em rápida sucessão: só o último deve continuar tocando, sem carregamento travado. Ao repetir o teste em outro candidato, registre aparelho, SO, navegador, hash do ZIP e resultado.
