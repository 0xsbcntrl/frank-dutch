import { spokenHangul } from './spoken-hangul.mjs';
import { phraseHangul } from './phrase-hangul.mjs';
import { normalizeStudyText } from './study-key.mjs';

const initialSounds = [
  'k', 'kk', 'n', 't', 'tt', 'r', 'm', 'p', 'pp', 's', 'ss', '',
  'ch', 'tch', 'ch’', 'k’', 't’', 'p’', 'h',
];
const vowels = [
  'ah', 'eh', 'yah', 'yeh', 'uh', 'eh', 'yuh', 'yeh', 'oh', 'wah', 'weh',
  'weh', 'yoh', 'oo', 'wuh', 'weh', 'wee', 'yoo', 'eu', 'eui', 'ee',
];
const finals = [
  '', 'k', 'k', 'k', 'n', 'n', 'n', 't', 'l', 'k', 'm', 'l', 'l', 'l',
  'p', 'l', 'm', 'p', 'p', 't', 't', 'ng', 't', 't', 'k', 't', 'p', 't',
];
const voicedOnsets = new Map([['k', 'g'], ['t', 'd'], ['p', 'b'], ['ch', 'j']]);
const sonorantFinals = new Set(['', 'l', 'm', 'n', 'ng']);

function earSpelling(hangul) {
  return hangul.replace(/[가-힣]+/gu, word => {
    let previousFinal = null;
    return [...word].map(letter => {
      const index = letter.codePointAt(0) - 0xAC00;
      const initial = initialSounds[Math.floor(index / 588)];
      const vowel = vowels[Math.floor(index / 28) % 21];
      const final = finals[index % 28];
      let onset = sonorantFinals.has(previousFinal) ? voicedOnsets.get(initial) ?? initial : initial;
      if (initial === 'r' && previousFinal === 'l') onset = 'l';
      if (vowel === 'ee' || vowel.startsWith('y')) {
        if (initial === 's') onset = 'sh';
        if (initial === 'ss') onset = 'ssh';
      }
      const nucleus = vowel === 'ee' && final ? 'i' : vowel;
      previousFinal = final;
      return onset + nucleus + final;
    }).join('-');
  });
}

export function pronunciation(text) {
  const written = normalizeStudyText(text);
  let hangul = written;
  if (Object.hasOwn(phraseHangul, written)) hangul = phraseHangul[written];
  else if (Object.hasOwn(spokenHangul, written)) hangul = spokenHangul[written];
  return {
    hangul,
    hint: earSpelling(hangul),
  };
}
