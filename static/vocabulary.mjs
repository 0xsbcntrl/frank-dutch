import { loadGlosses, localizedExample, localizedGloss, ui } from './ui-language.mjs';
import { playStudyAudio, stopStudyAudio } from './study-audio.mjs';
import { pronunciation } from './pronunciation.mjs';
import { examplesFor, loadWordExamples, targetIndex } from './word-examples.mjs';
import { matches, vocabulary, wordKey } from './vocabulary-store.mjs';

const studyLanguage = document.querySelector('#frank-vocabulary')?.dataset.studyLanguage ?? 'nl';

let storage;
try { storage = window.localStorage; } catch { /* The vocabulary store can work in memory. */ }
const store = vocabulary(storage, studyLanguage);
const buttons = [...document.querySelectorAll('button[data-word]')];
const passages = [...document.querySelectorAll('audio[data-passage]')];

function speakWord(text, status, library) {
  for (const passage of passages) passage.pause();
  playStudyAudio(text, status, library);
}
const notebook = document.querySelector('[data-notebook]');
const results = notebook?.querySelector('[data-entries]');
const filter = notebook?.querySelector('[data-filter]');
const empty = notebook?.querySelector('[data-empty]');
const filterBox = notebook?.querySelector('[data-filter-box]');
const filterStatus = notebook?.querySelector('[data-filter-status]');
const notice = document.createElement('div');
notice.setAttribute('role', 'status');
if (notebook) {
  notebook.prepend(notice);
  if (!store.available) notice.textContent = ui.storageUnavailable;
}

function element(tag, text) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  return node;
}

function writePronunciation(hint, written, show = true) {
  const reading = pronunciation(written);
  hint.replaceChildren();
  hint.hidden = !show || !reading;
  if (!reading) return false;
  const stress = element('span', reading.hint);
  stress.lang = 'nl';
  hint.append(ui.approximateSound + ': ', stress);
  if (reading.cue) hint.append(' · ' + localizedExample(reading.cue.en, reading.cue['pt-br']));
  return true;
}

function audioControls(label = ui.listen) {
  const controls = element('div');
  controls.className = 'pronunciation-controls';
  const listen = element('button', label);
  listen.className = 'audio';
  listen.type = 'button';
  const status = element('p');
  status.className = 'sound-status';
  status.setAttribute('role', 'status');
  controls.append(listen, status);
  return { controls, listen, status };
}

function exampleRow(example, number) {
  const [phrase, english, target, , portuguese] = example;
  const row = element('li');
  const line = element('p');
  line.className = 'word-example-phrase';
  line.lang = 'nl';
  const match = targetIndex(phrase, target);
  if (match === -1) {
    line.textContent = phrase;
  } else {
    line.append(phrase.slice(0, match), element('mark', target), phrase.slice(match + target.length));
  }
  const translation = element('p', localizedExample(english, portuguese));
  translation.className = 'word-example-translation';
  const sound = audioControls(ui.listenPhrase);
  sound.listen.setAttribute('aria-label', ui.listenExample + ' ' + number);
  sound.listen.addEventListener('click', () => speakWord(phrase, sound.status, 'examples'));
  const hint = element('p');
  hint.className = 'pronunciation-hint';
  writePronunciation(hint, phrase);
  row.append(line, translation, hint, sound.controls);
  return row;
}

function savedMeanings(button) {
  return store.entries.get(wordKey(button.dataset.word)) ?? [];
}

function syncHighlights() {
  for (const button of buttons) {
    const meanings = savedMeanings(button);
    const saved = studyLanguage === 'ko' ? meanings.length > 0 : meanings.includes(button.dataset.glossKey);
    button.classList.toggle('is-saved', saved);
    button.setAttribute('aria-label', saved ? button.textContent + ', ' + ui.savedWord : button.textContent);
  }
}

