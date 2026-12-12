import { test } from 'node:test';
import assert from 'node:assert/strict';
import { examplesFor } from '../static/word-examples.mjs';

const house = [
  ['우리 집이 가까워요.', 'Our house is close.', '집이'],
  ['집에 가요.', 'I’m going home.', '집에'],
  ['집에서 쉬어요.', 'I rest at home.', '집에서'],
];
const apple = ['사과 두 개 주세요.', 'Two apples, please.', '개'];
const dog = ['개가 짖어요.', 'The dog is barking.', '개가'];
const catalog = {
  words: { 집: house, 개: [dog] },
  senses: { 개: [{ match: ['counter'], exclude: ['animal'], examples: [apple] }] },
};

test('promotes the inflected form a reader clicked without mutating the catalog', () => {
  const examples = examplesFor(catalog, '집', 'home or house', '집에');
  assert.deepEqual(examples.map(example => example[2]), ['집에', '집이', '집에서']);
  assert.equal(house[0][2], '집이');
});

test('selects the sense in the popup rather than a different homograph', () => {
  assert.deepEqual(examplesFor(catalog, '개', 'Counter for general items', '개'), [apple]);
  assert.deepEqual(examplesFor(catalog, '개', 'dog', '개'), [dog]);
  assert.deepEqual(examplesFor(catalog, '개', 'animal counter', '개'), [dog]);
});

test('handles headwords missing from the catalog', () => {
  assert.deepEqual(examplesFor(catalog, '없는 단어', '', ''), []);
  assert.deepEqual(examplesFor(catalog, 'toString', '', ''), []);
});
