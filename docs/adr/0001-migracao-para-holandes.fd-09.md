# FD-09 · Caderno de palavras

Salvar `huizen` guarda o lema anotado `huis` e a chave inglesa `house`. O destaque aparece em `huis` e `huizen` quando a anotação tem esse mesmo sentido. `bank` pode guardar `bench` e `bank` separadamente, ainda que ambos apareçam como `banco` em pt-BR. O caderno mostra a glosa no idioma da interface após abrir **Mostrar significado**. **Remover** apaga o lema e seus sentidos salvos.

## Busca e armazenamento

- A busca aceita diferenças de caixa (`IJ`/`ij`) e acentos nos lemas e nas glosas exibidas. `een` e `één` podem aparecer no mesmo resultado, com a grafia original e em entradas distintas. A ordenação usa `nl-NL`; a identidade usa NFC e espaços normalizados, sem remover acentos nem mudar a caixa.
- `frank-dutch.words.v1` usa `localStorage` e é compartilhada por EN e pt-BR na mesma origem. `frank-dutch.featured-story` usa `sessionStorage` para evitar repetir o destaque após recarregar ou trocar de idioma na mesma aba. A home do piloto ganha os cartões na FD-10.
- O site holandês não lê, converte nem apaga nenhuma chave `frank-korean.*`. Se o site coreano já tiver leitores, avisar na publicação que o caderno holandês começa vazio.
- Quando o navegador bloqueia uma gravação, a mudança vale só para a página e há um aviso. Se a gravação voltar a funcionar antes de sair da página, a próxima edição aplica as mudanças pendentes sobre os dados mais recentes das outras abas.

## Verificação

```sh
node --test tests/*.test.mjs
PLAYWRIGHT=/caminho/para/node_modules/playwright \
  python3 -m unittest discover -s tests -p test_fd_09_notebook.py
```

O teste abre o preview Hugo sob `/frank-dutch/` em Chromium. Cobre duas abas, a troca de idioma, recarga, busca pela glosa exibida, remoção pelo teclado e o aviso quando `localStorage` está bloqueado. A prova de destaque da home injeta dois cartões de teste no HTML da coleta e usa o script entregue pelo Hugo; não antecipa a home da FD-10.
