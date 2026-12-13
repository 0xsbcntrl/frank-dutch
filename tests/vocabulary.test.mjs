import { test } from 'node:test';
import assert from 'node:assert/strict';
import { decode, encode, matches, remember, storageKey, vocabulary, wordKey } from '../static/vocabulary-store.mjs';

function memoryStorage() {
  const state = new Map();
  return {
    getItem: key => state.get(key) ?? null,
    setItem: (key, value) => state.set(key, value),
  };
}

test('normalizes Hangul and surrounding whitespace', () => {
  assert.equal(wordKey(' 고양이  '), '고양이');
  assert.equal(wordKey('안녕히   가세요'), '안녕히 가세요');
});

test('serializes distinct meanings and ignores duplicate saves', () => {
  const words = new Map();
  remember(words, '말', 'horse');
  remember(words, '말', 'speech');
  remember(words, ' 말 ', 'horse');
  assert.deepEqual(decode(encode(words)), new Map([['말', ['horse', 'speech']]]));
});

test('handles malformed, primitive, and legacy or suspicious values as data', () => {
  for (const bad of ['{', 'null', '123', '{}', '[null, {"word":"개", "meanings":[3]}]']) {
    assert.deepEqual(decode(bad), new Map());
  }
  assert.deepEqual(decode('[{"word":"__proto__","meanings":["literal"]}]'), new Map([['__proto__', ['literal']]]));
});

test('folds case and accents in Dutch search while preserving spelling and identity', () => {
  const entries = decode('[{"word":"IJssel","meanings":["river"]},{"word":"één","meanings":["one"]},{"word":"een","meanings":["a"]},{"word":"Huis","meanings":["house"]}]');
  assert.deepEqual(matches(entries, ' ijS ').map(([word]) => word), ['IJssel']);
  assert.deepEqual(matches(entries, 'een'), [['een', ['a']], ['één', ['one']]]);
  assert.deepEqual(matches(entries, 'ÉÉN'), [['een', ['a']], ['één', ['one']]]);
  assert.deepEqual(matches(entries, '').map(([word]) => word), ['een', 'één', 'Huis', 'IJssel']);
});

test('starts the Dutch notebook empty even with Korean records on the same origin', () => {
  const storage = memoryStorage();
  const legacy = '[{"word":"집","meanings":["house"]}]';
  storage.setItem('frank-korean.words.v1', legacy);
  const book = vocabulary(storage);
  assert.deepEqual(book.entries, new Map());
  book.save('huis', 'house');
  assert.deepEqual(vocabulary(storage).entries, new Map([['huis', ['house']]]));
  assert.equal(storage.getItem('frank-korean.words.v1'), legacy);
});

test('persists across page loads and merges fresh writes from another page', () => {
  const storage = memoryStorage();
  const first = vocabulary(storage);
  const second = vocabulary(storage);
  assert.equal(first.save('집', 'home'), true);
  assert.equal(second.save('문', 'door'), true);
  first.refresh();
  assert.deepEqual(first.entries, new Map([['집', ['home']], ['문', ['door']]]));
  first.remove('집');
  assert.deepEqual(decode(storage.getItem(storageKey)), new Map([['문', ['door']]]));
  assert.deepEqual(vocabulary(storage).entries, first.entries);
});

test('keeps current page vocabulary if localStorage is blocked', () => {
  const blocked = vocabulary({
    getItem() { throw Error('blocked'); },
    setItem() { throw Error('blocked'); },
  });
  assert.equal(blocked.save('집', 'home'), false);
  assert.equal(blocked.save('문', 'door'), false);
  assert.deepEqual(blocked.entries, new Map([['집', ['home']], ['문', ['door']]]));
  assert.equal(blocked.remove('집'), false);
  assert.equal(blocked.entries.has('집'), false);
});

test('retains unsaved session changes when writing fails but reading still works', () => {
  const data = memoryStorage();
  let full = true;
  const book = vocabulary({
    getItem: data.getItem,
    setItem(key, value) {
      if (full) throw Error('quota exceeded');
      data.setItem(key, value);
    },
  });
  assert.equal(book.save('물', 'water'), false);
  assert.deepEqual(book.refresh(), new Map([['물', ['water']]]));
  assert.equal(vocabulary(data).save('deur', 'door'), true);
  assert.deepEqual(book.refresh(), new Map([['deur', ['door']], ['물', ['water']]]));
  full = false;
  assert.equal(book.save('집', 'home'), true);
  assert.deepEqual(vocabulary(data).entries, new Map([['deur', ['door']], ['물', ['water']], ['집', ['home']]]));
});

test('finds a localized meaning without replacing its stored identity', () => {
  const entries = new Map([['집', ['home or house']]]);
  const localize = meaning => meaning === 'home or house' ? 'casa ou lar' : meaning;
  assert.deepEqual(matches(entries, 'casa', localize), [['집', ['home or house']]]);
  assert.deepEqual(matches(entries, 'house'), [['집', ['home or house']]]);
});
