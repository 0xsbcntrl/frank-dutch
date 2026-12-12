# FD-01 · Roteiro editorial do piloto

A abordagem do [ADR 0001](0001-migracao-para-holandes.md) e o recorte de duas lições e um conto estão aprovados. As amostras abaixo ainda passam por revisão linguística; este roteiro não publica páginas.

## Percurso e prática

| Ordem | Página (mesmo slug em EN e `/pt-br/`) | O que o aluno faz |
| --- | --- | --- |
| 1 | Home `/` | Abre a trilha de pronúncia. |
| 2 | `/lessons/pronunciation/sounds/` | Escuta `man` e `maan`, depois tenta identificar qual ouviu sem olhar. Repete `huis` e `huizen` para reconhecer o mesmo som de `ui` nas duas formas. Escuta a vogal de `maan` também em `blaast` e `staan`. Usa a escrita para conferir depois da tentativa. |
| 3 | `/lessons/everyday/first-words/` | Lê `het huis`, `een huis`, `de huizen`, `de wolf` e `de biggetjes` em frases curtas. Ouve `een huis` e `één huis` em frases inteiras: no primeiro caso o artigo normalmente é átono; no segundo, a ênfase indica a quantidade. Pratica `De wolf blaast twee huizen om.` como frase inteira e nota onde aparece `om`. Faz os recalls no fim da lição, antes de abrir o conto. |
| 4 | `/stories/drie-biggetjes/` | Ouve e lê os dois spreads com a tradução recolhida. Identifica quantas casas são construídas, quantas caem e quantas ficam de pé. Abre o popup de `huizen`, ouve a forma plural e salva `huis`. Na releitura, tenta contar em voz alta o que aconteceu; troca de idioma e reencontra o verbete no caderno (`/vocabulary/`). |

Reusar `sequence` de `sounds` para `first-words` e links comuns para continuar até o conto. Para o primeiro corte, a prática de sons e a de recall ficam dentro das duas lições; não é necessário publicar páginas de prática separadas.

### Exemplos de `first-words` antes do recall

| NL | EN | pt-BR |
| --- | --- | --- |
| Dit is een huis. | This is a house. | Isto é uma casa. |
| Ik zie drie huizen. | I see three houses. | Vejo três casas. |
| De wolf blaast twee huizen om. | The wolf blows down two houses. | O lobo derruba duas casas com um sopro. |

Apresentar `huis` com `het`, e `huizen` com `de`; em `drie huizen` não entra artigo. Mostrar a primeira frase e S2.2 em sequência para comparar `een` e `één`. Cada exemplo terá dica aproximada e áudio in-page da frase inteira, iguais nas duas interfaces.

### Recalls no fim de `first-words`

A resposta só aparece depois da tentativa em voz alta. Ao abrir, mostrar primeiro o holandês, com dica aproximada e áudio in-page da resposta inteira. A convenção das dicas e a voz `nl-NL` serão aprovadas em FD-02.

| ID | Pergunta EN | Pergunta pt-BR | Resposta NL | Nota depois da resposta |
| --- | --- | --- | --- | --- |
| R1 | You see three houses. How do you say “three houses”? | Você vê três casas. Como se diz “três casas”? | `Drie huizen.` | EN: `huizen` is the plural of `huis`. / pt-BR: `huizen` é o plural de `huis`. |
| R2 | Two houses fell down. Say “One house is still standing.” | Duas casas caíram. Diga “Uma casa continua de pé”. | `Eén huis blijft staan.` | EN: Stress `één` to make the number clear. / pt-BR: Dê ênfase a `één` para deixar claro que é uma só. |
| R3 | What does the wolf do? Say “The wolf blows down two houses.” | O que o lobo faz? Diga “O lobo derruba duas casas com um sopro”. | `De wolf blaast twee huizen om.` | EN: `blaast` and `om` go together here. / pt-BR: Aqui, `blaast` e `om` fazem parte do mesmo verbo. |

