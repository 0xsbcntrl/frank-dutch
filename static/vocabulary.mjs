import { playKorean, stopKorean } from './korean-audio.mjs';
import { pronunciation } from './pronunciation.mjs';
import { examplesFor, loadWordExamples } from './word-examples.mjs';
import { matches, storageKey, vocabulary, wordKey } from './vocabulary-store.mjs';

let storage;
try { storage = window.localStorage; } catch { /* The vocabulary store can work in memory. */ }
const store = vocabulary(storage);
const buttons = [...document.querySelectorAll('button[data-word]')];
const passages = [...document.querySelectorAll('audio[data-passage]')];

function speakWord(text, status, library) {
  for (const passage of passages) passage.pause();
  playKorean(text, status, library);
}
const notebook = document.querySelector('[data-notebook]');
const results = notebook?.querySelector('[data-entries]');
const filter = notebook?.querySelector('[data-filter]');
const notice = document.createElement('p');
notice.setAttribute('role', 'status');
notice.hidden = true;
if (notebook) notebook.prepend(notice);

function element(tag, text) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  return node;
}

function writePronunciation(hint, reading) {
  const hangul = element('span', '[' + reading.hangul + ']');
  hangul.lang = 'ko';
  hint.replaceChildren(hangul, document.createTextNode(' · ' + reading.hint));
}

function audioControls() {
  const controls = element('div');
  controls.className = 'pronunciation-controls';
  const listen = element('button', 'Listen');
  listen.className = 'audio';
  listen.type = 'button';
  const status = element('p');
  status.className = 'sound-status';
  status.setAttribute('role', 'status');
  controls.append(listen, status);
  return { controls, listen, status };
}

function exampleRow(example, number) {
  const [korean, english, target] = example;
  const row = element('li');
  const line = element('p');
  line.className = 'word-example-korean';
  line.lang = 'ko';
  const match = target ? korean.indexOf(target) : -1;
  if (match === -1) {
    line.textContent = korean;
  } else {
    line.append(korean.slice(0, match), element('mark', target), korean.slice(match + target.length));
  }
  const translation = element('p', english);
  translation.className = 'word-example-english';
  const sound = audioControls();
  sound.listen.setAttribute('aria-label', 'Listen to example ' + number);
  sound.listen.addEventListener('click', () => speakWord(korean, sound.status, 'examples'));
  row.append(line, translation, sound.controls);
  return row;
}

function syncHighlights() {
  for (const button of buttons) {
    const saved = store.entries.has(wordKey(button.dataset.word));
    button.classList.toggle('is-saved', saved);
    button.setAttribute('aria-label', saved ? button.textContent + ', saved word' : button.textContent);
  }
}

