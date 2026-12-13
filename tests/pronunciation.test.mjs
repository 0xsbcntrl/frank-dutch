import assert from 'node:assert/strict';
import { test } from 'node:test';
import { pronunciation } from '../static/pronunciation.mjs';

test('matches the clicked form separately from its notebook lemma', () => {
  assert.equal(pronunciation('huizen')?.hint, 'HUI-zen');
  assert.equal(pronunciation('huis')?.hint, 'HUIS');
});

test('uses editorial stress for the whole phrase, not word-by-word lookup', () => {
  assert.equal(pronunciation('Dit is een huis.')?.hint, 'Dit is een HUIS.');
  assert.equal(pronunciation('Eén huis blijft staan.')?.hint, 'ÉÉN huis blijft STAAN.');
});

test('normalizes NFC and ECMAScript whitespace without folding case or accents', () => {
  assert.equal(pronunciation('\u00a0e\u0301e\u0301n\ufeff')?.hint, 'ÉÉN');
  assert.equal(pronunciation('\tIk\nzie\u00a0drie  huizen. ')?.hint, 'Ik zie DRIE HUI-zen.');
  assert.equal(pronunciation('een'), undefined);
  assert.equal(pronunciation('Huizen'), undefined);
});

test('does not pass the Dutch spelling off as a hint for missing keys', () => {
  assert.equal(pronunciation('huizen')?.written, 'huizen');
  assert.equal(pronunciation('huisje'), undefined);
  assert.equal(pronunciation('constructor'), undefined);
});
