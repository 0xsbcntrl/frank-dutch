# FD-06 · Dicas de pronúncia em EN e pt-BR

A lição, o recall, os popups e o leitor usam a mesma marcação holandesa, com rótulo e instrução opcional no idioma da interface. Abrir `huizen` mostra `HUI-zen`; o caderno consulta `huis` e mostra `HUIS`. A dica do exemplo cobre a frase inteira. No leitor, o controle alterna uma dica por linha, sem abrir a tradução nem mover o foco. No recall, a ordem é resposta, dica, botão de escuta e nota.

## Editar e verificar

Na raiz do repositório, com as ferramentas da [FD-03](0001-migracao-para-holandes.fd-03.md):

```sh
saida=$(mktemp -d)
hugo --environment collection --panicOnWarning --destination "$saida/site"
python3 scripts/build-word-examples.py --site "$saida/site" --output "$saida/catalog.json"
python3 scripts/build-pronunciations.py --site "$saida/site" --catalog "$saida/catalog.json" --collect "$saida/keys.json"
# Edite data/pronunciations.json e então gere e confira o índice do navegador:
python3 scripts/build-pronunciations.py --site "$saida/site" --catalog "$saida/catalog.json" --build
python3 scripts/build-pronunciations.py --site "$saida/site" --catalog "$saida/catalog.json" --check
```

A coleta lê os atributos do HTML com um parser (quotes opcionais, entidades decodificadas). O comando acima segue o build **sem `--minify`** da FD-03; o coletor de dicas também foi conferido com `--minify`. O relatório enumera onde cada chave ocorre: lema e superfície dos botões, termos de `sound`, frases e respostas, linhas de `data-passage` e exemplos padrão e por sentido no catálogo. Nas páginas holandesas, o comando compara as chaves e os sentidos de cada percurso EN/pt-BR e confere se os termos de escuta e as linhas do roteiro têm as marcações de dica correspondentes. A fixture atual exige 41 chaves distintas, não um mínimo fixo. Aplica o mesmo NFC e colapso de espaços da FD-03, sem mudar caixa ou remover acentos para a busca.

Em [`data/pronunciations.json`](../../data/pronunciations.json), `written` é a grafia de estudo, `hint` segue a [convenção da FD-02](0001-migracao-para-holandes.fd-02.md#convenção-das-dicas) e `cue`, quando presente, tem `en` e `pt-br`. O campo opcional `synthesis` aceita `text` e `reason` para uma exceção editorial de síntese; nenhuma está ativa neste lote. A dica não serve de roteiro para o áudio. As entradas do conto aprovadas no roteiro e ainda fora do HTML podem ser preparadas aqui; a cobertura dessas páginas será verificável quando forem renderizadas. O pacote holandês e a conferência das dicas com os clipes completos ficam na FD-07.

Chave sem dica fica oculta no navegador e reprova `--check`. O comando também rejeita índice gerado desatualizado. A CI verifica o artefato de produção; `--allow-legacy-site` só permite o build intermediário que ainda renderiza conteúdo coreano. Na publicação holandesa, retire essa opção e valide as páginas holandesas renderizadas com seu catálogo. A tabela coreana que ainda serve ao gerador de áudio legado ficou em `scripts/`, fora dos assets do site. Não publique o estado intermediário.

## Testes

```sh
node --test tests/pronunciation.test.mjs tests/study-key.test.mjs
python3 -m unittest discover -s tests -p test_fd_06_pronunciations.py
PLAYWRIGHT=/caminho/para/node_modules/playwright node tests/fd-05-preview.cjs "$saida/site"
```

O teste do coletor exige erro ao retirar `huizen`, trocar a frase de `bank` no sentido de assento ou alterar só a página pt-BR. No Chromium, o teste abre o plural e os dois sentidos de `bank` nas duas interfaces, confere as dicas e a ordem do recall e alterna as oito linhas da cena pelo teclado. Também confere que uma chave sem dica não produz texto visível.