## Conto · De drie biggetjes

Título EN: **The Three Little Pigs**. Título pt-BR: **Os três porquinhos**. `study_title`: `De drie biggetjes`. A coluna NL é o roteiro de narração comum às duas interfaces; as outras colunas são as traduções recolhidas no leitor.

### Spread 1 · As três casas

| ID | NL | EN | pt-BR |
| --- | --- | --- | --- |
| S1.1 | Drie biggetjes bouwen drie huizen. | Three little pigs build three houses. | Três porquinhos constroem três casas. |
| S1.2 | Kijk, een huis van steen! | Look, a stone house! | Olha, uma casa de pedra! |
| S1.3 | Daar is de wolf. | There’s the wolf. | Lá está o lobo. |

**Arte 1:** três porquinhos ao lado de três casas (palha, galhos e pedra); o lobo se aproxima. **Alt EN:** Three little pigs stand beside houses made of straw, sticks, and stone as a wolf approaches. **Alt pt-BR:** Três porquinhos estão ao lado de casas de palha, galhos e pedra. Um lobo se aproxima.

### Spread 2 · A casa que fica de pé

| ID | NL | EN | pt-BR |
| --- | --- | --- | --- |
| S2.1 | De wolf blaast twee huizen om. | The wolf blows down two houses. | O lobo derruba duas casas com um sopro. |
| S2.2 | Eén huis blijft staan. | One house is still standing. | Uma casa continua de pé. |
| S2.3 | De drie biggetjes zitten veilig in het huis. | The three little pigs are safe inside the house. | Os três porquinhos estão a salvo dentro da casa. |

**Arte 2:** as casas de palha e galhos estão caídas; os três porquinhos aparecem juntos pela janela da casa de pedra. **Alt EN:** Two houses have fallen down. All three pigs are at the window of the stone house. **Alt pt-BR:** Duas casas caíram. Os três porquinhos estão na janela da casa de pedra.

### Matriz de ensino e leitura

As glosas EN abaixo são as chaves dos popups, iguais nos dois idiomas. Artigos e partes destacadas para escuta não viram chaves por conta própria. Em FD-04, cada par lema/glosa clicável precisa de dois ou três exemplos próprios ou do currículo, com tradução nos dois idiomas, dica e áudio de frase; a dica e o áudio curto de `huizen` e `blaast` usam a forma clicada.

| Som ou forma de estudo | Superfície → lema · chave EN / glosa pt-BR | Linha do conto | Prática |
| --- | --- | --- | --- |
| `ui`; singular `het huis`, plural `de huizen` | `huis`, `huizen` → `huis` · `house` / `casa` | plural em S1.1 e S2.1; singular em S1.2, S2.2 e S2.3 | Ouvir `huis`/`huizen`; R1 e R2. Na releitura, salvar `huizen` e confirmar a mesma entrada ao abrir `huis`. |
| `de biggetjes` | `biggetjes` → `biggetje` · `little pig` / `porquinho` | S1.1 e S2.3 | Em `first-words`, associar `drie biggetjes` à imagem dos três porquinhos; repetir na releitura. |
| `de wolf` | `wolf` → `wolf` · `wolf` / `lobo` | S1.3 e S2.1 | Identificar quem derruba as casas; R3. |
| `aa` em `blaast` e `staan`; contraste de treino `man`/`maan` | `blaast` (com `om` separado na frase) → `omblazen` · `blow down` / `derrubar com um sopro` | `blaast … om` em S2.1; `staan` em S2.2 | Ouvir o par `man`/`maan`; repetir o som de `maan` nas duas linhas. R3 recupera o verbo com `om` no fim; R2 recupera `staan` na expressão inteira. |
| Artigo átono vs. quantidade enfatizada; diacrítico em `één` | `Eén` → `één` · `one` / `um`; `een` em S1.2 é artigo (sem popup) | `een huis` em S1.2; `Eén huis` em S2.2 | Ouvir as duas linhas e apontar qual diz quantas casas ficam de pé; R2. Preservar maiúscula e acento na superfície e no roteiro. |

