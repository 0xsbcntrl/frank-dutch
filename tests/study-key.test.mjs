import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { normalizeStudyText } from '../static/study-key.mjs';

const vectors = JSON.parse(readFileSync(new URL('./fixtures/study-keys.json', import.meta.url), 'utf8'));

test('study keys share NFC and whitespace rules with the data generators', () => {
  for (const [source, expected] of vectors) {
    assert.equal(normalizeStudyText(source), expected, JSON.stringify(source));
  }
});
