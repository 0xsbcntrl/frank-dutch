import { test } from 'node:test';
import assert from 'node:assert/strict';
import { googleTranslateUrl, pronunciation } from '../static/pronunciation.mjs';

test('writes the house word in Hangul and Latin letters', () => {
  assert.deepEqual(pronunciation('집'), { hangul: '집', latin: 'jip', audio: '집' });
});

test('shows how the form a reader clicked differs from its headword', () => {
  assert.deepEqual(pronunciation('집에'), { hangul: '지베', latin: 'ji-be', audio: '집에' });
  assert.equal(pronunciation('꽃').hangul, '꼳');
  assert.equal(pronunciation('꽃이').hangul, '꼬치');
  assert.equal(pronunciation('닭이').hangul, '달기');
});

test('handles assimilation, tense consonants, and dictionary overrides', () => {
  assert.equal(pronunciation('국물').latin, 'gung-mul');
  assert.equal(pronunciation('신라').latin, 'sil-la');
  assert.equal(pronunciation('학교').latin, 'hak-kkyo');
  assert.equal(pronunciation('핥다').hangul, '할따');
  assert.equal(pronunciation('없어요').hangul, '업써요');
});

test('normalizes Hangul and whitespace and speaks a standalone consonant by name', () => {
  assert.equal(pronunciation('집').latin, 'jip');
  assert.equal(pronunciation(' 안녕히  가세요 ').latin, 'an-nyeong-hi ga-se-yo');
  assert.deepEqual(pronunciation('ㄱ'), { hangul: '기역', latin: 'gi-yeok', audio: '기역' });
});

test('Google Translate opens Korean source text as data, including spaces and symbols', () => {
  const url = new URL(googleTranslateUrl('집에 가요 & 물'));
  assert.equal(url.origin, 'https://translate.google.com');
  assert.equal(url.searchParams.get('sl'), 'ko');
  assert.equal(url.searchParams.get('tl'), 'en');
  assert.equal(url.searchParams.get('text'), '집에 가요 & 물');
});
