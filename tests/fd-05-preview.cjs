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
        const storyLink = page.getByRole('link', { name: local ? 'Leia Os três porquinhos' : 'Read The Three Little Pigs' });
        assert.equal(await storyLink.getAttribute('href'), `${prefix}/stories/drie-biggetjes/`);
        const label = local ? 'Som aproximado' : 'Approximate sound';
        await page.locator('.reading').evaluate(reading => {
          const hint = document.createElement('p');
          hint.dataset.phrasePronunciation = 'Nog geen leestip.';
          reading.append(hint);
        });
        await page.addScriptTag({ url: url + '/vocabulary.mjs', type: 'module' });
        const lessonHint = page.locator('.example [data-phrase-pronunciation]').first();
        await lessonHint.waitFor();
        assert.match(await lessonHint.textContent(), new RegExp(`^${label}: Dit is een HUIS\\.`));
        assert.match(await page.locator('[data-sound-pronunciation="maan"]').textContent(), new RegExp(`^${label}: MAAN`));
        const missing = page.locator('[data-phrase-pronunciation="Nog geen leestip."]');
        assert.equal(await missing.isHidden(), true);
        assert.equal(await missing.textContent(), '');
        const recall = page.locator('details.recall').first();
        assert.equal(await recall.locator('.recall-answer').isVisible(), false);
        await recall.locator('summary').click();
        assert.deepEqual(await recall.locator(':scope > :not(summary)').evaluateAll(nodes => nodes.map(node =>
          node.matches('.sound-example') ? node.querySelector('button').dataset.say : node.textContent.trim())), [
          'Drie huizen.', `${label}: DRIE HUI-zen.`, 'Drie huizen.',
          local ? 'Use o plural depois de três.' : 'Use the plural after three.',
        ]);

        await page.goto(url + prefix + scene);
        await page.addScriptTag({ url: url + '/vocabulary.mjs', type: 'module' });
        const hints = page.locator('[data-story-pronunciation]');
        const visibleHints = page.locator('[data-story-pronunciation]:visible');
        assert.equal(await hints.count(), 8);
        assert.equal(await visibleHints.count(), 0);
        const translation = page.locator('.spread-text details').first();
        assert.equal(await translation.evaluate(node => node.open), false);
        await translation.locator('summary').click();
        const translatedText = await translation.innerText();
        const toggle = page.locator('[data-show-story-pronunciation]');
        await toggle.press('Space');
        assert.equal(await visibleHints.count(), 8);
        assert.equal(await hints.first().textContent(), `${label}: Ik lees ’s A-vonds.`);
        assert.equal(await page.locator(':focus').getAttribute('type'), 'checkbox');
        await toggle.press('Space');
        assert.equal(await visibleHints.count(), 0);
        assert.equal(await page.locator(':focus').getAttribute('type'), 'checkbox');
        assert.equal(await translation.evaluate(node => node.open), true);
        assert.equal(await translation.innerText(), translatedText);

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
          const wordHint = dialog.locator('#word-dialog-pronunciation');
          assert.equal(await wordHint.isVisible(), true);
          assert.equal(await wordHint.locator('[lang="nl"]').textContent(), surface === 'huizen' ? 'HUI-zen' : 'BANK');
          if (surface === 'huizen') {
            assert.match(await wordHint.textContent(), local ? /Repita o ui de huis/ : /Keep the ui from huis/);
            assert.equal(await dialog.locator('li .pronunciation-hint').first().textContent(), `${label}: Ik zie DRIE HUI-zen.`);
          }
          records.push({ key, lemma: await word.getAttribute('data-word'), phrases: await phrases.allTextContents(),
            hints: await dialog.locator('li .pronunciation-hint [lang="nl"]').allTextContents() });
        }
        snapshots.push(records);
      }
      assert.deepEqual(snapshots[0], snapshots[1]);
      assert.notDeepEqual(snapshots[0][1].phrases, snapshots[0][2].phrases);
      console.log('Chromium: EN and pt-BR lesson, recall, story toggle and sense-specific popup hints verified.');
    } finally {
      await browser.close();
    }
  } finally {
    server.close();
  }
}

check().catch(error => { console.error(error); process.exitCode = 1; });
