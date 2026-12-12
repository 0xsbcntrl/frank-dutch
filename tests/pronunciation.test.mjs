import { test } from 'node:test';
import assert from 'node:assert/strict';
import { pronunciation } from '../static/pronunciation.mjs';

test('uses an ear-first reading for a word-initial Korean affricate', () => {
  assert.deepEqual(pronunciation('집'), { hangul: '집', hint: 'chip' });
  assert.equal(pronunciation('자').hint, 'chah');
  assert.equal(pronunciation('짜').hint, 'tchah');
  assert.equal(pronunciation('차').hint, 'ch’ah');
  assert.equal(pronunciation('모자').hint, 'moh-jah');
});

test('shows how the form a reader clicked differs from its headword', () => {
  assert.deepEqual(pronunciation('집에'), { hangul: '지베', hint: 'chee-beh' });
  assert.equal(pronunciation('꽃').hangul, '꼳');
  assert.equal(pronunciation('꽃이').hangul, '꼬치');
  assert.equal(pronunciation('닭이').hangul, '달기');
});

test('handles assimilation, tense consonants, and dictionary overrides', () => {
  assert.equal(pronunciation('국물').hint, 'koong-mool');
  assert.equal(pronunciation('신라').hint, 'shil-lah');
  assert.equal(pronunciation('학교').hint, 'hahk-kkyoh');
  assert.equal(pronunciation('핥다').hangul, '할따');
  assert.equal(pronunciation('없어요').hangul, '업써요');
});

test('normalizes Hangul and whitespace and spells an isolated consonant by name', () => {
  assert.equal(pronunciation('집').hint, 'chip');
  assert.equal(pronunciation(' 안녕히  가세요 ').hint, 'ahn-nyuhng-hee kah-seh-yoh');
  assert.deepEqual(pronunciation('ㄱ'), { hangul: '기역', hint: 'kee-yuhk' });
});

test('gives a connected ear-first reading for the entire lesson or popup example', () => {
  assert.deepEqual(pronunciation('고양이 한 마리가 있어요.'), {
    hangul: '고양이 한 마리가 이써요.',
    hint: 'koh-yahng-ee hahn mah-ree-gah ee-ssuh-yoh.',
  });
  assert.deepEqual(pronunciation(' 집에  가요. '), {
    hangul: '지베 가요.',
    hint: 'chee-beh kah-yoh.',
  });
});
