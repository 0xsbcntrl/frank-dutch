import { assetURL } from './asset-url.mjs';

const portuguese = globalThis.document?.documentElement.lang.toLowerCase() === 'pt-br';

const english = {
  approximateSound: 'Approximate sound',
  listen: 'Listen',
  listenPhrase: 'Listen to phrase',
  listenExample: 'Listen to example',
  savedWord: 'saved word',
  remove: 'Remove',
  removed: word => 'Removed ' + word + '.',
  storageUnavailable: 'Saved words could not load. Check whether your browser is blocking storage.',
  changeNotSaved: 'This change applies to this page only. Your browser could not save it.',
  searchResults: count => 'Results: ' + count,
  showMeaning: 'Show meaning',
  inUse: 'In use',
  loadingExamples: 'Loading examples…',
  noExamples: 'No examples for this entry yet.',
  examplesUnavailable: 'Examples could not load. Reopen this word to try again.',
  closeWord: 'Close word',
  saveWord: 'Save word',
  saved: 'Saved',
  saveMeaning: 'Save this meaning',
  added: 'Added to My words.',
  audioLoading: 'Loading audio…',
  audioUnavailable: 'Audio could not play. Try Listen again.',
  embeddedSource: 'Embedded source',
  meaningsUnavailable: 'Translations could not load. Reload the page to try again.',
};

const brazilian = {
  approximateSound: 'Som aproximado',
  listen: 'Ouvir',
  listenPhrase: 'Ouvir a frase',
  listenExample: 'Ouvir exemplo',
  savedWord: 'palavra salva',
  remove: 'Remover',
  removed: word => word + ' foi removida.',
  storageUnavailable: 'Não foi possível carregar as palavras salvas. Confira se o navegador está bloqueando o armazenamento.',
  changeNotSaved: 'A mudança vale só nesta página. O navegador não conseguiu salvá-la.',
  searchResults: count => 'Resultados: ' + count,
  showMeaning: 'Mostrar significado',
  inUse: 'Exemplos de uso',
  loadingExamples: 'Carregando exemplos…',
  noExamples: 'Ainda não há exemplos para esta palavra.',
  examplesUnavailable: 'Não foi possível carregar os exemplos. Abra a palavra novamente para tentar de novo.',
  closeWord: 'Fechar palavra',
  saveWord: 'Salvar palavra',
  saved: 'Salva',
  saveMeaning: 'Salvar este significado',
  added: 'Adicionada a Minhas palavras.',
  audioLoading: 'Carregando áudio…',
  audioUnavailable: 'Não foi possível reproduzir o áudio. Toque em Ouvir para tentar de novo.',
  embeddedSource: 'Fonte incorporada',
  meaningsUnavailable: 'Não foi possível carregar as traduções. Recarregue a página para tentar de novo.',
};

export const ui = portuguese ? brazilian : english;

export function localizedExample(english, brazilian) {
  return portuguese ? brazilian : english;
}

let pending;
let glosses = {};
export function localizedGloss(english) {
  return Object.hasOwn(glosses, english) ? glosses[english] : english;
}

export async function loadGlosses() {
  if (!portuguese) return;
  pending ??= fetch(assetURL('glosses', './pt-br-glosses.json'))
    .then(response => {
      if (!response.ok) throw new Error('Portuguese translations could not be fetched.');
      return response.json();
    })
    .then(translations => { glosses = translations; })
    .catch(error => {
      pending = undefined;
      throw error;
    });
  await pending;
}
