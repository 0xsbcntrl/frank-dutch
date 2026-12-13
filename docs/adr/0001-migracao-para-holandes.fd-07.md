# FD-07 · Áudio holandês no leitor

Lições, recalls e popups usam dois índices compartilhados por EN e pt-BR. O botão do verbete toca a forma clicada (`huizen`, não `huis`); o botão do exemplo toca a frase inteira. O player cancela pedidos e interrompe o clipe anterior quando começa outro. Ele não usa `speechSynthesis`. A geração de narração por spread continua na FD-08.

## Planejar, gerar e validar

Na raiz do projeto, com Hugo e uma venv Python 3.13 (instale `scripts/requirements-fd-02-elevenlabs.txt`):

```sh
work=$(mktemp -d)
hugo --environment collection --panicOnWarning --destination "$work/site"
python scripts/build-word-examples.py --site "$work/site" --output "$work/catalog.json"
python scripts/generate-audio.py --site "$work/site" --catalog "$work/catalog.json" --plan

# Com ELEVENLABS_API_KEY exportada conforme FD-02 (as chamadas novas são cobradas):
python scripts/generate-audio.py --site "$work/site" --catalog "$work/catalog.json" \
  --synthesize --cache "$work/recordings" --output "$work/audio"
unset ELEVENLABS_API_KEY

python scripts/generate-audio.py --site "$work/site" --catalog "$work/catalog.json" \
  --check --output "$work/audio"
# Depois que as gravações existirem, é possível reempacotar sem chave ou rede:
python scripts/generate-audio.py --site "$work/site" --catalog "$work/catalog.json" \
  --offline --cache "$work/recordings" --output "$work/repacked"
```

A [voz aprovada na FD-02](0001-migracao-para-holandes.fd-02.md) roda no serviço da ElevenLabs, não em um modelo offline. O gerador reaproveita MP3 aprovados quando o texto bate exatamente, verifica o SHA-256 do arquivo e só consulta a API para textos que não estão no arquivo piloto nem no cache. O cache é privado e pode ser guardado entre gerações. Cada chamada envia a grafia holandesa inteira, ou a exceção editorial de `data/pronunciations.json`, nunca a dica de pronúncia. O ritmo é `0.95`, com mais 270 ms no fim.

O plano vem do HTML bilíngue e do catálogo, com as mesmas chaves NFC/espaços da FD-06. Lemas, formas clicáveis e `sound` vão em `audio/index.json`; frases, recalls e exemplos por sentido vão em `audio/examples/index.json`. As linhas sem botão individual não entram: a narração contínua tem seu próprio contrato. Cada índice aponta para pacotes pelo hash dos bytes; `audio/manifest.json` registra o texto enviado à síntese, a voz e o hash de cada clipe. `--check` rejeita chaves ausentes ou extras, pacotes trocados, slices fora dos limites, bytes sem entrada e MP3 que não decodificam. O Hugo publica os índices com fingerprint e recusa um índice sem `language: nl` no leitor holandês.

O bundle histórico de 39 clipes está em [`fixtures/fd-07/audio/`](../../fixtures/fd-07/audio/), fora do build de produção legado. Para a coleção atual, que inclui o conto e seus verbetes, use o bundle e os comandos da [FD-08](0001-migracao-para-holandes.fd-08.md). O build de coleta normal continua sem player, mídia ou indexação. Para testar o bundle completo, em **uma cópia isolada do projeto**, troque `static/audio/` pelo bundle verificado, copie esse mesmo bundle para `fixtures/fd-03/static/audio/` e acrescente ao `config/collection/hugo.toml` da cópia:

```toml
[[module.mounts]]
source = 'static'
target = 'assets/frank-study'
```

Então rode, ainda na cópia:

```sh
HUGO_PARAMS_AUDIOPREVIEW=true hugo --environment collection --minify --panicOnWarning \
  --baseURL https://example.invalid/frank-dutch/ --destination preview
PLAYWRIGHT=/caminho/para/node_modules/playwright node tests/fd-07-preview.cjs preview
```

## Evidência de aceite

```sh
node --test tests/audio.test.mjs
PLAYWRIGHT=/caminho/para/node_modules/playwright python -m unittest discover -s tests -p test_fd_07_audio.py -v
```

O bundle completo contém **39 clipes**: 7 reutilizados do piloto e 32 novos, sintetizados com a voz aprovada. `--check` validou o bundle inteiro, e `--offline` com o cache da geração reproduziu todos os arquivos byte a byte. A duração dos MP3 ficou entre 1,13 e 4,01 s; a menor cauda após a última amostra acima de −60 dBFS foi de 279 ms.

O teste de integridade injeta índice truncado, clipe ausente, offset inválido, pacote trocado/ausente e uma fatia indecodificável com hash correto. No preview completo em Chromium com toque emulado (Pixel 7), sob `/frank-dutch/`, EN e pt-BR buscaram os mesmos índices e tocaram os mesmos bytes com Web Audio. O teste toca também duas gravações novas, `Ik zie drie huizen.` e `Drie huizen.`, e exercita `206`, fallback `200`, cancelamento de download no clique seguinte, ausência de sobreposição, falha de rede, resposta truncada e clipe ausente.

Para a escuta, os bytes tocados de [`huizen`](fd-02-elevenlabs/huizen.mp3), [`man`](fd-02-elevenlabs/man.mp3), da frase do popup [`Dit is een huis.`](fd-02-elevenlabs/first-words-article.mp3) e da resposta [`Eén huis blijft staan.`](fd-02-elevenlabs/s2-2-r2.mp3) batem com os MP3 aprovados [no registro da FD-02](0001-migracao-para-holandes.fd-02.md#registro-de-escuta--professor-nl). As quatro amostras exigidas pela FD-07 já têm parecer por escuta. As outras 32 gravações ficam para a revisão editorial do Professor NL na FD-11; não é necessário que o usuário as ouça para fechar a FD-07. O teste em telefone físico fica para o candidato final (FD-18), depois das implementações. A mídia coreana do build de produção permanece intacta.
