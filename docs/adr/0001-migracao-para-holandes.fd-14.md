# FD-14 · Encontrar a plataforma do trem

No preview com `--buildDrafts`, **No bairro → Encontre a plataforma do seu trem** reaproveita o pedido de informação da FD-13 e os números da FD-12. A prática fica na própria lição: o aluno pergunta de qual plataforma sai o trem para Utrecht Centraal e responde em voz alta ao ver `Spoor 3`. O número da plataforma é fictício. A [NS](https://www.ns.nl/en/station-information/ut/utrecht-centraal) foi consultada para conferir o nome da estação; a lição não ensina horários ou abreviações.

## URLs

| Caminho (também com `/pt-br/`) | Situação |
| --- | --- |
| `/lessons/travel/` | Grupo incluído no preview com rascunhos. |
| `/lessons/travel/train-platform/` | Nova lição de trem, sem alias. |
| `/lessons/travel/airport/`, `/lessons/travel/metro/`, `/lessons/travel/practice/` | Permanecem no legado e não entram no preview holandês. Não há redirecionamentos. |

## Texto, clipe e sentido

| Texto NL | SHA-256 do clipe (prefixo) | EN | pt-BR |
| --- | --- | --- | --- |
| `Pardon, van welk spoor vertrekt de trein naar Utrecht Centraal?` | `6e523ecbab17` | Excuse me, which platform does the train to Utrecht Centraal leave from? | Com licença, de qual plataforma sai o trem para Utrecht Centraal? |
| `Spoor drie.` | `d30790e6d290` | Platform three. | Plataforma três. |
| `De trein vertrekt van spoor drie.` | `197075589303` | The train leaves from platform three. | O trem sai da plataforma três. |
| `Daar is de trein.` | `dcdd01e15dc1` | There’s the train. | Olha lá o trem. |
| `spoor` / `Spoor` | `5c67ca61046b` | platform | plataforma |
| `trein` | `d283a023a0e9` | train | trem |

Dois revisores de áudio (Gemini 3.5 Flash Lite e Gemini 3.6 Flash) receberam os seis clipes decodificados, sem roteiro. Ambos transcreveram a pergunta inteira, incluindo `Utrecht Centraal`, ouviram o número 3 nas duas respostas e não indicaram cortes. O segundo sugeriu um sotaque belga/sulista, mas citou um `g` brando numa frase sem esse som. O primeiro considerou todos os clipes adequados para `nl-NL`. Mantivemos a voz `nl-NL` aprovada na FD-02, sem rotular o lote como variante.

O bundle acrescenta sete chaves e seis gravações à FD-13: `spoor` e `Spoor` compartilham os mesmos bytes. O ritmo é `0.95`, com 270 ms de pausa acrescentada. A menor cauda medida após a última amostra acima de −60 dBFS foi de 279 ms. Os hashes acima correspondem ao [manifesto do áudio](../../fixtures/fd-14/audio/manifest.json).

## Reproduzir a validação

```sh
PLAYWRIGHT=/caminho/para/node_modules/playwright \
  python -m unittest discover -s tests -p test_fd_12_expansion.py -v
```

A suíte reconstrói os derivados, verifica 109 chaves de leitura e decodifica as 104 entradas de áudio. O teste em Chromium a 320 CSS px segue o link do bairro, confere a placa e os significados, abre os recalls e o popup pelo teclado e verifica que o áudio reproduzido em cada idioma tem o hash do clipe revisado. A reembalagem offline com a FD-13 e o cache das novas gravações foi idêntica byte a byte.

Passaram 31 testes Python do preview e 23 testes Node. O build legado limpo passou; a suíte legada mantém a falha preexistente `KeyError: 'subway'` (19 de 20 testes passaram). Nenhuma mudança no deploy público.
