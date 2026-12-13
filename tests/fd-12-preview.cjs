const assert = require('node:assert/strict');
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright');

async function run() {
  const base = process.argv[2];
  const browser = await chromium.launch();
  try {
    for (const locale of ['', 'pt-br/']) {
      const page = await browser.newPage({ viewport: { width: 320, height: 760 } });
      const errors = [];
      try {
        const local = Boolean(locale);
        const lesson = path => `${base}${locale}lessons/${path}/`;
        page.on('pageerror', error => errors.push(error.message));
        await page.addInitScript(() => {
          const { start } = AudioBufferSourceNode.prototype;
          window.played = 0;
          AudioBufferSourceNode.prototype.start = function (...args) {
            start.apply(this, args);
            if (this.context.state === 'running' && this.buffer.duration > 0) window.played++;
          };
        });
        const next = async path => {
          await page.locator('.series-nav .next-page').press('Enter');
          await page.waitForURL(lesson(path));
          await page.evaluate(() => document.fonts.ready);
          assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), page.url());
          assert.equal(await page.locator('[lang="ko"]').count(), 0);
        };
        const play = async control => {
          const played = await page.evaluate(() => window.played);
          await control.press('Enter');
          try {
            await page.waitForFunction(count => window.played === count + 1, played, { timeout: 10000 });
          } catch (error) {
            throw new Error(`Playback failed: ${page.url()} ${await control.getAttribute('data-say')} (${await page.getByRole('status').allTextContents()})`, { cause: error });
          }
        };
        const speak = key => page.locator(`button[data-say="${key}"]`);
        const recall = async (answer, hint) => {
          const card = page.locator('details.recall').filter({ has: speak(answer) });
          const spoken = card.locator('.recall-answer');
          assert.equal(await spoken.isVisible(), false);
          await card.locator('summary').press('Enter');
          assert.equal(await spoken.textContent(), answer);
          await card.getByText(hint, { exact: true }).waitFor();
          await play(card.locator('button[data-say]'));
        };

        await page.goto(lesson('pronunciation/sounds'));
        await next('pronunciation/sounds-in-words');
        await page.getByRole('heading', { name: local ? 'Sons nas palavras' : 'Sounds in words' }).waitFor();
        for (const word of ['vis', 'vies', 'boek', 'buik', 'hond', 'honden']) await play(speak(word));
        await recall('Tafel. Banaan.', 'TA-fel. ba-NAAN.');
        await next('everyday/first-words');
        await next('everyday/greetings');
        await page.locator('.example').getByText('Hoe GAAT het met je?', { exact: true }).waitFor();
        await play(page.locator('.example').getByRole('button').and(speak('Hoe gaat het met je?')));
        await recall('Hoe gaat het met u?', 'Hoe GAAT het met u?');
        await next('everyday/numbers-and-orders');
        const numbers = await page.locator('table button[data-say]').evaluateAll(buttons => buttons.map(b => b.dataset.say));
        assert.deepEqual(numbers, ['één', 'twee', 'drie', 'vier', 'vijf', 'zes', 'zeven', 'acht', 'negen', 'tien']);
        await play(speak('één'));
        await recall('Zes, zeven, acht, negen, tien.', 'ZES, ZE-ven, ACHT, NE-gen, TIEN.');
        await recall('Twee koffie, alstublieft.', 'TWEE KOF-fie, als-tu-BLIEFT.');

        const plural = page.getByRole('button', { name: 'kopjes', exact: true });
        assert.equal(await plural.getAttribute('data-gloss-key'), 'cup');
        await plural.press('Enter');
        const popup = page.getByRole('dialog');
        await popup.getByRole('heading', { name: 'kopjes', exact: true }).waitFor();
        await popup.getByText('KOP-jes', { exact: true }).waitFor();
        await popup.getByText(local ? 'xícara' : 'cup', { exact: true }).waitFor();
        const examples = local ?
          ['Duas xícaras de chá, por favor.', 'A xícara está vazia.', 'Pode me trazer uma xícara de chá?'] :
          ['Two cups of tea, please.', 'The cup is empty.', 'May I have a cup of tea?'];
        await popup.getByText(examples.at(-1), { exact: true }).waitFor();
        assert.deepEqual(await popup.locator('.word-example-translation').allTextContents(), examples);
        await play(popup.getByRole('button', { name: local ? 'Ouvir' : 'Listen', exact: true }));
        await play(popup.getByRole('button', { name: local ? 'Ouvir exemplo 1' : 'Listen to example 1' }));
        assert.deepEqual(errors, []);
      } finally {
        await page.close();
      }
    }
  } finally {
    await browser.close();
  }
  console.log('Chromium at 320 CSS px: EN/pt-BR lesson order, audible contrasts, spoken recall, counting, plural popup and phrase playback passed.');
}

run().catch(error => { console.error(error); process.exitCode = 1; });
