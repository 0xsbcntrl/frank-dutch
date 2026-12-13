import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { examplesFor } from '../static/word-examples.mjs';
import * as wordExamples from '../static/word-examples.mjs';

const catalog = JSON.parse(readFileSync(new URL('../static/word-examples.json', import.meta.url)));

test('promotes the clicked form without changing editorial order in the catalog', () => {
  const house = catalog.words.huis;
  const original = structuredClone(house);
  const examples = examplesFor(catalog, 'huis', 'house', 'huizen');
  assert.equal(examples[0][2], 'huizen');
  assert.deepEqual(house, original);
  assert.notEqual(examples, house);
});

test('selects by the exact English sense key even when both glosses display as banco', () => {
  const bench = examplesFor(catalog, 'bank', 'bench', 'bank');
  const bank = examplesFor(catalog, 'bank', 'bank', 'bank');
  assert.equal(bench.length, 2);
  assert.equal(bank.length, 2);
  assert.match(bench[0][1], /bench/);
  assert.match(bank[0][1], /bank/);
  for (const key of ['banco', 'river bank', 'Bank']) {
    assert.deepEqual(examplesFor(catalog, 'bank', key, 'bank'), []);
  }
});

test('normalizes lookup keys without removing accents or changing case', () => {
  assert.deepEqual(examplesFor(catalog, ' e\u0301e\u0301n ', ' one ', 'één'), catalog.words['één']);
  assert.deepEqual(examplesFor(catalog, 'een', 'one', 'een'), []);
  assert.deepEqual(examplesFor(catalog, 'Één', 'one', 'Één'), []);
  assert.deepEqual(examplesFor(catalog, 'toString', 'house', ''), []);
});

test('finds the related form as a whole target rather than highlighting a fragment', () => {
  const { targetIndex } = wordExamples;
  const examples = examplesFor(catalog, 'opstaan', 'get up', 'stond');
  assert.equal(examples[0][2], 'staat');
  assert.equal(targetIndex('Het bestaat. Hij staat op.', 'staat'), 'Het bestaat. Hij '.length);
  assert.equal(targetIndex('Er bestaan regels.', 'staan'), -1);
  assert.equal(targetIndex('Het is een tv-gids.', 'gids'), -1);
  assert.equal(targetIndex('Ik lees ’s avonds.', '’s avonds'), 8);
  assert.equal(targetIndex('Om 8 uur, d.w.z. over één uur.', 'd.w.z.'), 10);
});
