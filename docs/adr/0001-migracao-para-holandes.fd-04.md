# FD-04 · Exemplos no sentido clicado

## Gerar e validar

Na raiz do repositório, com Hugo e Go configurados como na [FD-03](0001-migracao-para-holandes.fd-03.md):

```sh
saida=$(mktemp -d)
hugo --environment collection --panicOnWarning --destination "$saida"
python3 scripts/build-word-examples.py --site "$saida"
python3 -m unittest discover -s tests -p test_fd_04_word_examples.py
node --test tests/word-examples.test.mjs
```

A coleta atual gera **10 lemas e 11 sentidos** em `static/word-examples.json`. O teste recompõe o arquivo a partir das páginas EN e pt-BR e compara os bytes com a versão registrada. Também altera os dados de teste para verificar que glosa-chave ausente, sentido sem exemplos, tradução vazia, frase duplicada e alvo parcial falham com um diagnóstico.

## Editar exemplos

Em `data/word-examples.json`, use o lema normalizado e a glosa-chave inglesa exata. Cada sentido recebe dois ou três exemplos editoriais na ordem de leitura, com `[frase NL, significado EN, alvo literal, significado pt-BR]`. Use frases curtas (até 80 caracteres), sem duplicar uma frase com outra pontuação final. O alvo pode ser uma flexão ou um trecho como `’s avonds`, desde que apareça inteiro. O gerador marca a proveniência `site` e só emite os pares encontrados nos botões renderizados.

O arquivo gerado mantém `words` (verbete padrão, primeira glosa em ordem de chave) e `senses` (regras exatas, inclusive para a glosa padrão). Cada linha gerada tem `[frase, EN, alvo, proveniência, pt-BR]`. O popup não recorre ao verbete padrão se o sentido estiver ausente. As consultas usam as regras de NFC e espaços da FD-03; o texto publicado fica como foi escrito.

## Conferir no navegador

A coleta não ativa o leitor por padrão. Para testar o diálogo sem mexer na configuração de publicação, copie os módulos e o catálogo **só** para o diretório descartável:

```sh
cp static/*.mjs static/word-examples.json static/site.css "$saida/"
python3 -m http.server 8000 --bind 127.0.0.1 --directory "$saida"
```

Abra `/lessons/everyday/first-words/` ou `/pt-br/stories/scene-fixture/` em `http://127.0.0.1:8000` e rode `await import('/vocabulary.mjs')` no console de cada página. Na lição, `huizen` traz *Ik zie drie huizen.* primeiro e destaca `huizen`. Na cena, os dois botões `bank` exibem `banco` em pt-BR, mas um traz exemplos de assento e o outro de instituição financeira. Repita em `/stories/scene-fixture/` para conferir as glosas EN.

Verificado no Chromium: carregamento com resposta atrasada; falha HTTP seguida de nova tentativa ao reabrir; estado vazio com catálogo sem o sentido; retorno do foco ao botão com Escape e com o botão de fechar. A verificação usou os botões reais da coleta e o catálogo gerado.

O conjunto holandês não é compatível com as páginas e os pacotes coreanos legados. Não publique este estado intermediário. FD-05 cuida do pipeline pt-BR, FD-06 das dicas pelo ouvido e FD-07 da mídia holandesa.
