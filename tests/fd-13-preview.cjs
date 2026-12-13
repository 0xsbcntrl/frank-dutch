const assert = require('node:assert/strict');
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright');

const base = process.argv[2];
const cases = [
  {
    path: 'home', title: ['At home', 'Em casa'],
    phrases: [
      ['Waar zijn mijn sleutels?', 'Where are my keys?', 'Onde estão minhas chaves?', 'WAAR zijn mijn SLEU-tels?'],
      ['Ze liggen op tafel.', 'They’re on the table.', 'Estão em cima da mesa.', 'Ze LIG-gen op TA-fel.'],
      ['Doe je de voordeur dicht?', 'Could you close the front door?', 'Você pode fechar a porta da frente?', 'Doe je de VOOR-deur DICHT?'],
    ],
  },
  {
    path: 'neighborhood', title: ['In the neighborhood', 'No bairro'],
    phrases: [
      ['Pardon, waar is de supermarkt?', 'Excuse me, where’s the supermarket?', 'Com licença, onde fica o supermercado?', 'par-DON, WAAR is de SU-per-markt?'],
      ['Die is om de hoek.', 'It’s around the corner.', 'Fica logo ali, depois da esquina.', 'Die is om de HOEK.'],
      ['Ik woon op de hoek.', 'I live on the corner.', 'Moro na esquina.', 'Ik WOON op de HOEK.'],
    ],
  },
];

async function run() {
  const browser = await chromium.launch();
  try {
    for (const [locale, local] of [['', false], ['pt-br/', true]]) {
      const page = await browser.newPage({ viewport: { width: 320, height: 760 } });
      const errors = [];
      try {
        page.on('pageerror', error => errors.push(error.message));
        await page.addInitScript(() => {
          const { start } = AudioBufferSourceNode.prototype;
          window.played = 0;
          AudioBufferSourceNode.prototype.start = function (...args) {
            start.apply(this, args);
            if (this.context.state === 'running' && this.buffer.duration > 0) window.played++;
          };
        });
        const lesson = path => `${base}${locale}lessons/${path}/`;
        const play = async control => {
          const before = await page.evaluate(() => window.played);
          await control.press('Enter');
          await page.waitForFunction(count => window.played === count + 1, before, { timeout: 10000 });
        };

        await page.goto(lesson('everyday/numbers-and-orders'));
        for (const { path, title, phrases } of cases) {
          await page.locator('.series-nav a.next-page').press('Enter');
          await page.waitForURL(lesson(`places/${path}`));
          await page.getByRole('heading', { name: title[Number(local)], exact: true }).waitFor();
          await page.evaluate(() => document.fonts.ready);
          assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), page.url());
          for (const [text, en, pt, hint] of phrases) {
            const say = `button[data-say="${text}"]`;
            const example = page.locator('.example').filter({ has: page.locator(say) });
            await example.getByText(local ? pt : en, { exact: true }).waitFor();
            await example.getByText(hint, { exact: true }).waitFor();
            await play(example.locator(say));

            const card = page.locator('details.recall').filter({ has: page.locator(say) });
            const answer = card.locator('.recall-answer');
            assert.equal(await answer.isVisible(), false);
            await card.locator('summary').press('Enter');
            assert.equal(await answer.textContent(), text);
            await card.getByText(hint, { exact: true }).waitFor();
            await play(card.locator(say));
          }

          if (path === 'home') {
            const plural = page.getByRole('button', { name: 'sleutels', exact: true });
            assert.equal(await plural.getAttribute('data-word'), 'sleutel');
            assert.equal(await plural.getAttribute('data-gloss-key'), 'key');
            await plural.press('Enter');
            const popup = page.getByRole('dialog');
            await popup.getByRole('heading', { name: 'sleutels', exact: true }).waitFor();
            await popup.getByText('SLEU-tels', { exact: true }).waitFor();
            await popup.getByText(local ? 'chave' : 'key', { exact: true }).waitFor();
            const examples = local ? ['Onde estão minhas chaves?', 'A chave está em cima da mesa.'] :
              ['Where are my keys?', 'The key is on the table.'];
            await popup.getByText(examples.at(-1), { exact: true }).waitFor();
            assert.deepEqual(await popup.locator('.word-example-translation').allTextContents(), examples);
            await play(popup.getByRole('button', { name: local ? 'Ouvir' : 'Listen', exact: true }));
            await play(popup.getByRole('button', { name: local ? 'Ouvir exemplo 1' : 'Listen to example 1' }));
            await page.keyboard.press('Escape');
            assert.equal(await popup.isVisible(), false);
            assert.ok(await plural.evaluate(el => document.activeElement === el));
          }
        }
        await page.locator('a.language-switch').press('Enter');
        await page.waitForURL(`${base}${local ? '' : 'pt-br/'}lessons/places/neighborhood/`);
        assert.deepEqual(errors, []);
      } finally {
        await page.close();
      }
    }
  } finally {
    await browser.close();
  }
  console.log('Chromium at 320 CSS px: EN/pt-BR cross-group links, home and neighborhood dialogue and recall playback, plural popup and locale switch passed.');
}

run().catch(error => { console.error(error); process.exitCode = 1; });