function renderNotebook(focusIndex) {
  if (!notebook) return;
  const focused = document.activeElement;
  const focusedRow = results.contains(focused) ? focused.closest('li') : null;
  const hasEntries = store.entries.size > 0;
  if (!hasEntries) filter.value = '';
  const entries = matches(store.entries, filter.value, localizedGloss, studyLanguage);
  empty.hidden = hasEntries;
  filterBox.hidden = !hasEntries;
  filterStatus.textContent = !filter.value.trim() ? '' : entries.length ?
    ui.searchResults(entries.length) : filterStatus.dataset.noResults;
  const open = new Set([...results.querySelectorAll('details[open]')].map(node => node.dataset.entry));
  const items = entries.map(([word, meanings], index) => {
    const item = element('li');
    const header = element('header');
    const heading = element('h2', word);
    heading.lang = studyLanguage;
    const remove = element('button', ui.remove);
    remove.type = 'button';
    remove.setAttribute('aria-label', ui.remove + ' ' + word);
    remove.addEventListener('click', () => {
      const persisted = store.remove(word);
      notice.textContent = persisted ? ui.removed(word) : ui.changeNotSaved;
      syncHighlights();
      renderNotebook(index);
    });
    header.append(heading, remove);
    const reveal = element('details');
    reveal.dataset.entry = word;
    reveal.open = open.has(word);
    reveal.append(element('summary', ui.showMeaning), ...meanings.map(meaning => element('p', localizedGloss(meaning))));
    const hint = element('p');
    hint.className = 'pronunciation-hint';
    writePronunciation(hint, word);
    item.append(header, hint, reveal);
    return item;
  });
  results.replaceChildren(...items);
  if (focusIndex !== undefined || focusedRow || (focused === filter && !hasEntries)) {
    const index = focusedRow ? entries.findIndex(([word]) => word === focusedRow.querySelector('details').dataset.entry) : -1;
    const same = items[index]?.querySelector(focused.localName);
    const next = items[Math.min(focusIndex ?? 0, items.length - 1)]?.querySelector('button');
    (same ?? next ?? (hasEntries ? filter : empty)).focus();
  }
}