### Fixtures fora do conto

Manter fora da navegação e do corpus de publicação. São frases de teste, não pré-requisitos para ler o conto.

| Caso | Entrada NL e verificação |
| --- | --- |
| Apóstrofo ortográfico | `Ik lees ’s avonds.` (EN: I read in the evening. / pt-BR: Eu leio à noite.) e `Ik zie ’t huis.` (EN: I see the house. / pt-BR: Eu vejo a casa.). Preservar `’` em `’s avonds` e `’t`; marcar `’t` como redução informal de `het`. |
| Aspas externas | `“Ik zie een huis,” zegt het biggetje.` Preservar aspas e vírgula na linha; a superfície clicável é `huis`. |
| Homógrafo | `Ik zit op de bank.` (EN: I’m sitting on the bench. / pt-BR: Estou sentado no banco.) e `Ik werk bij een bank.` (EN: I work at a bank. / pt-BR: Eu trabalho em um banco.). Mesmo lema `bank`; chaves `bench` e `bank`, ambas com glosa pt-BR `banco`. Manter seleções de exemplos e registros salvos independentes. |
| Verbo separável adicional | `Hij staat vroeg op.` (EN: He gets up early. / pt-BR: Ele se levanta cedo.). `staat` → `opstaan` · `get up`; não confundir com o `staan` de S2.2. |
| Hífen, abreviação e normalização | `De tv-gids ligt op tafel.` e `Ik kom om 8 uur, d.w.z. over één uur.` Preservar `tv-gids`, `d.w.z.` e `één`. Comparar `één` com `e\u0301e\u0301n` (dois acentos combinantes) para a chave NFC, sem confundir com `een` e sem alterar a grafia publicada. |

Para FD-02: usar `man`, `maan`, `huis`, `huizen`, `een huis`, `één huis`, R2, R3 e as seis linhas dos spreads. Acrescentar `Utrecht` como amostra de nome fora do conto; `twee` e `drie` já aparecem no roteiro. São entradas ortográficas para o sintetizador, não dicas pelo ouvido.

## Fonte, direitos e nota final

