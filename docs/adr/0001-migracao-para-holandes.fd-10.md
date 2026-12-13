# FD-10 · Home do piloto Frank Dutch

## Abrir o piloto

```sh
hugo server --environment pilot --baseURL http://localhost:1313/frank-dutch/
```

Abra `/frank-dutch/` ou `/frank-dutch/pt-br/`. A home e o menu Explorar apontam para Pronúncia, Primeiras palavras, Histórias e Minhas palavras. A chamada principal abre Primeiros sons. A ordem das lições vem de `sequence`; a biblioteca lista os contos por `weight` dentro da faixa. O caderno não é um pré-requisito: guarde palavras durante a leitura e volte a elas depois.

O ambiente `pilot` usa o conteúdo holandês e os áudios já empacotados. Ele não inclui a cena de teste, não carrega a telemetria legada e marca as páginas como `noindex, nofollow`. `collection` continua sendo a entrada dos geradores e mantém a cena de teste. O workflow do Pages não mudou; nenhum dos dois ambientes é um artefato de publicação.

## Arte e fontes

- [Hero](../../fixtures/fd-03/static/art/dutch-reader.svg): ilustração vetorial original do assistente, criada para este projeto, sem imagens de terceiros. O alt descreve as casas de canal e o moinho que saem do livro aberto, em EN e pt-BR. É uma cena imaginária, não um local identificado.
- [Marca e favicon](../../fixtures/fd-03/static/dutch-mark.svg): desenho original de um livro aberto, criado para este projeto. Na barra e no rodapé, o texto ao lado da imagem diz Frank Dutch.
- O destaque e a biblioteca usam a cena inicial de [Os três porquinhos](0001-migracao-para-holandes.fd-08.md#fonte-e-arte), com o alt já localizado. O Hugo entrega o único conto do piloto no HTML; quando o catálogo ganhar alternativas, o script evita repetir a escolha anterior da aba.
- O preview carrega Figtree e Instrument Serif locais, com fallback latino via fontes de sistema e Georgia. Licenças em [`static/fonts/`](../../static/fonts/).

## Verificação

```sh
node --test tests/*.test.mjs
PLAYWRIGHT=/caminho/para/node_modules/playwright \
  python3 -m unittest discover -s tests -p test_fd_10_home.py
```

O teste abre um build novo sob `/frank-dutch/` no Chromium. Cobre os links sem JS, a navegação por teclado, as duas páginas 404, a ordem das duas lições, o áudio de pronúncia e o caminho do conto ao caderno após a troca de idioma. Registra reflow a 320 px e a 640 CSS px (largura equivalente a uma janela de 1280 px com zoom de 200%), incluindo `Eén` e uma palavra composta longa inserida apenas no teste. Para capturar as telas, defina `FD10_SCREENSHOTS` como uma pasta existente. A [FD-11](0001-migracao-para-holandes.fd-11.md) cobre a revisão editorial e amplia a verificação de navegadores; o teste em telefone físico fica para o candidato final (FD-18).
