const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFile } = require('node:fs/promises');
const { createServer } = require('node:http');
const { extname, resolve, sep } = require('node:path');
const playwright = require(process.env.PLAYWRIGHT || 'playwright');

const output = resolve(process.argv[2]);
const prefix = '/frank-dutch/';
const storyPath = 'stories/drie-biggetjes/';
const candidate = process.argv.includes('--candidate');
const legacy = { words: '[{"word":"집","meanings":["home"]}]', featured: 'legacy-story' };
const types = { '.html': 'text/html', '.css': 'text/css', '.mjs': 'text/javascript', '.js': 'text/javascript',
  '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.json': 'application/json', '.mp3': 'audio/mpeg' };
const matrix = [
  [['biggetjes', 'biggetje', 'little pig'], ['huizen', 'huis', 'house'], ['huis', 'huis', 'house'], ['wolf', 'wolf', 'wolf']],
  [['wolf', 'wolf', 'wolf'], ['blaast', 'omblazen', 'blow down'], ['huizen', 'huis', 'house'], ['Eén', 'één', 'one'],
    ['huis', 'huis', 'house'], ['biggetjes', 'biggetje', 'little pig'], ['huis', 'huis', 'house']],
];
const sha = bytes => createHash('sha256').update(bytes).digest('hex');

