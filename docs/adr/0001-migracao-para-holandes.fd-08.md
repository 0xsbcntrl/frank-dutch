# FD-08 · De drie biggetjes

[The Three Little Pigs](../../fixtures/fd-03/content/stories/drie-biggetjes.md) e [Os três porquinhos](../../fixtures/fd-03/content-pt-br/stories/drie-biggetjes.md) compartilham as seis linhas holandesas e os dois MP3. A lição de primeiras palavras aponta para o conto. A lista tem só a faixa **First stories / Primeiras histórias**; a cena de testes continua acessível por URL, fora da navegação. O conto não entra no build público legado.

## Fonte e arte

A adaptação usa o enredo de “The Story of the Three Little Pigs”, coletado por Joseph Jacobs em *English Fairy Tales* (David Nutt, 1890). A nota final explica duas mudanças: a terceira casa é de pedra, e os três porquinhos se abrigam juntos. O diálogo dá crédito ao Wikisource pela transcrição e ao Internet Archive pelo fac-símile. O Wikisource abre na mesma aba.

As [três casas](../../fixtures/fd-03/static/art/drie-biggetjes-1.svg) e a [casa que fica de pé](../../fixtures/fd-03/static/art/drie-biggetjes-2.svg) são ilustrações vetoriais originais, desenhadas pelo assistente para publicação neste projeto. Usam formas SVG próprias, sem imagens, fontes ou trechos copiados da edição de Jacobs nem de adaptações comerciais. O alt de cada cena tem versões EN e pt-BR.

## Montar e verificar sem rede

Instale `scripts/requirements-fd-02-elevenlabs.txt` em uma venv Python 3.13. Na raiz do projeto:

```sh
work=$(mktemp -d)
hugo --environment collection --panicOnWarning --destination "$work/site"
python scripts/build-passages.py --site "$work/site" --output "$work/passages"
python scripts/build-passages.py --site "$work/site" --output fixtures/fd-08/audio/passages --check
python scripts/generate-audio.py --site "$work/site" --offline \
  --seed-bundle fixtures/fd-08/audio --output "$work/clips"
```

O gerador monta um MP3 por spread, na ordem do HTML, com as frases completas da FD-02. Preserva os frames originais e as pausas, sem nova síntese nem recodificação. `--check` confere a paridade entre idiomas, o conjunto exato de arquivos, os bytes e a decodificação. A chave da URL é o SHA-256 truncado de `revisão + LF + roteiro`. Ao trocar a gravação ou o método de montagem, atualize `data/passage_audio.json` e a revisão no manifesto de gravações usado com `--recordings`, mesmo se o roteiro ficar igual. O manifesto segue o formato da FD-02, com o campo `revision` adicional. Grave e revise toda linha nova antes de remontar o spread.

O bundle do piloto tem 43 chaves de clipe. `Eén` reaproveita o áudio de `één`. Os exemplos de `biggetje` usam frases completas existentes: `Het biggetje ziet de wolf.` (FD-07) e `Drie biggetjes bouwen drie huizen.` (FD-02). Para as formas isoladas, os clipes vêm da mesma voz: `biggetje` é um recorte de 0,411–0,918 s da frase da FD-07, e `biggetjes`, de 0,538–1,115 s de S1.1. Os recortes receberam fades curtos nas bordas e o mesmo silêncio de início/fim do restante do material. O reconhecimento em `nl` distinguiu as duas formas; a revisão editorial desses recortes fica para o Professor NL na FD-11. A FD-08 não precisou de síntese paga.

## Evidência do preview

```sh
PLAYWRIGHT=/caminho/para/node_modules/playwright FD08_LIVE_EMBED=1 \
  python -m unittest discover -s tests -p test_fd_08_story.py -v
```

O teste monta um preview temporário separado em `/frank-dutch/`. Omita `FD08_LIVE_EMBED` para repetir só as verificações locais sem acessar o Internet Archive.

| Narração tocada até o fim no Chromium | Duração | Gravações aprovadas de origem |
| --- | ---: | --- |
| [Spread 1](../../fixtures/fd-08/audio/passages/17e44e6dd23a2ba16906.mp3) | 6,984 s | S1.1 → S1.2 → S1.3 |
| [Spread 2](../../fixtures/fd-08/audio/passages/262f3e6652da42a5f9e9.mp3) | 8,016 s | S2.1 → S2.2 → S2.3 |

As gravações acima contêm, byte a byte e em ordem, as seis linhas [ouvidas e aprovadas na FD-02](0001-migracao-para-holandes.fd-02.md#registro-de-escuta--professor-nl). A checagem desta entrega acrescentou decodificação, transcrição aproximada por Whisper e reprodução contínua em Chromium com toque emulado (Pixel 7), nos dois idiomas. A transcrição recuperou a sequência até `Daar is de wolf` e `… veilig in het huis`, com variações na grafia de `biggetjes`. A prova editorial de pronúncia é a escuta registrada na FD-02, não a transcrição. O navegador também confirmou os mesmos URLs e bytes em EN/pt-BR e a interrupção do som anterior ao alternar entre spreads e popup.

O iframe real do Internet Archive abriu e decodificou uma página. O BookReader falhou na primeira tentativa porque o sandbox dava ao iframe uma origem opaca, rejeitada pelo CORS do Archive. Somente embeds em `https://archive.org/embed/` recebem `allow-same-origin`; o sandbox continua bloqueando popups e navegação do topo. Com o iframe bloqueado no teste, a nota de indisponibilidade e o link original ficaram acessíveis nos dois idiomas. O teste também confirmou abertura por Enter, fechamento por Escape, retorno do foco e descarregamento do iframe.
