const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFile } = require('node:fs/promises');
const { createServer } = require('node:http');
const { extname, resolve, sep } = require('node:path');
const { setTimeout: delay } = require('node:timers/promises');
const { chromium, devices } = require(process.env.PLAYWRIGHT || 'playwright');

const output = resolve(process.argv[2]);
const prefix = '/frank-dutch/';
const lesson = 'lessons/everyday/first-words/';
const mime = { '.mjs': 'text/javascript', '.js': 'text/javascript', '.json': 'application/json',
  '.html': 'text/html', '.css': 'text/css' };
const hash = bytes => createHash('sha256').update(bytes).digest('hex');

async function waitFor(check) {
  const deadline = Date.now() + 5000;
  while (!check()) {
    assert.ok(Date.now() < deadline, 'Timed out waiting for audio request');
    await delay(15);
  }
}

async function run() {
  let mode = 'range';
  let held;
  const requests = [];
  const server = createServer(async (req, res) => {
    const path = new URL(req.url, 'http://localhost').pathname;
    if (!path.startsWith(prefix)) return res.writeHead(404).end();
    const relative = path.slice(prefix.length);
    const file = resolve(output, relative, ...(path.endsWith('/') ? ['index.html'] : []));
    try {
      if (!file.startsWith(output + sep)) return res.writeHead(404).end();
      const bytes = await readFile(file);
      res.setHeader('Content-Type', mime[extname(file)] || 'application/octet-stream');
      res.setHeader('Cache-Control', 'no-store');
      if (extname(file) !== '.bin') return res.writeHead(200).end(bytes);
      const range = /^bytes=(\d+)-(\d+)$/.exec(req.headers.range);
      if (!range) return res.writeHead(416).end();
      const [, start, end] = range;
      const clip = bytes.subarray(Number(start), Number(end) + 1);
      const record = { path, sha: hash(clip), status: mode === 'full' ? 200 : 206, cancelled: false };
      requests.push(record);
      if (mode === 'network') return req.socket.destroy();
      if (mode === 'hold') {
        held = record;
        mode = 'range';
        res.on('close', () => { record.cancelled = !res.writableEnded; });
        return;
      }
      if (mode === 'full') return res.writeHead(200).end(bytes);
      res.setHeader('Content-Range', `bytes ${start}-${end}/${bytes.length}`);
      res.writeHead(206).end(mode === 'truncate' ? clip.subarray(0, -1) : clip);
    } catch (error) {
      res.writeHead(404).end();
    }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const origin = `http://127.0.0.1:${server.address().port}`;
  try {
    const browser = await chromium.launch();
    try {
      const page = await browser.newPage(devices['Pixel 7']);
      await page.route('**/*', route => route.request().url().startsWith(origin + '/') ? route.continue() : route.abort());
      await page.addInitScript(() => {
        Object.defineProperty(window, 'speechSynthesis', { get() { throw new Error('Must use the packed audio'); } });
        window.audioEvidence = { starts: [], active: 0, peak: 0 };
        const evidence = window.audioEvidence;
        const { start, stop } = AudioBufferSourceNode.prototype;
        const active = new Set();
        function ended(source) {
          active.delete(source);
          evidence.active = active.size;
        }
        AudioBufferSourceNode.prototype.start = function (...args) {
          start.apply(this, args);
          this.addEventListener('ended', () => ended(this), { once: true });
          active.add(this);
          evidence.starts.push({ seconds: this.buffer.duration, state: this.context.state });
          evidence.active = active.size;
          evidence.peak = Math.max(evidence.peak, evidence.active);
        };
        AudioBufferSourceNode.prototype.stop = function (...args) {
          stop.apply(this, args);
          ended(this);
        };
      });
      const manifest = JSON.parse(await readFile(resolve(output, 'audio/manifest.json'), 'utf8'));
      const snapshots = [];
      for (const locale of ['', 'pt-br/']) {
        const local = Boolean(locale);
        const pageURL = origin + prefix + locale + lesson;
        await page.goto(pageURL);
        const module = page.locator('#frank-vocabulary');
        const paths = [];
        for (const [attribute, path] of [['data-audio-index', 'audio'], ['data-phrase-audio-index', 'audio/examples']]) {
          const url = await module.getAttribute(attribute);
          const bytes = await readFile(resolve(output, url.slice(prefix.length)));
          assert.equal(url, `${prefix}${path}/index.${hash(bytes)}.json`);
          paths.push(url);
        }
        assert.equal(await page.locator('meta[name=robots]').first().getAttribute('content'), 'noindex, nofollow');
        const starts = () => page.evaluate(() => audioEvidence.starts.length);
        let count = 0;
        const checks = [];
        async function hear(button, text, status) {
          const requestNumber = requests.length;
          await button.tap();
          await page.waitForFunction(count => audioEvidence.starts.length === count, ++count);
          const record = requests[requestNumber];
          assert.equal(record.status, status);
          assert.equal(record.sha, manifest.clips[text].sha256);
          const playback = await page.evaluate(() => audioEvidence.starts.at(-1));
          assert.equal(playback.state, 'running');
          assert.ok(playback.seconds >= 0.4);
          checks.push(record.path);
        }

        const man = page.locator('button[data-say="man"], button[data-say="Geen clipexemplaar."]');
        const maan = page.locator('button[data-say="maan"]');
        const loading = man.locator('..').getByRole('status');
        const unavailable = local ? /Não foi possível reproduzir/ : /Audio could not play/;
        mode = 'range';
        await hear(man, 'man', 206);
        mode = 'full';
        await hear(maan, 'maan', 200);

        mode = 'hold';
        held = undefined;
        await man.tap();
        await waitFor(() => held);
        assert.match(await loading.textContent(), local ? /Carregando/ : /Loading/);
        await hear(maan, 'maan', 206);
        await waitFor(() => held.cancelled);
        assert.equal(await loading.textContent(), '');
        assert.equal(await starts(), count);
        assert.equal(await page.evaluate(() => audioEvidence.peak), 1);

        for (const failure of ['network', 'truncate', 'missing']) {
          mode = failure;
          const before = requests.length;
          await man.evaluate((button, missing) => { button.dataset.say = missing ? 'Geen clipexemplaar.' : 'man'; }, failure === 'missing');
          await man.tap();
          await loading.filter({ hasText: unavailable }).waitFor();
          assert.equal(await starts(), count);
          if (failure === 'network') assert.ok(requests.length > before); // Chromium may retry a reset connection.
          else assert.equal(requests.length, before + (failure === 'missing' ? 0 : 1));
        }

        mode = 'range';
        const popup = page.getByRole('dialog');
        await page.locator('button[data-word="huis"]').filter({ hasText: 'huizen' }).first().tap();
        await hear(popup.getByRole('button', { name: local ? 'Ouvir' : 'Listen', exact: true }), 'huizen', 206);
        const phrase = popup.locator('li').filter({ has: page.getByText('Dit is een huis.', { exact: true }) });
        await hear(phrase.getByRole('button', { name: /Listen to example|Ouvir exemplo/ }), 'Dit is een huis.', 206);
        const newPhrase = popup.locator('li').filter({ has: page.getByText('Ik zie drie huizen.', { exact: true }) });
        await hear(newPhrase.getByRole('button', { name: /Listen to example|Ouvir exemplo/ }), 'Ik zie drie huizen.', 206);
        await popup.locator('.dialog-close').tap();
        for (const response of ['Drie huizen.', 'Eén huis blijft staan.', 'De wolf blaast twee huizen om.']) {
          const recall = page.locator('details.recall').filter({ has: page.locator(`button[data-say="${response}"]`) });
          await recall.locator('summary').tap();
          await hear(recall.locator('button[data-say]'), response, 206);
        }
        assert.equal(await page.evaluate(() => audioEvidence.peak), 1);
        snapshots.push({ paths, checks });
      }
      assert.deepEqual(snapshots[0], snapshots[1]);
      console.log('Mobile Chromium under /frank-dutch/: EN/pt-BR share fingerprinted indices and played clip bytes; 206, 200, cancellation, network failure, truncation and missing clip verified.');
    } finally {
      await browser.close();
    }
  } finally {
    server.close();
  }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
