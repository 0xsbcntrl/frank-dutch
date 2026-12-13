# FD-13 · Casa e bairro

O grupo **Lugares** entra no preview bilíngue com `--buildDrafts`. A sequência vai de **Números e pedidos → Em casa → No bairro**, com recall na própria lição. Foram reaproveitados apenas os slugs `places/home/` e `places/neighborhood/`. As lições não usam banners: as imagens coreanas e seus textos alternativos ficaram no corpus legado. Não há página de prática separada nem outros lugares neste lote. O deploy público não muda.

| Situação | Frase ou diálogo | O que o recall pede |
| --- | --- | --- |
| Encontrar as chaves | `Waar zijn mijn sleutels?` → `Ze liggen op tafel.` | Perguntar onde estão as chaves e dizer que estão em cima da mesa. |
| Pedir para fechar a porta | `Doe je de voordeur dicht?` | Fazer o pedido usando o composto `voordeur` e o verbo separável `dichtdoen`. |
| Encontrar o supermercado | `Pardon, waar is de supermarkt?` → `Die is om de hoek.` | Perguntar pelo supermercado e dizer que fica logo ali, depois da esquina. |
| Dizer onde mora | `Ik woon op de hoek.` | Dizer que mora na esquina e distinguir `op de hoek` de `om de hoek`. |

O popup de `sleutels` toca a forma clicada, mostra `SLEU-tels` e mantém `sleutel` + `key` como identidade. Os quatro verbetes novos têm dois exemplos cada, com áudio da frase inteira e sentido em EN e pt-BR.

## Reproduzir a validação

Os totais abaixo registram o fim da FD-13. A mesma suíte agora inclui a [FD-14](0001-migracao-para-holandes.fd-14.md) e verifica que o bundle mais recente preserva os clipes deste lote.

Na raiz do projeto, use Hugo 0.170.1, Node 22 e uma venv com os requisitos de FD-02 e pt-BR:

```sh
PLAYWRIGHT=/caminho/para/node_modules/playwright \
  python -m unittest discover -s tests -p test_fd_12_expansion.py -v
```

O teste reconstrói o catálogo e as páginas pt-BR, compara os derivados versionados, valida os índices e decodifica os clipes. Compara ainda os hashes dos clipes da FD-12 com os do bundle novo. No preview em Chromium a 320 CSS px, percorre os links entre grupos e toca todas as frases das duas lições, tanto no exemplo quanto no recall, em ambas as interfaces. Também toca a forma flexionada e uma frase do popup, testa Escape e retorno do foco e troca o idioma na lição de bairro.

```text
17 headwords, 18 senses.
Validated 102 Dutch reading keys.
Validated 97 Dutch clip entries.
Chromium at 320 CSS px: EN/pt-BR cross-group links, home and neighborhood dialogue and recall playback, plural popup and locale switch passed.
```

O bundle acrescenta 14 gravações aos 83 clipes da FD-12. As gravações usam a voz `nl-NL` aprovada, ritmo `0.95` e pausa final de 270 ms. A reembalagem offline com `--seed-bundle fixtures/fd-12/audio` e o cache de gravações reproduziu o bundle byte a byte. O teste comprova playback, não substitui a escuta editorial para a publicação.

`node --test` passou (23 testes). No build legado limpo, a suíte Python teve 50 testes aprovados e um erro preexistente: `test_brazilian_portuguese_glosses_cover_legacy_word_buttons` reporta `KeyError: 'subway'` também com o glossário de `HEAD`. O lote não altera esse glossário para o corpus coreano.
