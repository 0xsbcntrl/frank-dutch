import { ui } from './ui-language.mjs';
import { assetURL } from './asset-url.mjs';
import { normalizeStudyText } from './study-key.mjs';

const wordIndex = assetURL('audioIndex', './audio/index.json');
const phraseIndex = assetURL('phraseAudioIndex', './audio/examples/index.json');
let audioContext;
let currentSource;
let currentRequest;
const indexRequests = new Map();

export async function readClip(directory, entry, signal, request = fetch) {
  const [pack, start, size] = entry;
  const end = start + size - 1;
  const response = await request(new URL(pack, directory), {
    headers: { Range: `bytes=${start}-${end}` },
    signal,
  });
  if (response.status !== 200 && response.status !== 206) {
    throw new Error('The pronunciation clip could not be fetched.');
  }
  if (response.status === 206) {
    const range = /^bytes (\d+)-(\d+)\/(\d+|\*)$/.exec(response.headers.get('Content-Range'));
    if (!range || Number(range[1]) !== start || Number(range[2]) !== end || (range[3] !== '*' && Number(range[3]) <= end)) {
      throw new Error('The pronunciation range does not match the requested clip.');
    }
  }
  const bytes = await response.arrayBuffer();
  const clip = response.status === 206 ? bytes : bytes.slice(start, start + size);
  if (clip.byteLength !== size) throw new Error('The pronunciation clip is incomplete.');
  return clip;
}

function audioIndex(indexURL) {
  const url = indexURL.href;
  if (!indexRequests.has(url)) {
    const pending = fetch(url)
      .then(response => {
        if (!response.ok) throw new Error('The pronunciation index could not be fetched.');
        return response.json();
      })
      .catch(error => {
        indexRequests.delete(url);
        throw error;
      });
    indexRequests.set(url, pending);
  }
  return indexRequests.get(url);
}

export function stopStudyAudio() {
  if (currentRequest) {
    currentRequest.controller.abort();
    currentRequest.status.textContent = '';
    currentRequest = undefined;
  }
  if (currentSource) {
    currentSource.stop();
    currentSource = undefined;
  }
}

export async function playStudyAudio(text, status, library) {
  stopStudyAudio();
  status.textContent = ui.audioLoading;
  const controller = new AbortController();
  const request = { controller, status };
  currentRequest = request;
  const indexURL = library === 'examples' ? phraseIndex : wordIndex;
  const written = normalizeStudyText(text);
  try {
    audioContext ??= new AudioContext();
    // Resume while the Listen click still grants playback permission on mobile.
    const [index] = await Promise.all([audioIndex(indexURL), audioContext.resume()]);
    if (controller.signal.aborted) return;
    const entry = Object.hasOwn(index.clips, written) ? index.clips[written] : undefined;
    if (!entry) throw new Error('No pronunciation clip for this text.');
    const [bucket, offset, length] = entry;
    const clip = await readClip(indexURL, [index.packs[bucket], offset, length], controller.signal);
    if (controller.signal.aborted) return;
    const decoded = await audioContext.decodeAudioData(clip);
    if (controller.signal.aborted) return;

    const source = audioContext.createBufferSource();
    source.buffer = decoded;
    source.connect(audioContext.destination);
    source.onended = () => {
      if (currentSource === source) currentSource = undefined;
    };
    source.start();
    currentSource = source;
    status.textContent = '';
  } catch {
    if (!controller.signal.aborted) status.textContent = ui.audioUnavailable;
  } finally {
    if (currentRequest === request) currentRequest = undefined;
  }
}
