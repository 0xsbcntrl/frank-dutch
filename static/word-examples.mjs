import { assetURL } from './asset-url.mjs';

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
  const meaning = gloss.toLowerCase();
  const rules = Object.hasOwn(catalog.senses, headword) ? catalog.senses[headword] : [];
  const match = rules.find(rule =>
    rule.match.some(keyword => meaning.includes(keyword)) &&
    !rule.exclude?.some(keyword => meaning.includes(keyword))
  );
  const examples = match?.examples ?? (Object.hasOwn(catalog.words, headword) ? catalog.words[headword] : []);
  // Preserve editorial order except when an example already contains the clicked form.
  return [...examples].sort((a, b) => Number(b[2] === surface) - Number(a[2] === surface));
}
