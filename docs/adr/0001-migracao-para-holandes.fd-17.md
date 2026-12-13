# FD-17 — Candidato do Frank Dutch

## Escopo

O build de `production` contém o percurso aprovado na FD-01, em EN e pt-BR: as lições de sons e primeiras palavras, o conto *De drie biggetjes* e o caderno. A cena de coleta e as expansões FD-12–15 não entram no candidato. `pilot --buildDrafts` continua disponível para revisão editorial.

A base canônica é `https://0xsbcntrl.github.io/frank-dutch/`, aprovada na [FD-16](0001-migracao-para-holandes.fd-16.md). Não há redirecionamentos de terceiros. O workflow gera um ZIP do candidato, separado do preview e do artefato do Pages. Não habilitar o deploy para esta tarefa. O candidato ainda passa pela aprovação da FD-18 e só pode ser publicado com autorização na FD-19.

## Como repetir

O [README](../../README.md#reproduce-the-release-data-from-a-clean-checkout) descreve as versões e a reconstrução. Use `bash scripts/prepare-release-data.sh --check` a partir de um checkout limpo: a coleta exclui a cena de teste, confere o catálogo e a tradução, reconstrói o HTML bilíngue, limita dicas e áudio às formas usadas e compara os derivados. As gravações revisadas são suficientes para a reconstrução offline; não há chamadas ao serviço de voz.

O build final monta apenas as fontes, artes, índices, clipes e MP3 do escopo. `release-data/published-files.txt` permite revisar adições e remoções em um PR. `scripts/check-release.py` rejeita arquivos faltantes ou extras, cópias com fingerprint duplicado, digests incorretos, dados divergentes e marcas legadas. O acervo histórico fora dos mounts não é publicado. Nenhum dado salvo no navegador do usuário é apagado ou importado.

## Evidência local

- Em uma árvore limpa, Hugo 0.170.1, Node 22 e Python 3.13: a reconstrução conferiu 5 verbetes, 24 chaves de leitura, 21 clipes empacotados e 2 MP3 de narração. Dois builds de publicação em destinos vazios deram os mesmos bytes.
- O inventário aprovou os 85 arquivos do candidato. A injeção de um HTML órfão com `lang="ko"` foi rejeitada tanto pelo inventário quanto pela busca de marcas legadas.
- Chromium passou com o preview e o candidato no prefixo `/frank-dutch/`. No candidato, foram conferidos 40 destinos internos, além de páginas bilíngues, canônicas, sitemap, 404 e fallback da referência. Os 23 testes Node passaram. A suíte Python das fatias passou sem navegador; a revisão de integração completa, inclusive dispositivo físico, fica na FD-18.
