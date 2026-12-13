const assert = require('node:assert/strict');
const { readFile } = require('node:fs/promises');
const { createServer } = require('node:http');
const { extname, resolve, sep } = require('node:path');
const { chromium, devices } = require(process.env.PLAYWRIGHT || 'playwright');

const output = resolve(process.argv[2]);
const prefix = '/frank-dutch/';
const lesson = 'lessons/everyday/first-words/';
const scene = 'stories/scene-fixture/';
const types = { '.mjs': 'text/javascript', '.html': 'text/html', '.css': 'text/css', '.json': 'application/json' };
const legacyWords = '[{"word":"집","meanings":["home"]}]';

async function run() {
  const server = createServer(async (req, res) => {
    const path = new URL(req.url, 'http://localhost').pathname;
    if (!path.startsWith(prefix)) return res.writeHead(404).end();
    const file = resolve(output, path.slice(prefix.length), path.endsWith('/') ? 'index.html' : '');
    if (!file.startsWith(output + sep)) return res.writeHead(404).end();
    try {
      const bytes = await readFile(file);
      res.writeHead(200, { 'Content-Type': types[extname(file)] || 'application/octet-stream' }).end(bytes);
    } catch { res.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const origin = `http://127.0.0.1:${server.address().port}`;
  const url = origin + prefix;
  try {
    const browser = await chromium.launch();
    try {
      const context = await browser.newContext();
      await context.route('**/*', route => route.request().url().startsWith(url) ? route.continue() : route.abort());
      // FD-10 owns the Dutch home. Exercise the shipped featured script with two test cards.
      await context.route(url, async route => {
        const response = await route.fetch();
        const html = await response.text();
        const cards = '<div data-home-story data-study-language="nl"></div>' +
          '<template data-home-story-choice="first">First story</template>' +
          '<template data-home-story-choice="second">Second story</template>';
        await route.fulfill({ response, body: html.replace('</main>', cards + '</main>') });
      });
      await context.addInitScript(() => {
        Math.random = () => 0;
        window.legacyAccesses = [];
        for (const name of ['getItem', 'setItem', 'removeItem']) {
          const original = Storage.prototype[name];
          Storage.prototype[name] = function (key, ...args) {
            if (key.startsWith('frank-korean.')) window.legacyAccesses.push([name, key]);
            return original.call(this, key, ...args);
          };
        }
      });
      const en = await context.newPage();
      await en.goto(url + 'vocabulary/');
      await en.evaluate(legacy => {
        localStorage['frank-korean.words.v1'] = legacy;
        sessionStorage['frank-korean.featured-story'] = 'first';
      }, legacyWords);
      await en.reload();
      assert.match(await en.locator('[data-empty]:visible').textContent(), /Tap a Dutch word/);
      assert.deepEqual(await en.evaluate(() => legacyAccesses), []);
      await en.goto(url);
      const feature = en.locator('[data-home-story]');
      assert.equal(await feature.textContent(), 'First story');
      assert.deepEqual(await en.evaluate(() => legacyAccesses), []);
      await en.reload();
      assert.equal(await feature.textContent(), 'Second story');
      assert.deepEqual(await en.evaluate(() => ({
        old: sessionStorage['frank-korean.featured-story'], current: sessionStorage['frank-dutch.featured-story'],
      })), { old: 'first', current: 'second' });

      const br = await context.newPage();
      await br.goto(url + 'pt-br/vocabulary/');
      assert.match(await br.locator('[data-empty]:visible').textContent(), /palavra em holandês/);
      await en.goto(url + lesson);
      const plural = en.getByRole('button', { name: 'huizen', exact: true }).first();
      await plural.click();
      await en.getByRole('button', { name: 'Save word', exact: true }).click();
      assert.equal(await en.locator('dialog[open]').getByRole('status').filter({ hasText: 'Added to My words.' }).textContent(), 'Added to My words.');
      await en.keyboard.press('Escape');
      const singular = en.getByRole('button', { name: 'huis, saved word', exact: true }).first();
      await singular.click();
      assert.equal(await en.getByRole('button', { name: 'Saved', exact: true }).isDisabled(), true);
      await en.reload();
      await en.getByRole('button', { name: 'huizen, saved word', exact: true }).first().waitFor();
      assert.equal(await en.locator('button[data-word="huis"]:not(.is-saved)').count(), 0);
      assert.deepEqual(await en.evaluate(() => JSON.parse(localStorage['frank-dutch.words.v1'])), [{ word: 'huis', meanings: ['house'] }]);

      const book = br.locator('[data-notebook]');
      const row = word => book.locator('li').filter({ has: br.getByRole('heading', { name: word, exact: true }) });
      const house = row('huis');
      await house.waitFor();
      const glossary = house.getByText('casa', { exact: true });
      assert.equal(await glossary.isVisible(), false);
      const filter = book.getByRole('searchbox', { name: 'Buscar uma palavra salva' });
      await filter.fill('CASA');
      await book.getByRole('status').filter({ hasText: 'Resultados: 1' }).waitFor();
      await house.locator('summary').press('Enter');
      assert.equal(await glossary.isVisible(), true);
      await filter.fill('house');
      assert.equal(await book.getByRole('status').filter({ hasText: 'Nenhuma palavra encontrada.' }).isVisible(), true);
      await filter.fill('');
      await br.locator('.language-switch').click();
      assert.equal(br.url(), url + 'vocabulary/');
      await book.getByRole('searchbox').fill('HOUSE');
      assert.equal(await book.getByRole('status').filter({ hasText: 'Results: 1' }).isVisible(), true);

      await br.goto(url + 'pt-br/' + scene);
      const bench = br.locator('button[data-word="bank"][data-gloss-key="bench"]');
      const bank = br.locator('button[data-word="bank"][data-gloss-key="bank"]');
      await bench.click();
      await br.getByRole('button', { name: 'Salvar palavra', exact: true }).click();
      await br.keyboard.press('Escape');
      assert.equal(await bench.getAttribute('aria-label'), 'bank, palavra salva');
      assert.equal(await bank.getAttribute('aria-label'), 'bank');
      await bank.click();
      await br.getByRole('button', { name: 'Salvar este significado' }).click();
      await br.keyboard.press('Escape');
      await br.locator('button[data-word="één"]').click();
      await br.getByRole('button', { name: 'Salvar palavra', exact: true }).click();
      assert.deepEqual(await br.evaluate(() => JSON.parse(localStorage['frank-dutch.words.v1'])), [
        { word: 'huis', meanings: ['house'] }, { word: 'bank', meanings: ['bench', 'bank'] }, { word: 'één', meanings: ['one'] },
      ]);
      await br.goto(url + 'pt-br/vocabulary/');
      await row('bank').waitFor();
      assert.deepEqual(await book.locator('li h2').allTextContents(), ['bank', 'één', 'huis']);
      await filter.fill('EEN');
      assert.deepEqual(await book.locator('li h2').allTextContents(), ['één']);
      await row('één').getByRole('button', { name: 'Remover één' }).press('Enter');
      assert.equal(await filter.evaluate(node => node === document.activeElement), true);
      assert.equal(await book.getByRole('status').filter({ hasText: 'één foi removida.' }).isVisible(), true);
      await filter.fill('');
      const removeHouse = house.getByRole('button', { name: 'Remover huis' });
      await row('bank').getByRole('button', { name: 'Remover bank' }).press('Enter');
      assert.equal(await removeHouse.evaluate(node => node === document.activeElement), true);
      await br.keyboard.press('Enter');
      assert.equal(await book.locator('[data-empty]').evaluate(node => node === document.activeElement), true);
      await en.getByRole('button', { name: 'huizen', exact: true }).first().waitFor();
      assert.deepEqual(await en.evaluate(() => ({ legacy: localStorage['frank-korean.words.v1'], current: JSON.parse(localStorage['frank-dutch.words.v1']) })),
        { legacy: legacyWords, current: [] });
      assert.deepEqual(await br.evaluate(() => legacyAccesses), []);
      await br.reload();
      assert.equal(await book.locator('[data-empty]').isVisible(), true);

      const blocked = await browser.newPage(devices['Pixel 7']);
      await blocked.route('**/*', route => route.request().url().startsWith(url) ? route.continue() : route.abort());
      await blocked.addInitScript(() => {
        Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('blocked', 'SecurityError'); } });
      });
      await blocked.goto(url + 'pt-br/' + lesson);
      await blocked.getByRole('button', { name: 'huizen', exact: true }).first().tap();
      await blocked.getByRole('button', { name: 'Salvar palavra', exact: true }).tap();
      await blocked.getByRole('status').filter({ hasText: 'A mudança vale só nesta página. O navegador não conseguiu salvá-la.' }).waitFor();
      await blocked.getByRole('button', { name: 'Fechar palavra' }).tap();
      await blocked.getByRole('button', { name: 'huis, palavra salva', exact: true }).first().waitFor();
      await blocked.reload();
      await blocked.getByRole('button', { name: 'huis', exact: true }).first().waitFor();
      await blocked.goto(url + 'pt-br/vocabulary/');
      await blocked.getByRole('status').filter({ hasText: 'Não foi possível carregar as palavras salvas.' }).waitFor();
      assert.equal(await blocked.locator('[data-empty]').isVisible(), true);
      console.log('Chromium: bilingual notebook, two-tab sync, keyboard focus, legacy isolation and blocked storage verified.');
    } finally {
      await browser.close();
    }
  } finally {
    server.close();
  }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
