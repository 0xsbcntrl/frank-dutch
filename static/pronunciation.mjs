import { spokenHangul } from './spoken-hangul.mjs';

const initials = ['g', 'kk', 'n', 'd', 'tt', 'r', 'm', 'b', 'pp', 's', 'ss', '', 'j', 'jj', 'ch', 'k', 't', 'p', 'h'];
const vowels = ['a', 'ae', 'ya', 'yae', 'eo', 'e', 'yeo', 'ye', 'o', 'wa', 'wae', 'oe', 'yo', 'u', 'wo', 'we', 'wi', 'yu', 'eu', 'ui', 'i'];
const finals = ['', 'k', 'k', 'k', 'n', 'n', 'n', 't', 'l', 'k', 'm', 'l', 'l', 'l', 'p', 'l', 'm', 'p', 'p', 't', 't', 'ng', 't', 't', 'k', 't', 'p', 't'];

function romanize(hangul) {
  return hangul.replace(/[가-힣]+/gu, word => {
    let previousFinal = '';
    return [...word].map(letter => {
      const index = letter.codePointAt(0) - 0xAC00;
      const initial = initials[Math.floor(index / 588)];
      const vowel = vowels[Math.floor(index / 28) % 21];
      const final = finals[index % 28];
      const onset = initial === 'r' && previousFinal === 'l' ? 'l' : initial;
      previousFinal = final;
      return onset + vowel + final;
    }).join('-');
  });
}

export function pronunciation(text) {
  const written = text.normalize('NFC').trim().replace(/\s+/gu, ' ');
  const hangul = Object.hasOwn(spokenHangul, written) ? spokenHangul[written] : written;
  return {
    hangul,
    latin: romanize(hangul),
    audio: /^[ㄱ-ㅣ]$/u.test(written) ? hangul : written,
  };
}

export function googleTranslateUrl(text) {
  const url = new URL('https://translate.google.com/');
  url.search = new URLSearchParams({ sl: 'ko', tl: 'en', text, op: 'translate' });
  return url.href;
}

export function playKorean(text, status) {
  const speech = window.speechSynthesis;
  const voice = speech?.getVoices().find(candidate => candidate.localService && /^ko(?:-|_|$)/i.test(candidate.lang));
  if (!voice) {
    status.textContent = 'No Korean system voice. Try Google Translate.';
    return;
  }
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = 'ko-KR';
  utterance.voice = voice;
  utterance.rate = 0.82;
  utterance.onerror = event => {
    if (event.error !== 'interrupted' && event.error !== 'canceled') {
      status.textContent = 'Audio could not play. Try Google Translate.';
    }
  };
  speech.cancel();
  status.textContent = '';
  speech.speak(utterance);
}