async function run() {
  const server = createServer(async (req, res) => {
    const path = new URL(req.url, 'http://localhost').pathname;
    if (!path.startsWith(prefix)) return res.writeHead(404).end();
    const file = resolve(output, path.slice(prefix.length), ...(path.endsWith('/') ? ['index.html'] : []));
    if (!file.startsWith(output + sep)) return res.writeHead(404).end();
    try {
      const bytes = await readFile(file);
      res.setHeader('Content-Type', types[extname(file)] || 'application/octet-stream');
      res.setHeader('Accept-Ranges', 'bytes');
      res.setHeader('Cache-Control', 'no-store');
      if (!req.headers.range) return res.writeHead(200, { 'Content-Length': bytes.length }).end(bytes);
      const range = /^bytes=(\d+)-(\d*)$/.exec(req.headers.range);
      if (!range) return res.writeHead(416).end();
      const start = Number(range[1]);
      const end = range[2] ? Math.min(Number(range[2]), bytes.length - 1) : bytes.length - 1;
      if (start > end) return res.writeHead(416, { 'Content-Range': `bytes */${bytes.length}` }).end();
      res.writeHead(206, { 'Content-Range': `bytes ${start}-${end}/${bytes.length}`, 'Content-Length': end - start + 1 });
      res.end(bytes.subarray(start, end + 1));
    } catch { res.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const origin = `http://127.0.0.1:${server.address().port}`;
  const base = origin + prefix;
  const localAsset = url => url.startsWith(base) || url.startsWith(`blob:${origin}/`);
  try {
    const manifest = JSON.parse(await readFile(resolve(__dirname, '../fixtures/fd-08/audio/manifest.json'), 'utf8'));
    for (const engine of (process.env.FD11_ENGINES || 'chromium').split(',')) {
      const browser = await playwright[engine].launch();
      try {
        for (const local of [false, true]) {
          const context = await browser.newContext({ viewport: { width: 320, height: 760 }, hasTouch: true });
          const page = await context.newPage();
          page.setDefaultTimeout(7500);
          const activity = [];
          const errors = [];
          let fail = true;
          const clipRequest = request => request.url().endsWith('.bin');
          page.on('pageerror', error => errors.push(error.stack));
          await page.route('**/*', route => {
            const request = route.request();
            const url = request.url();
            activity.push(url);
            if (!localAsset(url)) return route.abort();
            if (fail && page.url().endsWith(storyPath) &&
              (clipRequest(request) || /\/word-examples\.[\da-f]+\.json$/.test(url))) return route.abort();
            return route.continue();
          });
          await page.addInitScript(() => {
            Object.defineProperty(window, 'speechSynthesis', { get() { throw new Error('Expected recorded Dutch audio'); } });
            const { start, stop } = AudioBufferSourceNode.prototype;
            const active = new Set();
            window.played = [];
            AudioBufferSourceNode.prototype.start = function (...args) {
              start.apply(this, args);
              active.add(this);
              this.addEventListener('ended', () => active.delete(this), { once: true });
              window.played.push({ state: this.context.state, duration: this.buffer.duration, concurrent: active.size });
            };
            AudioBufferSourceNode.prototype.stop = function (...args) {
              stop.apply(this, args);
              if ((args[0] || 0) <= this.context.currentTime) active.delete(this);
            };
          });
          const L = (en, br) => local ? br : en;
          const home = base + L('', 'pt-br/');
          const visible = locator => locator.waitFor({ state: 'visible' });
          const focus = async locator => locator.evaluate(node => node === document.activeElement);
          const fits = async () => {
            await page.evaluate(() => document.fonts.ready);
            assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), page.url());
            assert.equal(await page.locator('[lang="ko"]').count(), 0, page.url());
          };
          const played = () => page.evaluate(() => window.played.length);
          const play = async (control, text) => {
            const count = await played();
            const delivered = page.waitForResponse(response => clipRequest(response.request()) && response.status() === 206);
            await control.press('Enter');
            assert.equal(sha(await (await delivered).body()), manifest.clips[text].sha256);
            await page.waitForFunction(count => window.played.length === count + 1, count);
            const last = await page.evaluate(() => window.played.at(-1));
            assert.equal(last.state, 'running');
            assert.ok(last.duration > 0.4);
          };
          if (candidate) {
            await page.goto(home + 'vocabulary/');
            const empty = page.locator('[data-empty]:visible');
            assert.match(await empty.textContent(), L(/Tap a Dutch word/, /palavra em holandês/));
            if (local) {
              await page.evaluate(({ words, featured }) => {
                localStorage.setItem('frank-korean.words.v1', words);
                sessionStorage.setItem('frank-korean.featured-story', featured);
              }, legacy);
              await page.reload();
              assert.match(await empty.textContent(), /palavra em holandês/);
              assert.equal(await page.locator('[data-notebook] li').count(), 0);
            }
          }
          await page.goto(home);
          await fits();
          await page.locator('.hero .action').press('Enter');
          await page.waitForURL(home + 'lessons/pronunciation/sounds/');
          await fits();
          await play(page.locator('button[data-say="maan"]'), 'maan');
          await page.locator('.series-nav a').press('Enter');
          await page.waitForURL(home + 'lessons/everyday/first-words/');
          await fits();
          const recall = page.locator('details.recall').filter({ has: page.locator('button[data-say="Eén huis blijft staan."]') });
          const answer = recall.locator('.recall-answer');
          assert.equal(await answer.isVisible(), false);
          await recall.locator('summary').press('Enter');
          await visible(answer);
          assert.equal(await answer.textContent(), 'Eén huis blijft staan.');
          await visible(recall.getByText('ÉÉN huis blijft STAAN.', { exact: true }));
          await play(recall.locator('button[data-say]'), 'Eén huis blijft staan.');
          await page.getByRole('link', { name: L('Read The Three Little Pigs', 'Leia Os três porquinhos') }).press('Enter');
          await page.waitForURL(home + storyPath);
          await fits();
          const spreads = page.locator('.spread');
          assert.equal(await spreads.count(), 2);
          for (let i = 0; i < 2; i++) {
            const spread = spreads.nth(i);
            assert.deepEqual(await spread.locator('button[data-word]').evaluateAll(buttons =>
              buttons.map(b => [b.textContent.trim(), b.dataset.word, b.dataset.glossKey])), matrix[i]);
            assert.equal(await spread.locator('details').evaluate(details => details.open), false);
            await spread.locator('img').evaluate(image => { image.loading = 'eager'; return image.decode(); });
            const narration = spread.locator('audio[data-passage]');
            await narration.evaluate(audio => audio.play());
            await page.waitForFunction(src => document.querySelector(`audio[src="${src}"]`).ended,
              await narration.getAttribute('src'), { timeout: 15000 });
          }
          const popup = page.locator('.word-dialog');
          const plural = page.getByRole('button', { name: 'huizen', exact: true }).first();
          const close = popup.getByRole('button', { name: L('Close word', 'Fechar palavra') });
          const listen = popup.getByRole('button', { name: L('Listen', 'Ouvir'), exact: true });
          const save = popup.getByRole('button', { name: L('Save word', 'Salvar palavra'), exact: true });
          await plural.press('Enter');
          assert.equal(await focus(close), true);
          // macOS WebKit uses Option+Tab to reach every control with full keyboard access off.
          await page.keyboard.press(engine === 'webkit' && process.platform === 'darwin' ? 'Alt+Tab' : 'Tab');
          assert.equal(await focus(listen), true);
          await visible(popup.getByText(L('house', 'casa'), { exact: true }));
          await visible(popup.getByText('HUI-zen', { exact: true }));
          await visible(popup.getByRole('status').filter({ hasText: L('Examples could not load.', 'Não foi possível carregar os exemplos.') }));
          await page.keyboard.press('Enter');
          await visible(popup.getByRole('status').filter({ hasText: L('Audio could not play.', 'Não foi possível reproduzir o áudio.') }));
          assert.equal(await played(), 0);
          await page.keyboard.press('Escape');
          await popup.waitFor({ state: 'hidden' });
          await page.waitForFunction(() => document.activeElement.textContent.trim() === 'huizen');
          assert.equal(await focus(plural), true);

          fail = false;
          await plural.press('Enter');
          assert.equal(await popup.getByRole('heading', { level: 2 }).textContent(), 'huizen');
          const meaning = popup.getByText(L('I see three houses.', 'Vejo três casas.'), { exact: true });
          await visible(meaning);
          assert.equal(await popup.locator('.word-example-phrase').count(), 2);
          await visible(popup.getByText('Ik zie DRIE HUI-zen.', { exact: true }));
          assert.ok(await popup.evaluate(dialog => dialog.scrollWidth <= dialog.clientWidth));
          await fits();
          await play(listen, 'huizen');
          const example = popup.getByRole('button', { name: L('Listen to example 1', 'Ouvir exemplo 1') });
          await play(example, 'Ik zie drie huizen.');
          if (candidate) {
            const count = await played();
            await listen.tap();
            await page.waitForFunction(count => window.played.length === count + 1, count);
            await example.tap();
            await page.waitForFunction(count => window.played.length === count + 2, count);
            assert.deepEqual(await page.evaluate(() => played.slice(-2).map(row => row.concurrent)), [1, 1]);
          }
          await save.press('Enter');
          await popup.getByRole('button', { name: L('Saved', 'Salva'), exact: true }).waitFor();
          await page.keyboard.press('Escape');
          await popup.waitFor({ state: 'hidden' });
          await page.getByRole('button', { name: 'Eén', exact: true }).press('Enter');
          await visible(popup.getByText('ÉÉN', { exact: true }));
          await play(listen, 'Eén');
          await page.keyboard.press('Escape');
          await popup.waitFor({ state: 'hidden' });
          const singular = page.getByRole('button', { name: /^huis,/ }).first();
          await singular.press('Enter');
          assert.equal(await popup.getByRole('button', { name: L('Saved', 'Salva'), exact: true }).isDisabled(), true);
          await page.keyboard.press('Escape');
          await popup.waitFor({ state: 'hidden' });
          const other = base + L('pt-br/', '');
          await page.locator('.language-switch').press('Enter');
          await page.waitForURL(other + storyPath);
          const notebook = async () => {
            await page.getByRole('link', { name: L('Minhas palavras', 'My words'), exact: true }).first().press('Enter');
            await page.waitForURL(other + 'vocabulary/');
            const entry = page.locator('[data-notebook] li');
            await visible(entry.getByRole('heading', { name: 'huis', exact: true }));
            assert.equal(await entry.count(), 1);
            await entry.getByText(L('Mostrar significado', 'Show meaning'), { exact: true }).press('Enter');
            await visible(entry.getByText(L('casa', 'house'), { exact: true }));
            await fits();
          };
          await notebook();
          await page.goBack();
          assert.equal(page.url(), other + storyPath);
          await page.goBack();
          assert.equal(page.url(), home + storyPath);
          await page.goForward();
          assert.equal(page.url(), other + storyPath);
          await notebook();
          if (candidate && local) {
            assert.deepEqual(await page.evaluate(() => ({
              words: localStorage.getItem('frank-korean.words.v1'),
              featured: sessionStorage.getItem('frank-korean.featured-story'),
            })), legacy);
          }
          assert.deepEqual(errors, []);
          assert.deepEqual(activity.filter(url => !localAsset(url) || /hangul|korean|scene-fixture/i.test(url)), []);
          console.log(`${engine} ${browser.version()} · ${L('EN → pt-BR', 'pt-BR → EN')} · 320 CSS px: two narrations, recall, lexical matrix, focus, network recovery and saved word after history passed.${candidate ? ' Candidate: empty/legacy notebook and touch audio replacement passed.' : ''}`);
          await context.close();
        }
      } finally { await browser.close(); }
    }
  } finally { server.close(); }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
