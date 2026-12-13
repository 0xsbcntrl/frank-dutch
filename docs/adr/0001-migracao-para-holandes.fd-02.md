# FD-02 · Voz e dicas pelo ouvido

**Voz aprovada para o piloto:** `s7Z6uboUuE4Nd8Q2nye6` no Eleven v4. O usuário aprovou a escuta e o Professor NL aprovou os 16 MP3. O par `man`/`maan` foi reaproveitado sem regeneração. O lote está arquivado em [`fd-02-elevenlabs/`](fd-02-elevenlabs/), fora dos assets do site. A convenção das dicas abaixo foi aprovada; a integração nas lições e nos popups fica para a FD-06.

Piper foi descartado por falta de inteligibilidade. Sami (Gemini) foi descartada após `maan` soar sussurrado e `man` sair com sotaque americano. As amostras e os geradores das alternativas não fazem parte do projeto.

## Gerar o piloto com ElevenLabs

Crie uma chave com acesso somente a **Text to Speech**. O plano Free oferece API, mas [não dá acesso a vozes da Voice Library pela API](https://elevenlabs.io/docs/eleven-creative/voices/voice-library). O piloto foi gerado no Starter. Antes de publicar, confira as [condições de uso do áudio](https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform). Não coloque a chave no repositório.

Na raiz do projeto, no mesmo terminal (depois de `read`, cole a chave e aperte Enter):

```sh
read -rs ELEVENLABS_API_KEY
export ELEVENLABS_API_KEY

work=$(mktemp -d)
python3.13 -m venv "$work/venv"
"$work/venv/bin/python" -m pip install -r scripts/requirements-fd-02-elevenlabs.txt

# Teste só do contraste das vogais.
"$work/venv/bin/python" scripts/generate-fd-02-elevenlabs.py "$work/eleven-teste" \
  --clip man --clip maan
open "$work/eleven-teste"

# Para gerar um novo lote completo em outra pasta:
"$work/venv/bin/python" scripts/generate-fd-02-elevenlabs.py "$work/eleven-piloto"
open "$work/eleven-piloto"
unset ELEVENLABS_API_KEY
```

A [API](https://elevenlabs.io/docs/api-reference/text-to-speech/convert) recebe `language_code: nl` e os 235 caracteres do roteiro holandês original, em 16 chamadas. O gerador usa ritmo `0.95` (`--speed 1` não desacelera) e o codificador compartilhado acrescenta 75 ms no início e 270 ms no fim. O manifesto registra voz, modelo, configuração e checksums dos MP3. Esses checksums não identificam os pesos do modelo hospedado. `--dry-run` lista o roteiro sem chamar a API. O navegador não precisa de chave nem de acesso à ElevenLabs.

## Ficha técnica e direitos

| Campo | Evidência |
| --- | --- |
| Motor e dependências | [ElevenLabs REST v1](https://elevenlabs.io/docs/api-reference/text-to-speech/convert), `eleven_v4`, `language_code: nl`. Geração em 13/12/2026 pelo plano Starter. CPython 3.13, [dependências fixadas](../../scripts/requirements-fd-02-elevenlabs.txt), FFmpeg 7.1. Nenhum binário ou SDK do fornecedor é distribuído pelo site. |
| Voz e versão | ID `s7Z6uboUuE4Nd8Q2nye6`, da [Voice Library](https://elevenlabs.io/docs/eleven-creative/voices/voice-library); o ID é o identificador do falante usado pelo projeto, não uma atribuição de identidade. O fornecedor não expõe revisão imutável nem checksum dos pesos pela API de síntese. |
| Artefato fixado | [Manifesto do piloto](fd-02-elevenlabs/manifest.json) com data e SHA-256 por MP3. PCM mono de 24 kHz, MP3 mono de 40 kb/s, velocidade `0.95`, 75 ms no início e 270 ms acrescentados ao fim. Para este serviço hospedado, o artefato reproduzível é o áudio arquivado, não uma nova geração byte a byte. Se houver regeneração, repetir a escuta dos clipes alterados. |
| Direitos sobre o motor, modelo e dataset | Uso do serviço sujeito aos [Termos da ElevenLabs](https://elevenlabs.io/terms) e ao [adendo da Voice Library](https://elevenlabs.io/vla). O projeto não recebe nem redistribui pesos, amostras da voz ou material de treino. Origem e licença do dataset específico não foram verificadas; não se presume licença de redistribuição do modelo ou dataset. |
| Direitos sobre os MP3 | O [plano pago permite uso comercial de áudio gerado fora de serviços beta](https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform), sujeito às condições de uso e aos direitos do texto. O roteiro é a adaptação própria da [FD-01](0001-migracao-para-holandes.fd-01.md). O adendo mantém utilizáveis as saídas geradas antes do fim do período de aviso da voz. Não foi identificada exigência de crédito no título para o plano pago; o registro técnico credita **ElevenLabs — Eleven v4**, sem sugerir endosso. |

## Convenção das dicas

Mostre a grafia holandesa, a dica e o botão de áudio juntos. Use **Approximate sound** em EN e **Som aproximado** em pt-BR. A marcação é idêntica nas duas versões; a explicação curta pode usar exemplos da língua do aluno. Só o texto holandês original entra no sintetizador.

- Preserve as letras do holandês na marcação. Use maiúsculas na sílaba forte e hífen quando ajudar a separar sílabas. Na frase, marque só as palavras que recebem destaque no áudio; preserve espaços, pontuação e acentos.
- Quando houver um som parecido na língua do aluno, cite um exemplo: o `s` de `huis` lembra o de *sapo* em pt-BR ou de *see* em EN. Sem um equivalente útil, mantenha a grafia e dê uma instrução curta sobre o que ouvir ou como mover a boca. Para `ui`, não use grafias como `öy` ou `ói`.
- Mostre e toque a forma clicada: `HUI-zen` para `huizen`, mesmo quando o verbete salvo for `huis`. Para uma frase, mostre a frase inteira e use o áudio dela, sem juntar clipes de palavras isoladas.

| Grafia | Marcação comum | Instrução pt-BR | Instruction EN |
| --- | --- | --- | --- |
| `man` / `maan` | `MAN` / `MAAN` | Ouça o `a` curto de `man`. Em `maan`, leve a língua um pouco mais para a frente e sustente mais a vogal. | Listen to the short, darker vowel in `man`. Move your tongue slightly forward and hold the vowel longer for `maan`. |
| `huis` | `HUIS` | Comece perto do **é** de *pé*, com os lábios arredondados. Deslize em direção a um **i** relaxado sem desfazer o arredondamento, numa sílaba só. | Start near the vowel in *bet* with rounded lips. Glide toward a relaxed “ee,” keeping your lips rounded, in one syllable. |
| `huizen` | `HUI-zen` | Repita o `ui` de `huis`. O `z` lembra o de *zebra*, e a última sílaba sai curta e fraca. | Keep the `ui` from `huis`. The `z` sounds like the one in *zoo*, and the last syllable is short and unstressed. |
| `een huis` / `één huis` | `een HUIS` / `ÉÉN HUIS` | No artigo, faça uma vogal breve e relaxada. No número, sustente a vogal e dê destaque a `één`. | Give the article a quick, relaxed vowel. Hold the full vowel and stress `één` when it means “one.” |
| `Dit is een huis.` | `Dit is een HUIS.` | Ouça como `een` passa rápido antes de `huis`. | Listen for the quick, unstressed `een` before `huis`. |
| `Eén huis blijft staan.` | `ÉÉN huis blijft STAAN.` | Dê destaque a `één` e a `staan`. Em `blijft`, deslize de um som perto do **é** em direção a **i**, numa sílaba só. | Stress `één` and `staan`. In `blijft`, listen for the vowel moving toward an “ee” sound within one syllable. |

## Registro de escuta · Professor NL

**APROVADO · 13/12/2026.** O [Professor NL](0001-migracao-para-holandes.prompts-de-revisao.md#professor-nl--holandês-dos-países-baixos) analisou os MP3 reais com `gemini-3.5-flash-lite` em grupos identificados só por números. Uma segunda escuta com `gemini-4-hydrogen` resolveu as divergências do primeiro passe sobre `een`/`één`, `Utrecht` e alguns detalhes do conto. Medições de duração, frequência dos formantes e intensidade serviram como verificação adicional, não em lugar da escuta. O mesmo `voice_id` e ritmo (`0.95`) valem para todas as linhas.

Não foram observados cortes, distorção ou repetição involuntária. As durações totais ficaram entre 1,06 e 3,12 s. A tabela registra a cauda medida após a última amostra acima de −60 dBFS; ela inclui o silêncio que já vem da API, além da pausa acrescentada no MP3. Nenhum áudio precisou ser regenerado.

| Clipe | Texto | Observação de escuta | Cauda | Parecer |
| --- | --- | --- | ---: | --- |
| [man](fd-02-elevenlabs/man.mp3) | `man` | Vogal curta e escura, distinta de `maan`; `n` final claro, sem sotaque inglês perceptível. | 528 ms | APROVADO |
| [maan](fd-02-elevenlabs/maan.mp3) | `maan` | Vogal mais longa e mais anterior; voz plena, não sussurrada, com `n` final. | 583 ms | APROVADO |
| [huis](fd-02-elevenlabs/huis.mp3) | `huis` | `ui` em uma sílaba e `s` final claro. | 301 ms | APROVADO |
| [huizen](fd-02-elevenlabs/huizen.mp3) | `huizen` | Mesmo `ui` na sílaba forte, `z` audível e segunda sílaba fraca. | 453 ms | APROVADO |
| [een huis](fd-02-elevenlabs/een-huis-article.mp3) | `een huis` | Artigo breve e centralizado; destaque em `huis`. | 458 ms | APROVADO |
| [één huis](fd-02-elevenlabs/een-huis-number.mp3) | `één huis` | Vogal do número mais longa, anterior e forte; distinta do artigo. | 299 ms | APROVADO |
| [Utrecht](fd-02-elevenlabs/utrecht.mp3) | `Utrecht` | Primeira sílaba forte com vogal arredondada, final `cht` intacto. | 471 ms | APROVADO |
| [twee](fd-02-elevenlabs/twee.mp3) | `twee` | Ataque `tw` e vogal inteira, sem corte. | 441 ms | APROVADO |
| [drie](fd-02-elevenlabs/drie.mp3) | `drie` | Ataque `dr` distinto, `ie` claro e final intacto. | 379 ms | APROVADO |
| [Frase da lição](fd-02-elevenlabs/first-words-article.mp3) | `Dit is een huis.` | `een` reduzido, foco em `huis`, `s` final audível. | 467 ms | APROVADO |
| [S1.1](fd-02-elevenlabs/s1-1.mp3) | `Drie biggetjes bouwen drie huizen.` | Os dois `drie` estão no roteiro e são inteligíveis; final de `huizen` intacto. | 309 ms | APROVADO |
| [S1.2](fd-02-elevenlabs/s1-2.mp3) | `Kijk, een huis van steen!` | Chamada inicial separada, artigo reduzido e `n` final claro. | 469 ms | APROVADO |
| [S1.3](fd-02-elevenlabs/s1-3.mp3) | `Daar is de wolf.` | Entonação natural e `f` final de `wolf` audível. | 301 ms | APROVADO |
| [S2.1 / R3](fd-02-elevenlabs/s2-1-r3.mp3) | `De wolf blaast twee huizen om.` | Sequência inteligível, `ui` no plural e `m` final de `om` audível. | 564 ms | APROVADO |
| [S2.2 / R2](fd-02-elevenlabs/s2-2-r2.mp3) | `Eén huis blijft staan.` | `Eén` tem vogal plena e destaque sem repetição; `staan` termina sem corte. | 421 ms | APROVADO |
| [S2.3](fd-02-elevenlabs/s2-3.mp3) | `De drie biggetjes zitten veilig in het huis.` | Acentos de frase naturais e `s` final de `huis` confirmado na segunda escuta. | 424 ms | APROVADO |