let activeWord;
let dialog;
let updateSave;
if (buttons.length) {
  dialog = element('dialog');
  dialog.className = 'word-dialog';
  dialog.setAttribute('aria-labelledby', 'word-dialog-title');
  dialog.setAttribute('aria-describedby', 'word-dialog-pronunciation word-dialog-definition');
  const title = element('h2');
  title.id = 'word-dialog-title';
  const hint = element('p');
  hint.className = 'pronunciation-hint';
  hint.id = 'word-dialog-pronunciation';
  const definition = element('p');
  definition.id = 'word-dialog-definition';
  const audio = audioControls();
  audio.listen.addEventListener('click', () => speakWord(activeWord.textContent, audio.status));
  const exampleSection = element('section');
  exampleSection.className = 'word-examples';
  const exampleHeading = element('h3', ui.inUse);
  exampleHeading.id = 'word-examples-heading';
  exampleSection.setAttribute('aria-labelledby', exampleHeading.id);
  const exampleStatus = element('p');
  exampleStatus.setAttribute('role', 'status');
  const exampleList = element('ul');
  exampleSection.append(exampleHeading, exampleStatus, exampleList);

  async function showExamples(button) {
    exampleStatus.textContent = ui.loadingExamples;
    exampleStatus.hidden = false;
    exampleList.replaceChildren();
    try {
      const catalog = await loadWordExamples();
      if (activeWord !== button || !dialog.open) return;
      const examples = examplesFor(catalog, button.dataset.word, button.dataset.glossKey, button.textContent);
      exampleList.replaceChildren(...examples.map((example, index) => exampleRow(example, index + 1)));
      exampleStatus.hidden = examples.length > 0;
      exampleStatus.textContent = examples.length ? '' : ui.noExamples;
    } catch {
      if (activeWord === button && dialog.open) {
        exampleStatus.textContent = ui.examplesUnavailable;
      }
    }
  }

  const info = element('div');
  info.setAttribute('role', 'status');
  const close = element('button', '×');
  close.type = 'button';
  close.className = 'dialog-close';
  close.setAttribute('aria-label', ui.closeWord);
  close.autofocus = true;
  close.addEventListener('click', () => dialog.close());
  const save = element('button', ui.saveWord);
  save.type = 'button';
  save.className = 'action';
  updateSave = () => {
    const meanings = savedMeanings(activeWord);
    save.disabled = meanings.includes(activeWord.dataset.glossKey);
    save.textContent = save.disabled ? ui.saved : meanings.length ? ui.saveMeaning : ui.saveWord;
  };
  save.addEventListener('click', () => {
    const persisted = store.save(activeWord.dataset.word, activeWord.dataset.glossKey);
    info.textContent = persisted ? ui.added : ui.changeNotSaved;
    syncHighlights();
    renderNotebook();
    updateSave();
    close.focus();
  });
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const bounds = dialog.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
  });
  dialog.addEventListener('close', () => {
    if (dialog.open) return;
    stopStudyAudio();
    // Native dialogs usually restore focus. Don't take it back from a control
    // the learner reached before this asynchronous close event ran.
    if (document.activeElement === document.body || dialog.contains(document.activeElement)) activeWord?.focus();
  });
  dialog.append(close, title, hint, definition, audio.controls, info, save, exampleSection);
  document.body.append(dialog);
  for (const button of buttons) {
    button.addEventListener('click', () => {
      activeWord = button;
      title.textContent = button.textContent;
      title.lang = button.lang;
      writePronunciation(hint, button.textContent);
      audio.status.textContent = '';
      definition.textContent = button.dataset.gloss;
      info.textContent = '';
      updateSave();
      dialog.scrollTop = 0;
      dialog.showModal();
      showExamples(button);
    });
  }
}
function refresh() {
  const wasAvailable = store.available;
  store.refresh();
  if (notebook && wasAvailable !== store.available) {
    notice.textContent = store.available ? '' : ui.storageUnavailable;
  }
  syncHighlights();
  renderNotebook();
  if (dialog?.open) updateSave();
}
window.addEventListener('storage', event => {
  if (event.storageArea === storage && (event.key === store.storageKey || event.key === null)) refresh();
});
window.addEventListener('pageshow', event => {
  if (event.persisted) refresh();
});
filter?.addEventListener('input', () => renderNotebook());
syncHighlights();
renderNotebook();
if (notebook) {
  loadGlosses().then(() => renderNotebook()).catch(() => {
    notice.textContent = ui.meaningsUnavailable;
  });
}

for (const hint of document.querySelectorAll('[data-phrase-pronunciation], [data-sound-pronunciation]')) {
  writePronunciation(hint, hint.dataset.phrasePronunciation ?? hint.dataset.soundPronunciation);
}

const storyPronunciation = document.querySelector('[data-show-story-pronunciation]');
if (storyPronunciation) {
  const hints = [...document.querySelectorAll('[data-story-pronunciation]')]
    .filter(hint => writePronunciation(hint, hint.dataset.storyPronunciation, false));
  function showStoryPronunciation() {
    for (const hint of hints) hint.hidden = !storyPronunciation.checked;
  }
  storyPronunciation.addEventListener('change', showStoryPronunciation);
  showStoryPronunciation();
  storyPronunciation.closest('label').hidden = !hints.length;
}

for (const button of document.querySelectorAll('[data-say]')) {
  const status = button.parentElement.querySelector('[role=status]');
  button.addEventListener('click', () => speakWord(button.dataset.say, status, button.dataset.audioLibrary));
}

for (const passage of passages) {
  passage.addEventListener('play', () => {
    stopStudyAudio();
    for (const other of passages) {
      if (other !== passage) other.pause();
    }
  });
}
