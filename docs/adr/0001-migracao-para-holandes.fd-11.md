# FD-11 — Verificação do piloto bilíngue

**Decisão:** piloto aprovado em preview para iniciar os lotes, não para publicar. O telefone físico e a revalidação do artefato candidato continuam na [FD-18](0001-migracao-para-holandes.tasks.md#preparação-e-lançamento), conforme o aceite da FD-07. Esta rodada usou preview local limpo sob `/frank-dutch/`, sem tocar no Pages.

## O que foi corrigido

- **Ensino antes do recall:** as duas versões de Primeiras palavras apresentam `Eén huis blijft staan.` e `De wolf blaast twee huizen om.` antes de pedir essas frases. O novo recall explica a relação entre `blaast` e a partícula `om`. A lição também apresenta o plural `biggetjes` em `Drie biggetjes bouwen drie huizen.` antes do conto. Os exemplos reaproveitam gravações de frase inteira aprovadas na FD-02.
- **Dicas:** `ÉÉN` tem a mesma pista para a variante clicada `Eén`. As pistas de `man`/`maan` e `blijft` em português não mandam substituir vogais holandesas por vogais brasileiras.
- **Escuta:** o clipe isolado de `één` soava como `eng`. A transcrição cega encontrou `/ɛŋ/`; a escuta comparativa confirmou a divergência em relação a `een huis`, `één huis` e `Eén huis blijft staan.`. Recortes dos controles foram descartados por perderem o final nasal ou deixarem um resíduo de `huis`. A nova síntese de `1.` com a voz da FD-02 foi escolhida em escuta cega de três candidatos: `/eː/` tônico, `/n/` completo, sem som vizinho. A grafia ensinada e a chave do clipe continuam `één`/`Eén`.
- **Teclado e JS:** o `close` assíncrono do diálogo podia devolver o foco à palavra depois que o leitor já havia focado outro botão ou link. Agora só há devolução manual se o navegador deixou o foco no `body` ou no diálogo fechado. O piloto não inicializa o menu da Hextra porque usa seu próprio Browse; o script da Hextra buscava elementos ausentes e lançava uma exceção.

## Pareceres independentes

Os papéis são de LLM conforme os [prompts de revisão](0001-migracao-para-holandes.prompts-de-revisao.md). Foram usadas chamadas separadas sobre a matriz FD-01, os Markdown EN/pt-BR, exemplos, glosas, dicas e o texto renderizado das páginas. Para escuta, o Professor NL recebeu o áudio real, não só a transcrição. Versões abaixo são as informadas na resposta da API, não autodeclarações dos modelos.

| Papel | Insumo e resultado |
| --- | --- |
| Professor NL · Gemini 3.6 Flash (texto) | **Aprovado:** ortografia, formas e sentidos no conto, contraste `man`/`maan` e `een`/`één`, dicas, exemplos e respostas dos recalls. `omblazen` é derrubar pelo vento ou pelo sopro; não implica um único sopro. `blaast … om` pede uma glosa do verbo separável inteiro. |
| Professor EN · Gemini 4 Hydrogen | **Aprovado:** instruções da home às lições, prompts, traduções dos spreads e exemplos, glosas, caderno, alt e nota do conto. A releitura confirmou a equivalência de `blow down`. |
| Professor PT-BR · Gemini 4 Hydrogen | **Aprovado:** mesmo percurso, com glosas e instruções naturais. Releitura após o parecer NL confirmou `derrubar com um sopro` no contexto do lobo e `derrubar` no exemplo do vento. `Primeiras histórias` é o rótulo renderizado; `First stories` não aparece nessa interface. |
| Professor NL · Gemini 3.5 Flash Lite e 4 Hydrogen (escuta) | **Aprovado após substituição de `één`:** distinguiu `biggetje` de `biggetjes`, ouviu a vogal final do singular e o `/s/` do plural sem resíduo vizinho, e confirmou `/st/` de `blaast`. As duas narrações têm as três frases esperadas, com pausas entre frases e finais `wolf` e `huis` completos. |

**Escuta por clipe.** No recorte publicado pelo piloto, os clipes já aprovados na FD-02 foram identificados por SHA-256. Abaixo estão os demais clipes únicos usados no percurso e nos verbetes, conferidos contra o [manifesto do bundle](../../fixtures/fd-08/audio/manifest.json) (SHA-256 `5192e1f8dff0541857bc9be03817f9a3bbf30365f8ad7d55aa7961d833b73855`). As frases da página de teste da coleção não pertencem ao piloto. O ritmo permaneceu inteligível sem acelerar, e os finais ficam audíveis antes da pausa. `één` e `Eén` compartilham os mesmos bytes.

| Clipe ouvido | SHA-256 (prefixo) | Parecer |
| --- | --- | --- |
| `één` / `Eén` | `275c1bf5ee04` | Numeral tônico e nasal alveolar completos; sem resíduo. |
| `biggetje` | `ba3ab03a2bb2` | Singular; vogal final presente. |
| `biggetjes` | `b0fcb820062f` | Plural; `s` final presente. |
| `blaast` | `b804f574949d` | `st` final nítido. |
| `omblazen` | `727160929daa` | Palavra inteira e clara. |
| `wolf` | `f61aec457e4d` | Final inteiro. |
| `De wind blaast de boom om.` | `3015cd407318` | Frase completa, incluindo `om`. |
| `De wolf staat voor de deur.` | `f78985680b5e` | Frase completa, sem corte final. |
| `Drie huizen.` | `837f87635f91` | Plural nítido. |
| `Het biggetje ziet de wolf.` | `ad0df525ba38` | Frase completa, singular nítido. |
| `Ik wil één koffie.` | `b5124ee6e4ba` | Numeral tônico em frase completa. |
| `Ik zie drie huizen.` | `ff8434830151` | Frase completa, plural nítido. |
| Narração 1 · `17e44e6dd23a2ba16906.mp3` | `dbefea02c51f` | Três frases bem separadas; `wolf` inteiro. |
| Narração 2 · `262f3e6652da42a5f9e9.mp3` | `7bda0f4f7d6f` | Três frases bem separadas; `huis` inteiro. |

**Acabamento fora do aceite:** Professor EN sugere o comparativo `a shorter, darker vowel` na pista de `man` e uma nota opcional de ênfase em `één` no recall. Professor PT-BR sugere explicitar `um/uma` no trecho do artigo e encurtar a mensagem de repetição do popup.

## Verificação do navegador e reprodução

Playwright 1.63.0 em macOS 27.2.1 (arm64), Chromium 153.0.8010.12 e WebKit 26.6. Duas sessões limpas por motor, uma em cada idioma, com viewport de 320 × 760 CSS px e suporte de toque emulado. Firefox não iniciou nesta máquina (`Could not find profile folder`), portanto não foi validado. Não foi usado telefone físico.

O [roteiro automatizado](../../tests/fd-11-preview.cjs) percorre home → sons → primeiras palavras → recall oculto, resposta e escuta → dois spreads com narrações até o fim → consulta de `huizen` com dica, glosa, exemplos e áudio → salvar o lema `huis` → trocar idioma → mostrar o significado no caderno → voltar/avançar pelo histórico e reencontrar a lista. Confere todas as ocorrências da matriz de cada spread, reflow, foco inicial, Tab (Option+Tab no WebKit/macOS) e Escape. Bloqueia a rede dos exemplos e dos clipes e confirma as duas mensagens e a recuperação ao reabrir. Compara os bytes servidos com o manifesto, confirma reprodução sem voz do sistema e rejeita requisições fora do preview e referências a conteúdo coreano.

```sh
export PLAYWRIGHT=/caminho/para/node_modules/playwright
export FD11_ENGINES=chromium,webkit
python -m unittest discover -s tests -p 'test_fd_*.py' -v
node --test tests/*.test.mjs
```

Resultado: **28 testes Python do piloto** (cobertura, paridade e fluxos no navegador) e **23 testes Node**, sem falhas. O teste de áudio confirma 43 entradas do bundle da coleção; o de pronúncia confere 48 chaves. A suíte legada `test_site.py` tem 19/20 testes passando: `test_brazilian_portuguese_glosses_cover_legacy_word_buttons` falha com `KeyError: 'subway'`, reproduzido também com build limpo do HEAD anterior (`b8fb512`). A FD-11 não altera essas glosas coreanas.

Skills pstack aplicadas: `test-behavior-not-implementation` para testar ações e resultados no preview real, incluindo falhas de rede; `prove-it-works` para rodar o roteiro em dois motores e registrar as evidências e os limites.