- **Edição de referência:** Joseph Jacobs (comp.), “The Story of the Three Little Pigs”, *English Fairy Tales*, Londres: David Nutt, 1890. [Fac-símile da edição no Internet Archive](https://archive.org/details/englishfairytal00jacogoog) e [transcrição do capítulo no Wikisource](https://en.wikisource.org/wiki/English_Fairy_Tales/The_Story_of_the_Three_Little_Pigs).
- **Direitos:** o [Project Gutenberg nº 7439](https://www.gutenberg.org/ebooks/7439) identifica a coletânea como domínio público nos EUA e data a morte de Jacobs em 1916. O piloto reaproveita o enredo tradicional (três casas, lobo, terceira casa que resiste). O texto holandês e as traduções EN/pt-BR são próprios. Não copiar redação, escaneamentos, ilustrações ou gravações da edição nem material de adaptações recentes. Fazer artes novas e registrar autoria e autorização de publicação em FD-08; a licença da voz e do áudio é tratada em FD-02.
- **Adaptação:** condensar a construção e a chegada do lobo no primeiro spread. No segundo, duas casas caem, mas os três porquinhos se abrigam juntos na terceira. A edição de Jacobs tem tijolos na terceira casa; aqui a casa é de pedra. Omitir as mortes e os episódios depois do sopro. Apresentar como adaptação para leitura em holandês, sem atribuir a origem do conto aos Países Baixos.
- **Nota EN:** This is a short retelling of the tale collected by Joseph Jacobs in *English Fairy Tales* (1890). In that version, the third house is made of bricks. Here it is made of stone, and all three pigs find shelter inside. [Read the 1890 version](https://en.wikisource.org/wiki/English_Fairy_Tales/The_Story_of_the_Three_Little_Pigs).
- **Nota pt-BR:** Esta é uma adaptação curta do conto reunido por Joseph Jacobs em *English Fairy Tales* (1890). Naquela versão, a terceira casa é de tijolos. Aqui ela é de pedra, e os três porquinhos se abrigam lá dentro. [Leia a versão de 1890](https://en.wikisource.org/wiki/English_Fairy_Tales/The_Story_of_the_Three_Little_Pigs).

Contrato para `data/references.yaml` em FD-08 (usar o título e a nota localizados no pipeline de FD-05):

```yaml
"https://en.wikisource.org/wiki/English_Fairy_Tales/The_Story_of_the_Three_Little_Pigs":
  title: The Story of the Three Little Pigs
  publisher: Wikisource
  note: Read the transcribed chapter or browse the 1890 edition in the Internet Archive scan.
  embed: "https://archive.org/embed/englishfairytal00jacogoog"
  embed_publisher: Internet Archive
```

O iframe candidato é o fac-símile da mesma edição no Internet Archive, com crédito separado da transcrição; o link para o capítulo no Wikisource fica na mesma aba. A URL do embed respondeu HTTP 200 após redirecionamento, sem `X-Frame-Options` nem `frame-ancestors` na resposta final. Verificar o leitor no iframe com o sandbox do site no preview (FD-08/FD-16); se falhar, manter o capítulo acessível e mostrar uma nota localizada de indisponibilidade.

## Primeiro lançamento e revisores

| Grupo ou faixa | Primeiro lançamento | Depois do lançamento |
| --- | --- | --- |
| Pronúncia (`pronunciation`) | `sounds`, com prática na página | Outros contrastes, sílaba forte, `e` átono e consoantes finais em FD-12. |
| Dia a dia (`everyday`) | `first-words`, com recall na página | Saudações (`je`/`u`), números e pedidos em FD-12. Reavaliar animais, cores e direções ao definir o lote. |
| Lugares (`places`) | Não publicar a seção | Casa e bairro primeiro em FD-13; demais situações por demanda. |
| Transporte (`travel`) | Não publicar a seção | FD-14: pedir ou entender a plataforma de um trem, depois de números e pedidos (FD-12) e do vocabulário de lugar necessário. |
| Biblioteca | Só a faixa **First stories / Primeiras histórias**, com `drie-biggetjes`. Manter `level` igual nos dois idiomas (usar `First stories` como valor) e localizar o rótulo. Sem faixa etária ou CEFR. | FD-15: novos contos e faixas só quando sustentados pelo currículo e com ao menos um conto concluído na faixa. |

O **recorte mínimo do piloto é também o do primeiro lançamento**. FD-01 a FD-11 e FD-16 a FD-19 bloqueiam o corte público; **nenhum lote de FD-12 a FD-15 bloqueia**. Não servir páginas, dados ou mídia coreanos como substitutos, não mostrar grupos vazios e não herdar a meta de 65 contos.

| Revisão | Papel de LLM responsável | O que revisa |
| --- | --- | --- |
| NL (`nl-NL`) | Professor NL | Naturalidade, ortografia, formas/sentidos, dicas e escuta das amostras (FD-02); lições, recalls, exemplos e narração (FD-11). |
| EN | Professor EN | Traduções, instruções, glosas, exemplos, alt e nota do conto em inglês. |
| pt-BR | Professor PT-BR | Naturalidade em pt-BR, fidelidade ao sentido e paridade de respostas, glosas-chave e ortografia NL. |

Os responsáveis são papéis de LLM, definidos nos [prompts de revisão](0001-migracao-para-holandes.prompts-de-revisao.md). Os pareceres são entregues em FD-02/FD-11, não nesta tarefa. O modelo do Professor NL precisa inspecionar os clipes reais para emitir parecer de escuta.
