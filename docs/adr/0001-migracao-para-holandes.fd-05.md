# FD-05 · A mesma lição e os mesmos popups em pt-BR

## Gerar e traduzir

Com Python 3.11+, Hugo e Go (ver [FD-03](0001-migracao-para-holandes.fd-03.md)), na raiz do repositório:

```sh
python3 -m venv /tmp/frank-dutch-pt-br
. /tmp/frank-dutch-pt-br/bin/activate
python3 -m pip install -r scripts/requirements-pt-br.txt
python3 scripts/build-pt-br.py --collect /tmp/frank-dutch-strings.json
python3 scripts/build-pt-br.py
```

Edite o Markdown de `fixtures/fd-03/content/` e as traduções de `data/pt-br-translations.json`. Não edite as páginas geradas em `fixtures/fd-03/content-pt-br/` nem `static/pt-br-glosses.json` ou `data/pt-br-copy.json`. Se um slug mudar ou sair do corpus, o gerador avisa e remove a página órfã que traz sua marca de autoria. Arquivos sem a marca não são removidos nem sobrescritos. A árvore coreana na raiz não é fonte da coleta nem é reescrita nessa etapa.

- Em prosa ou tabelas, escreva `[huizen](nl:)` para holandês sem popup. O render hook produz `<span lang="nl">huizen</span>`, inclusive dentro de `story-context`. O Goldmark continua com `unsafe = false`.
- Na tradução, mova `⟦0⟧`, `⟦1⟧` etc. junto com o texto quando a frase pedir outra ordem. Não altere, duplique nem omita os marcadores. Por exemplo, `Compare ⟦0⟧ with ⟦1⟧.` virou `Qual é a diferença entre ⟦1⟧ e ⟦0⟧?`. Destinos de links também são marcadores: traduza o rótulo entre colchetes e mantenha o destino ao lado.
- Formas, lemas, `study_title`, respostas, texto a ouvir, roteiro holandês antes de `---`, caminhos e URLs ficam intactos. Títulos, descrições, legendas/alt, instruções, glosas exibidas, significados e notas mudam por campo. `level` continua um identificador compartilhado. Em `data/references.yaml`, traduzem-se título, crédito, nota, crédito do embed e nota do embed; a URL original e a do embed ficam intactas.
- `bench` e `bank` podem virar `banco` sem se fundirem. A chave continua sendo a glosa inglesa. A coleta também lista os significados do catálogo, mas as traduções deles são mantidas por sentido em `data/word-examples.json`, não copiadas para o arquivo de traduções. Regenere o catálogo como na [FD-04](0001-migracao-para-holandes.fd-04.md) ao editar exemplos. O gerador e o Hugo de publicação rejeitam linhas do catálogo sem significado pt-BR; o popup não usa o inglês como substituto.

## Reproduzir a verificação

```sh
python3 -m unittest discover -s tests -p 'test_fd_*.py'
node --test tests/*.test.mjs
saida=$(mktemp -d)
hugo --environment collection --panicOnWarning --destination "$saida"
# Com Playwright e Chromium instalados: indique o caminho do módulo se não estiver em node_modules.
PLAYWRIGHT=/caminho/para/node_modules/playwright node tests/fd-05-preview.cjs "$saida"
```

O teste do gerador recria os quatro artefatos versionados do piloto e confere o HTML das duas línguas. Ele também quebra uma tradução, altera marcadores, renomeia um slug e confere a rejeição de um sentido sem tradução no Hugo. No Chromium, `huizen` mantém *Ik zie drie huizen.* no topo, mas muda de *I see three houses.* para *Vejo três casas.*. Os dois botões `bank` mostram `banco` em pt-BR e continuam abrindo frases diferentes. Os botões de escuta do popup têm rótulos localizados; reprodução de áudio holandês e dicas continuam no escopo de FD-07 e FD-06.

A coleta é um preview isolado. Não publique este estado intermediário com o corpus ou a mídia do site legado.