function renderNotebook(focusIndex) {
  if (!notebook) return;
  const entries = matches(store.entries, filter.value);
  notebook.querySelector('[data-empty]').hidden = store.entries.size > 0;
  notebook.querySelector('[data-filter-box]').hidden = store.entries.size === 0;
  notebook.querySelector('[data-no-results]').hidden = entries.length > 0 || store.entries.size === 0;
  const open = new Set([...results.querySelectorAll('details[open]')].map(node => node.dataset.entry));
  const items = entries.map(([word, meanings], index) => {
    const item = element('li');
    const header = element('header');
    const heading = element('h2', word);
    heading.lang = 'ko';
    const remove = element('button', 'Remove');
    remove.type = 'button';
    remove.setAttribute('aria-label', 'Remove ' + word);
    remove.addEventListener('click', () => {
      const persisted = store.remove(word);
      notice.textContent = persisted ? 'Removed ' + word + '.' : 'Changed for this page only. Browser storage is unavailable.';
      notice.hidden = false;
      syncHighlights();
      renderNotebook(index);
    });
    header.append(heading, remove);
    const reveal = element('details');
    reveal.dataset.entry = word;
    reveal.open = open.has(word);
    reveal.append(element('summary', 'Show meaning'), ...meanings.map(meaning => element('p', meaning)));
    const hint = element('p');
    hint.className = 'pronunciation-hint';
    writePronunciation(hint, pronunciation(word));
    item.append(header, hint, reveal);
    return item;
  });
  results.replaceChildren(...items);
  if (focusIndex !== undefined) {
    const controls = results.querySelectorAll('button');
    const target = controls[Math.min(focusIndex, controls.length - 1)] ?? (filter.offsetParent ? filter : notebook.querySelector('[data-empty]'));
    target.tabIndex = target.matches('p') ? -1 : target.tabIndex;
    target.focus();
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
  title.lang = 'ko';
  const hint = element('p');
  hint.className = 'pronunciation-hint';
  hint.id = 'word-dialog-pronunciation';
  const definition = element('p');
  definition.id = 'word-dialog-definition';
  const audio = audioControls();
  audio.listen.addEventListener('click', () => speakWord(activeWord.textContent, audio.status));
  const exampleSection = element('section');
  exampleSection.className = 'word-examples';
  const exampleHeading = element('h3', 'In use');
  exampleHeading.id = 'word-examples-heading';
  exampleSection.setAttribute('aria-labelledby', exampleHeading.id);
  const exampleStatus = element('p');
  exampleStatus.setAttribute('role', 'status');
  const exampleList = element('ul');
  const exampleCredit = element('p', 'Some examples are from the Korean Learners’ Dictionary.');
  exampleCredit.className = 'word-example-credit';
  exampleCredit.hidden = true;
  exampleSection.append(exampleHeading, exampleStatus, exampleList, exampleCredit);

  async function showExamples(button) {
    exampleStatus.textContent = 'Loading examples…';
    exampleStatus.hidden = false;
    exampleList.replaceChildren();
    exampleCredit.hidden = true;
    try {
      const catalog = await loadWordExamples();
      if (activeWord !== button || !dialog.open) return;
      const examples = examplesFor(catalog, button.dataset.word, button.dataset.gloss, button.textContent);
      exampleList.replaceChildren(...examples.map((example, index) => exampleRow(example, index + 1)));
      exampleCredit.hidden = !examples.some(example => example[3] === 'krdict');
      exampleStatus.hidden = examples.length > 0;
      exampleStatus.textContent = examples.length ? '' : 'No examples for this entry yet.';
    } catch {
      if (activeWord === button && dialog.open) {
        exampleStatus.textContent = 'Examples could not load. Reopen this word to try again.';
      }
    }
  }

  const info = element('p');
  info.setAttribute('role', 'status');
  info.hidden = true;
  const close = element('button', '×');
  close.type = 'button';
  close.className = 'dialog-close';
  close.setAttribute('aria-label', 'Close word');
  close.autofocus = true;
  close.addEventListener('click', () => dialog.close());
  const save = element('button', 'Save word');
  save.type = 'button';
  save.className = 'action';
  updateSave = () => {
    const meanings = store.entries.get(wordKey(activeWord.dataset.word)) ?? [];
    save.disabled = meanings.includes(activeWord.dataset.gloss);
    save.textContent = save.disabled ? 'Saved' : meanings.length ? 'Save this meaning' : 'Save word';
  };
  save.addEventListener('click', () => {
    const persisted = store.save(activeWord.dataset.word, activeWord.dataset.gloss);
    info.textContent = persisted ? 'Added to My words.' : 'Highlighted for this page only. Browser storage is unavailable.';
    info.hidden = false;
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
  dialog.addEventListener('close', () => activeWord?.focus());
  dialog.append(close, title, hint, definition, audio.controls, info, save, exampleSection);
  document.body.append(dialog);
  for (const button of buttons) {
    button.addEventListener('click', () => {
      activeWord = button;
      title.textContent = button.textContent;
      const reading = pronunciation(button.textContent);
      writePronunciation(hint, reading);
      audio.status.textContent = '';
      definition.textContent = button.dataset.gloss;
      info.hidden = true;
      updateSave();
      dialog.scrollTop = 0;
      dialog.showModal();
      showExamples(button);
    });
  }
}
function refresh() {
  store.refresh();
  syncHighlights();
  renderNotebook();
  if (dialog?.open) updateSave();
}
window.addEventListener('storage', event => {
  if (event.key === storageKey || event.key === null) refresh();
});
window.addEventListener('pageshow', event => {
  if (event.persisted) refresh();
});
filter?.addEventListener('input', () => renderNotebook());
syncHighlights();
renderNotebook();

for (const button of document.querySelectorAll('[data-say]')) {
  const status = button.parentElement.querySelector('[role=status]');
  button.addEventListener('click', () => speakWord(button.dataset.say, status));
}

for (const passage of passages) {
  passage.addEventListener('play', () => {
    stopKorean();
    for (const other of passages) {
      if (other !== passage) other.pause();
    }
  });
}
