import { normalizeStudyText as wordKey } from './study-key.mjs';

export const storageKey = 'frank-dutch.words.v1';
export { wordKey };

export function decode(raw) {
  try {
    const entries = JSON.parse(raw ?? '[]');
    if (!Array.isArray(entries)) return new Map();
    const valid = new Map();
    for (const item of entries) {
      if (typeof item?.word !== 'string' || !wordKey(item.word) || !Array.isArray(item.meanings)) continue;
      for (const meaning of item.meanings) {
        if (typeof meaning === 'string' && meaning.trim()) remember(valid, item.word, meaning);
      }
    }
    return valid;
  } catch {
    return new Map();
  }
}

export function encode(entries) {
  return JSON.stringify(Array.from(entries, ([word, meanings]) => ({ word, meanings })));
}

export function remember(entries, word, meaning) {
  const key = wordKey(word);
  const meanings = entries.get(key) ?? [];
  if (!meanings.includes(meaning)) entries.set(key, [...meanings, meaning]);
  return key;
}

export function matches(entries, query, localize = meaning => meaning, studyLanguage = 'nl') {
  const locale = studyLanguage === 'ko' ? 'ko' : 'nl-NL';
  const fold = text => {
    const lower = wordKey(text).toLocaleLowerCase(locale);
    return locale === 'ko' ? lower : lower.normalize('NFD').replace(/\p{M}/gu, '');
  };
  const needle = fold(query);
  return [...entries].filter(([word, meanings]) =>
    fold(word).includes(needle) || meanings.some(meaning => fold(localize(meaning)).includes(needle))
  ).sort(([a], [b]) => a.localeCompare(b, locale));
}

export function vocabulary(storage, studyLanguage = 'nl') {
  const key = studyLanguage === 'ko' ? 'frank-korean.words.v1' : storageKey;
  let entries = new Map();
  let readable = false;
  const pending = [];
  function refresh() {
    try {
      entries = decode(storage.getItem(key));
      // Replay page-only edits on top of the latest data from other tabs.
      for (const update of pending) update(entries);
      readable = true;
    } catch {
      readable = false;
    }
    return entries;
  }
  function change(update) {
    refresh();
    update(entries);
    pending.push(update);
    if (!readable) return false;
    try {
      storage.setItem(key, encode(entries));
      pending.length = 0;
      return true;
    } catch {
      return false;
    }
  }
  refresh();
  return {
    storageKey: key,
    get available() { return readable && !pending.length; },
    get entries() { return entries; },
    refresh,
    save: (word, meaning) => change(current => remember(current, word, meaning)),
    remove: word => change(current => current.delete(wordKey(word))),
  };
}
