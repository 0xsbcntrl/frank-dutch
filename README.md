# Frank Dutch

Run the bilingual Dutch pilot with `hugo server --environment pilot --baseURL http://localhost:1313/frank-dutch/`. Start at `/frank-dutch/` or `/frank-dutch/pt-br/`. See [FD-10](docs/adr/0001-migracao-para-holandes.fd-10.md) for what’s in the preview and how to verify it. Add `--buildDrafts` to preview the lessons on [pronunciation, greetings, numbers and café orders](docs/adr/0001-migracao-para-holandes.fd-12.md), [home and neighborhood conversations](docs/adr/0001-migracao-para-holandes.fd-13.md), and [finding your train platform](docs/adr/0001-migracao-para-holandes.fd-14.md), plus the [Brabo and Stavoren stories](docs/adr/0001-migracao-para-holandes.fd-15.md). Frank Dutch is not published yet. See [FD-16](docs/adr/0001-migracao-para-holandes.fd-16.md) for the downloadable PR preview and planned Pages address. The Korean site referenced by the legacy build belongs to a third party and is not part of this project.

## Frank Korean (legacy)

[Open Frank Korean](https://korean.akitaonrails.com/) · [Português (Brasil)](https://korean.akitaonrails.com/pt-br/)

I made this for the point where I could sound out Hangul slowly and still had to look up almost every word. It’s a place to learn enough Korean to read a short story, then come back for another one.

## Where to start

- [First words](https://korean.akitaonrails.com/lessons/everyday/first-words/) gives you words you’ll see again in the stories. Tap **집** to see “home or house,” read the sound hint **chip**, and hear it aloud.
- [The tiger and the dried persimmon](https://korean.akitaonrails.com/stories/persimmon/) is the first illustrated story. Play the Korean audio at a study pace, turn on **Show pronunciation** for line-by-line hints, or open the translation when you get stuck.
- The [story library](https://korean.akitaonrails.com/stories/) has 65 illustrated retellings, from age 5–6 picture-book reads to classics and legends for ages 13 and up. Each ends with a short note about the tradition.
- [Hangul](https://korean.akitaonrails.com/lessons/hangul/) covers syllable blocks, tricky sounds, and what changes when consonants meet. Use **Browse** at the top of the site to jump to any lesson or story.

Example phrases in lessons and word popups have a translation, a pronunciation hint, and a **Listen to phrase** button. Save a word from its popup and you’ll see it highlighted when it comes up again, including forms like **집에**. [My words](https://korean.akitaonrails.com/vocabulary/) lets you look it up or try recalling the meaning before revealing it. English and Brazilian Portuguese share the same list in this browser. Use the language link at the top to switch on any lesson or story. Clearing the site’s browser data clears the list.

## Run it locally

Install Hugo 0.170.1 and Go 1.24 or newer, then run:

```sh
hugo server
```

Open the URL Hugo prints. The site uses Hextra and deploys to GitHub Pages after the checks pass on `main`. To run the same checks locally, you’ll also need Node.js 22 or newer and Python 3.11 or newer.

```sh
node --test
hugo --minify --panicOnWarning
python3 -m unittest discover -s tests
```

<details>
<summary>Editing lessons, stories, and pronunciation</summary>

Lessons live in `content/lessons` and use `sequence` for reading order. Stories live in `content/stories` and use `weight` for order and `age` and `level` for the reading bands. In a story scene, put the Korean lines above `---` and the matching English paragraphs below it.

An inline word looks like `{{< w "집에" "at home" "집" >}}`. The last argument is the optional dictionary form used by My words. In examples and scenes, use `집에~집~at home|가요.~가다~go, polite`. A leading `*` marks a word to pay attention to.

Add a reveal-answer card with `{{< recall "Say ‘three houses’." "Drie huizen." "Use the plural after three." >}}`. When opened, the card shows the Dutch answer, its hint and the listen button before the optional note.

For the Dutch pilot in Brazilian Portuguese, install `scripts/requirements-pt-br.txt` in a Python virtual environment. Update `data/pt-br-translations.json`, then run `python3 scripts/build-pt-br.py` to rebuild the localized pages, glosses and reference copy. Use `python3 scripts/build-pt-br.py --collect /tmp/frank-dutch-strings.json` to export the English keys. Mark standalone Dutch in Markdown as `[huizen](nl:)`. Popup example meanings are authored in `data/word-examples.json`; interface labels are in `i18n/` and `static/ui-language.mjs`. See [FD-05](docs/adr/0001-migracao-para-holandes.fd-05.md) for the pilot scope and verification commands.

For a reference, add the title, publisher, and a short note to `data/references.yaml`. Add `embed` and `embed_publisher` for a source that allows framing or a credited companion on the same topic.

Write Dutch pronunciation hints in `data/pronunciations.json`: keep the Dutch letters, mark stress (`HUI-zen`), and add a short cue in both languages when useful. Follow [FD-06](docs/adr/0001-migracao-para-holandes.fd-06.md) to collect the keys from HTML and the popup catalog, then rebuild and check the browser index.

For Dutch study audio, [FD-07](docs/adr/0001-migracao-para-holandes.fd-07.md) shows how to plan, generate and verify both shared MP3 libraries. Synthesis uses the approved ElevenLabs voice; packing and playback work without the service. [FD-08](docs/adr/0001-migracao-para-holandes.fd-08.md) shows how to assemble the two Dutch story narrations offline and verify the bilingual reader in an isolated preview.

To regenerate the legacy Korean speech clips, install FFmpeg and `sherpa-onnx==1.12.29` in a Python virtual environment and extract the [Korean KSS voice archive](https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-mimic3-ko_KO-kss_low.tar.bz2).

```sh
hugo --minify
python scripts/generate-legacy-korean-audio.py /path/to/vits-mimic3-ko_KO-kss_low
hugo --minify --cleanDestinationDir
```

Use `--passages-only` after editing narration. To regenerate audio for example phrases in lessons and popups, use `--examples-only`.

To rebuild the full checked-in Dutch popup catalog, build the collection with `--buildDrafts` and follow [FD-04](docs/adr/0001-migracao-para-holandes.fd-04.md). It uses the Dutch examples and translations in `data/word-examples.json`; no dictionary download is needed.

</details>

## Sources and credits

The [research notes](docs/research.md) cover the decisions behind the Hangul lessons and graded reading. The illustrations were generated with Google Nano Banana 3. You’ll find them in `static/art` and the font licenses in `static/fonts`.

Legacy Korean examples and their audio or translations may include excerpts from the National Institute of Korean Language’s [Korean Learners’ Dictionary](https://krdict.korean.go.kr/eng/mainAction) under [CC BY-SA 2.0 KR](https://creativecommons.org/licenses/by-sa/2.0/kr/). The selected excerpts and their adapted English and Brazilian Portuguese translations are available under the same license. The Dutch popup catalog uses site-authored examples.

The audio is synthesized using [Mimic 3’s CC0 Korean voice](https://github.com/MycroftAI/mimic3-voices/tree/master/voices/ko_KO/kss_low) via Sherpa-ONNX. The [Korean Single Speaker Speech Dataset](https://www.kaggle.com/datasets/bryanpark/korean-single-speaker-speech-dataset) used to train it lists CC BY-NC-SA.
