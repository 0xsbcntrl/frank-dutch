import { assetURL } from './asset-url.mjs';
import { normalizeStudyText } from './study-key.mjs';

const path = assetURL('examples', './word-examples.json');
let request;

export function loadWordExamples() {
  request ??= fetch(path).then(response => {
    if (!response.ok) throw new Error('Could not load word examples.');
    return response.json();
  }).catch(error => {
    request = undefined;
    throw error;
  });
  return request;
}

export function examplesFor(catalog, headword, gloss, surface) {
  const lemma = normalizeStudyText(headword);
  const key = normalizeStudyText(gloss);
  const rules = Object.hasOwn(catalog.senses, lemma) ? catalog.senses[lemma] : [];
  const examples = rules.find(rule => rule.match.includes(key))?.examples ?? [];
  const form = normalizeStudyText(surface);
  const clicked = row => Number(normalizeStudyText(row[2]) === form);
  return [...examples].sort((a, b) => clicked(b) - clicked(a));
}

export function targetIndex(phrase, target) {
  if (!target) return -1;
  // Same boundary as contains_target in scripts/build-word-examples.py.
  const word = /[\p{L}\p{M}\p{N}_'’‐‑-]/u;
  const edge = (text, atEnd) => atEnd ? [...text].at(-1) ?? '' : [...text][0] ?? '';
  for (let index = phrase.indexOf(target); index !== -1; index = phrase.indexOf(target, index + 1)) {
    if (!word.test(edge(phrase.slice(0, index), true)) &&
        !word.test(edge(phrase.slice(index + target.length), false))) return index;
  }
  return -1;
}
