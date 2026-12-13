const assert = require('node:assert/strict');
const { readFile } = require('node:fs/promises');
const { createServer } = require('node:http');
const { extname, resolve, sep } = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright');

const output = resolve(process.argv[2]);
const staticRoot = resolve(__dirname, '../static');
const lesson = '/lessons/everyday/first-words/';
const scene = '/stories/scene-fixture/';
const types = { '.mjs': 'text/javascript', '.js': 'text/javascript', '.json': 'application/json',
  '.html': 'text/html', '.css': 'text/css', '.svg': 'image/svg+xml' };

async function check() {
  const server = createServer(async (req, res) => {
    const path = new URL(req.url, 'http://localhost').pathname;
    const module = /^\/[\w-]+\.mjs$/.test(path);
    const catalog = path === '/word-examples.json';
    const root = module || catalog ? staticRoot : output;
    const file = resolve(root, '.' + path, path.endsWith('/') ? 'index.html' : '');
    try {
      if (!file.startsWith(root + sep)) throw new Error('Invalid path');
      const type = types[extname(file)] || 'application/octet-stream';
      const bytes = await readFile(file);
      res.writeHead(200, { 'Content-Type': type }).end(bytes);
    } catch {
      res.writeHead(404).end();
    }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const url = `http://127.0.0.1:${server.address().port}`;
  try {
    const browser = await chromium.launch();
    try {
      const page = await browser.newPage();
      await page.route('**/*', route => route.request().url().startsWith(url + '/') ? route.continue() : route.abort());
      const snapshots = [];
      for (const local of [false, true]) {
        const prefix = local ? '/pt-br' : '';
        await page.goto(url + prefix + lesson);
        const sceneLink = page.getByRole('link', { name: local ? 'Leia a cena de prática' : 'Read the practice scene' });
        assert.equal(await sceneLink.getAttribute('href'), prefix + scene);
        const records = [];
        for (const sense of [
          [lesson, 'house', 'huizen', 'house', 'casa', 'I see three houses.', 'Vejo três casas.'],
          [scene, 'bench', 'bank', 'bench', 'banco', "I'm sitting on the bench in the park.", 'Estou sentado no banco do parque.'],
          [scene, 'bank', 'bank', 'bank', 'banco', 'I work at a bank.', 'Trabalho em um banco.'],
        ]) {
          const [path, key, surface, enGloss, brGloss, enMeaning, brMeaning] = sense;
          await page.goto(url + prefix + path);
          await page.addScriptTag({ url: url + '/vocabulary.mjs', type: 'module' });
          const dialog = page.locator('.word-dialog');
          await dialog.waitFor({ state: 'attached' });
          const word = page.locator(`button[data-gloss-key="${key}"]`).filter({ hasText: surface }).first();
          await word.click();
          const heading = dialog.locator('h2');
          assert.equal(await heading.textContent(), surface);
          assert.equal(await heading.getAttribute('lang'), 'nl');
          assert.equal(await dialog.locator('#word-dialog-definition').textContent(), local ? brGloss : enGloss);
          const firstMeaning = local ? brMeaning : enMeaning;
          await dialog.getByText(firstMeaning, { exact: true }).waitFor();
          const phrases = dialog.locator('.word-example-phrase');
          assert.equal(await phrases.count(), 2);
          assert.deepEqual(await phrases.evaluateAll(lines => lines.map(line => line.lang)), ['nl', 'nl']);
          assert.equal(await phrases.first().locator('mark').textContent(), surface);
          assert.equal(await dialog.getByRole('button', { name: local ? 'Ouvir exemplo 1' : 'Listen to example 1' }).textContent(), local ? 'Ouvir a frase' : 'Listen to phrase');
          records.push({ key, lemma: await word.getAttribute('data-word'), phrases: await phrases.allTextContents() });
        }
        snapshots.push(records);
      }
      assert.deepEqual(snapshots[0], snapshots[1]);
      assert.notDeepEqual(snapshots[0][1].phrases, snapshots[0][2].phrases);
      console.log('Chromium: same three Dutch selections in EN and pt-BR, with localized glosses, meanings and listen controls.');
    } finally {
      await browser.close();
    }
  } finally {
    server.close();
  }
}

check().catch(error => { console.error(error); process.exitCode = 1; });
