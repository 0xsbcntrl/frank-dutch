const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFile } = require('node:fs/promises');
const { createServer } = require('node:http');
const { extname, resolve, sep } = require('node:path');
const { chromium, devices } = require(process.env.PLAYWRIGHT || 'playwright');

const output = resolve(process.argv[2]);
const prefix = '/frank-dutch/';
const source = 'https://en.wikisource.org/wiki/English_Fairy_Tales/The_Story_of_the_Three_Little_Pigs';
const embed = 'https://archive.org/embed/englishfairytal00jacogoog';
const types = { '.mjs': 'text/javascript', '.html': 'text/html', '.css': 'text/css', '.svg': 'image/svg+xml',
  '.json': 'application/json', '.mp3': 'audio/mpeg' };
const checksum = bytes => createHash('sha256').update(bytes).digest('hex');

async function run() {
  const server = createServer(async (req, res) => {
    const path = new URL(req.url, 'http://localhost').pathname;
    if (!path.startsWith(prefix)) return res.writeHead(404).end();
    const file = resolve(output, path.slice(prefix.length), ...(path.endsWith('/') ? ['index.html'] : []));
    if (!file.startsWith(output + sep)) return res.writeHead(404).end();
    try {
      const bytes = await readFile(file);
      res.writeHead(200, { 'Content-Type': types[extname(file)] || 'application/octet-stream' }).end(bytes);
    } catch { res.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const origin = `http://127.0.0.1:${server.address().port}`;
  try {
    const browser = await chromium.launch();
    try {
      const page = await browser.newPage(devices['Pixel 7']);
      let embedMode = 'blocked';
      await page.route('**/*', route => {
        const url = route.request().url();
        if (url.startsWith(origin + '/')) return route.continue();
        if (url === source) return route.fulfill({ contentType: 'text/html', body: '<h1>Original chapter</h1>' });
        if (embedMode === 'live' && new URL(url).hostname.endsWith('.archive.org')) return route.continue();
        if (embedMode === 'live' && new URL(url).hostname === 'archive.org') return route.continue();
        return route.abort();
      });
      await page.addInitScript(() => {
        Object.defineProperty(window, 'speechSynthesis', { get() { throw new Error('Expected recorded audio'); } });
        const { start, stop } = AudioBufferSourceNode.prototype;
        window.clipSources = new Set();
        AudioBufferSourceNode.prototype.start = function (...args) {
          if ([...document.querySelectorAll('audio[data-passage]')].some(audio => !audio.paused)) {
            throw new Error('A narration is still playing when popup audio starts');
          }
          start.apply(this, args);
          clipSources.add(this);
          this.addEventListener('ended', () => clipSources.delete(this), { once: true });
        };
        AudioBufferSourceNode.prototype.stop = function (...args) {
          stop.apply(this, args);
          clipSources.delete(this);
        };
      });
      const snapshots = [];
      for (const locale of ['', 'pt-br/']) {
        const local = Boolean(locale);
        embedMode = 'blocked';
        const url = origin + prefix + locale + 'stories/drie-biggetjes/';
        await page.goto(url);
        await page.locator('.spread-art img').evaluateAll(async images => {
          for (const image of images) { image.loading = 'eager'; await image.decode(); }
        });
        const translations = page.locator('.spread details');
        assert.equal(await translations.count(), 2);
        assert.deepEqual(await translations.evaluateAll(details => details.map(node => node.open)), [false, false]);
        await translations.first().locator('summary').tap();
        const meaning = await translations.first().innerText();
        const hints = page.locator('[data-story-pronunciation]:visible');
        const toggle = page.locator('[data-show-story-pronunciation]');
        assert.equal(await hints.count(), 0);
        await toggle.press('Space');
        assert.equal(await hints.count(), 6);
        const hintSnapshot = await hints.locator('[lang=nl]').allTextContents();
        await toggle.press('Space');
        assert.equal(await hints.count(), 0);
        assert.equal(await toggle.evaluate(node => node === document.activeElement), true);
        assert.equal(await translations.first().innerText(), meaning);
        if (process.env.FD08_SCREENSHOT && !local) await page.screenshot({ path: process.env.FD08_SCREENSHOT, fullPage: true });

        const players = page.locator('audio[data-passage]');
        assert.equal(await players.count(), 2);
        const player = index => players.nth(index);
        async function start(index) { await player(index).evaluate(element => element.play()); }
        async function audible(index) {
          await page.waitForFunction(index => {
            const element = document.querySelectorAll('audio[data-passage]')[index];
            return !element.paused && element.currentTime > .18;
          }, index);
        }
        const recordings = [];
        for (const index of [0, 1]) {
          const attr = await player(index).getAttribute('src');
          assert.match(attr, /^\/frank-dutch\/audio\/passages\/[a-f0-9]{20}\.mp3$/);
          const delivered = page.waitForResponse(response => response.url() === origin + attr);
          await start(index);
          const bytes = await (await delivered).body();
          assert.deepEqual(bytes, await readFile(resolve(output, attr.slice(prefix.length))));
          await audible(index);
          if (index === 1) assert.equal(await player(0).evaluate(element => element.paused), true);
          await page.waitForFunction(index => Number.isFinite(document.querySelectorAll('audio[data-passage]')[index].duration), index);
          const seconds = await player(index).evaluate(element => element.duration);
          assert.ok(Math.abs(seconds - (index === 0 ? 6.984 : 8.016)) < .1, `Unexpected spread ${index + 1} duration: ${seconds}s`);
          recordings.push({ attr, sha: checksum(bytes) });
        }

        await page.locator('[data-word=biggetje]').first().tap();
        const popup = page.locator('.word-dialog');
        assert.equal(await popup.locator('h2').textContent(), 'biggetjes');
        assert.equal(await popup.locator('#word-dialog-definition').textContent(), local ? 'porquinho' : 'little pig');
        await popup.getByRole('button', { name: local ? 'Ouvir' : 'Listen', exact: true }).tap();
        await page.waitForFunction(() => clipSources.size === 1);
        assert.equal(await player(1).evaluate(element => element.paused), true);
        await popup.getByRole('button', { name: local ? 'Ouvir exemplo 1' : 'Listen to example 1' }).tap();
        await page.waitForFunction(() => [...clipSources].some(clip => clip.buffer.duration > 1.5));
        await start(0);
        await page.waitForFunction(() => clipSources.size === 0);
        await popup.locator('.dialog-close').tap();
        for (const index of [0, 1]) {
          await player(index).evaluate(element => { element.currentTime = 0; });
          await start(index);
          await page.waitForFunction(index => document.querySelectorAll('audio[data-passage]')[index].ended, index);
        }

        const link = page.locator('#behind-the-story a[aria-haspopup=dialog]');
        const dialog = page.locator('#reference-dialog');
        const frame = dialog.locator('iframe');
        await link.press('Enter');
        await dialog.waitFor();
        assert.equal(await dialog.locator('button').evaluate(node => node === document.activeElement), true);
        assert.equal(await frame.getAttribute('src'), embed);
        assert.equal(await dialog.locator('#reference-publisher').textContent(), 'Wikisource');
        assert.match(await dialog.locator('#reference-embed-publisher').textContent(), local ? /Internet Archive · Fonte incorporada/ : /Internet Archive · Embedded source/);
        assert.match(await dialog.locator('#reference-embed-note').innerText(), local ? /Se a edição digitalizada não carregar/ : /If the scan does not load/);
        await page.keyboard.press('Escape');
        await dialog.waitFor({ state: 'hidden' });
        await page.waitForFunction(() => !document.querySelector('#reference-frame').hasAttribute('src'));
        assert.equal(await link.evaluate(node => node === document.activeElement), true);
        if (process.env.FD08_LIVE_EMBED && !local) {
          embedMode = 'live';
          await link.press('Enter');
          const scan = dialog.frameLocator('iframe').locator('.BRpageimage').first();
          await scan.waitFor({ timeout: 25000 });
          await scan.evaluate(image => image.decode());
          await page.keyboard.press('Escape');
          await dialog.waitFor({ state: 'hidden' });
          console.log('Live Internet Archive scan: BookReader displayed and decoded a scanned page in the sandbox.');
        }
        embedMode = 'blocked';
        await link.press('Enter');
        const original = dialog.locator('#reference-source');
        assert.equal(await original.getAttribute('href'), source);
        assert.equal(await original.getAttribute('target'), null);
        await original.press('Enter');
        await page.waitForURL(source);
        assert.equal(page.context().pages().length, 1);
        snapshots.push({ hintSnapshot, recordings });
      }
      assert.deepEqual(snapshots[0], snapshots[1]);
      console.log('Mobile Chromium under /frank-dutch/: same six hints and two MP3s in EN/pt-BR; both spreads reached ended, no playback overlap. Reference credit, blocked-embed fallback, same-tab source, Escape and focus return passed.');
    } finally { await browser.close(); }
  } finally { server.close(); }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
