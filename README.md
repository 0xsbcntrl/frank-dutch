# Frank Korean

A static Korean reading room for a learner who recognizes most Hangul and is building their first vocabulary. Start with **First words**, then read **The tiger and the dried persimmon**. The Hangul lessons cover letters, sound changes, and reading practice. Open **Browse** in the header to go directly to any lesson or story.

Tap a Korean word for its spoken Hangul, a syllable-by-syllable ear-first hint, and a contextual gloss. The popup gives the pronunciation of the form you clicked. My words shows the pronunciation of the saved headword. Saved headwords are highlighted in lessons and stories, including annotated forms with particles and endings. Open **My words** to search, reveal meanings, or remove a word. Vocabulary lives in `localStorage` for this site in the current browser profile. Clearing the site’s browser data clears the notebook. Listen plays a bundled Korean audio clip in place. Each illustrated story passage also has a player for the full Korean passage. The clips are synthesized with the Mimic 3 Korean KSS voice via Sherpa-ONNX.

## Preview and test

Dependencies are Hugo 0.170.1, Go 1.24 or newer, Node.js 22 or newer, and Python 3.

```sh
hugo server
```

Open the local URL printed by Hugo.

```sh
node --test
hugo --minify --panicOnWarning
python3 -m unittest discover -s tests
```

## GitHub Pages

The project URL is [akitaonrails.github.io/frank-korean](https://akitaonrails.github.io/frank-korean/). To publish, push `main` to `origin` and select **Settings → Pages → Source → GitHub Actions** in the repository. Run the **GitHub Pages** workflow if the first push ran before Pages was enabled. Subsequent pushes to `main` run the tests, build the static site, and publish it.

## Edit a lesson or story

- Published references open in an in-page dialog that embeds the source or a credited companion. Add the source title, publisher, and note in `data/references.yaml`. Set `embed` and `embed_publisher` for a URL verified to permit framing.
- Lessons are in `content/lessons`. The `sequence` field sets the lesson-to-lesson order.
- Stories are in `content/stories`. The `weight` field sets reading order, while `age` and `level` group the adaptations. A scene contains Korean lines, a separator consisting of `---`, and the corresponding English paragraphs.
- Inline words use `{{< w "집에" "at home" "집" >}}`. The last argument is the optional headword. Examples and scene lines take bar-separated units written as `집에~집~at home|가요.~가다~go, polite`. A leading `*` marks a teaching focus. Use headwords consistently so prior saves carry into new reading.
- `static/art` contains WebP illustrations generated with Google Nano Banana 3. The prompts called for original Korean picture-book scenes in soft gouache and colored pencil, with period-appropriate hanok, clothing, and landscapes where relevant. The cover prompt depicted an open book with a Korean hillside village, autumn trees, a winding trail, and a tiger. Story prompts follow the alt text for each scene, with plain backgrounds for countable objects and readable silhouettes for lesson illustrations. Each story has two scene illustrations. Colors use CSS swatches. Font licenses are in `static/fonts`.

When adding Korean words, update the checked-in pronunciation data. The converter is only needed for this editorial step.

```sh
work=$(mktemp -d)
npm install --prefix "$work" --ignore-scripts korean-pronunciation@1.0.1
hugo --destination "$work/site"
node scripts/update-pronunciations.cjs "$work/node_modules/korean-pronunciation" "$work/site"
```

The reading guides use the [korean-pronunciation port of g2pK](https://github.com/ntdgo/korean-pronunciation) and overrides for entries that need correction. The guides show one isolated pronunciation, with ear-first spelling for learners. **ch** is the plain sound at the start of **집** (**chip**). The apostrophe in **ch’** signals the extra air in **ㅊ**.

### Update speech clips

Install FFmpeg and `sherpa-onnx==1.12.29` in a Python virtual environment. Extract
the [Sherpa-ONNX Korean KSS voice archive](https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-mimic3-ko_KO-kss_low.tar.bz2), then run:

```sh
hugo --minify
python scripts/generate-audio.py /path/to/vits-mimic3-ko_KO-kss_low
hugo --minify --cleanDestinationDir
```

The archive is used for local generation. The site serves MP3 clips on demand. The voice reads at a slower study pace, with a short pause before and after the speech. Use `--passages-only` to regenerate the full-story clips after editing a passage without changing vocabulary. The voice model comes from
[Mimic 3's CC0 Korean voice](https://github.com/MycroftAI/mimic3-voices/tree/master/voices/ko_KO/kss_low),
trained from the [Korean Single Speaker Speech Dataset](https://www.kaggle.com/datasets/bryanpark/korean-single-speaker-speech-dataset)
for which the dataset lists CC BY-NC-SA. The speech in this personal study site is synthesized.

See the [research notes](docs/research.md) for the findings that informed the lessons and reading design.
