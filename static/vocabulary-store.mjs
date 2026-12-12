export const storageKey = 'frank-korean.words.v1';

export function wordKey(word) {
  return word.normalize('NFC').trim().replace(/\s+/gu, ' ');
}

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

export function matches(entries, query, localize = meaning => meaning) {
  const needle = wordKey(query).toLocaleLowerCase('en');
  return [...entries].filter(([word, meanings]) =>
    word.includes(needle) || meanings.some(meaning => localize(meaning).toLocaleLowerCase('en').includes(needle))
  ).sort(([a], [b]) => a.localeCompare(b, 'ko'));
}

export function vocabulary(storage) {
  let entries = new Map();
  let memoryOnly = false;
  function refresh() {
    if (memoryOnly) return entries;
    try {
      entries = decode(storage.getItem(storageKey));
    } catch {
      // Keep this page's current words if the browser blocks storage access.
    }
    return entries;
  }
  function change(update) {
    refresh();
    update(entries);
    try {
      storage.setItem(storageKey, encode(entries));
      memoryOnly = false;
      return true;
    } catch {
      memoryOnly = true;
      return false;
    }
  }
  refresh();
  return {
    get entries() { return entries; },
    refresh,
    save: (word, meaning) => change(current => remember(current, word, meaning)),
    remove: word => change(current => current.delete(wordKey(word))),
  };
}
