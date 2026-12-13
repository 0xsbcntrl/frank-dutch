const assert = require('node:assert/strict');
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright');
const { clips } = require('../fixtures/fd-14/audio/manifest.json');

const base = process.argv[2];
const phrases = [
  ['Pardon, van welk spoor vertrekt de trein naar Utrecht Centraal?',
    'Excuse me, which platform does the train to Utrecht Centraal leave from?',
    'Com licença, de qual plataforma sai o trem para Utrecht Centraal?',
    'par-DON, van welk SPOOR ver-TREKT de TREIN naar U-trecht Cen-TRAAL?'],
  ['Spoor drie.', 'Platform three.', 'Plataforma três.', 'Spoor DRIE.'],
  ['De trein vertrekt van spoor drie.', 'The train leaves from platform three.',
    'O trem sai da plataforma três.', 'De TREIN ver-TREKT van spoor DRIE.'],
];

async function run() {
  const browser = await chromium.launch();
  try {
    for (const pt of [false, true]) {
      const page = await browser.newPage({ viewport: { width: 320, height: 760 } });
      try {
        await page.addInitScript(() => {
          const hashes = new WeakMap();
          const { decodeAudioData } = BaseAudioContext.prototype;
          const { start } = AudioBufferSourceNode.prototype;
          window.played = [];
          BaseAudioContext.prototype.decodeAudioData = async function (bytes) {
            const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
            const buffer = await decodeAudioData.call(this, bytes);
            hashes.set(buffer, Array.from(digest, b => b.toString(16).padStart(2, '0')).join(''));
            return buffer;
          };
          AudioBufferSourceNode.prototype.start = function (...args) {
            start.apply(this, args);
            if (this.context.state === 'running') window.played.push(hashes.get(this.buffer));
          };
        });
        const lesson = path => `${base}${pt ? 'pt-br/' : ''}lessons/${path}/`;
        const play = async (control, text) => {
          const before = await page.evaluate(() => window.played.length);
          await control.press('Enter');
          await page.waitForFunction(count => window.played.length > count, before);
          assert.equal(await page.evaluate(() => window.played.at(-1)), clips[text].sha256, text);
        };
        const trainPath = 'travel/train-platform';
        await page.goto(lesson('places/neighborhood'));
        await page.locator('.series-nav a.next-page').press('Enter');
        await page.waitForURL(lesson(trainPath));
        await page.getByRole('heading', { name: pt ? 'Encontre a plataforma do seu trem' : 'Find your train platform', exact: true }).waitFor();
        await page.getByText('Spoor 3', { exact: true }).waitFor();
        await page.evaluate(() => document.fonts.ready);
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));

        for (const [i, [text, en, br, hint]] of phrases.entries()) {
          const say = `button[data-say="${text}"]`;
          const example = page.locator('.example').filter({ has: page.locator(say) });
          await example.getByText(pt ? br : en, { exact: true }).waitFor();
          await example.getByText(hint, { exact: true }).waitFor();
          await play(example.locator(say), text);

          if (i < 2) {
            const card = page.locator('details.recall').filter({ has: page.locator(say) });
            assert.equal(await card.locator('.recall-answer').isVisible(), false);
            await card.locator('summary').press('Enter');
            assert.equal(await card.locator('.recall-answer').textContent(), text);
            await card.getByText(hint, { exact: true }).waitFor();
            await play(card.locator(say), text);
          }
        }

        const word = page.getByRole('button', { name: 'Spoor', exact: true });
        assert.equal(await word.getAttribute('data-word'), 'spoor');
        assert.equal(await word.getAttribute('data-gloss-key'), 'platform');
        await word.press('Enter');
        const popup = page.getByRole('dialog');
        await popup.getByRole('heading', { name: 'Spoor', exact: true }).waitFor();
        await popup.getByText(pt ? 'plataforma' : 'platform', { exact: true }).waitFor();
        await popup.getByText('SPOOR', { exact: true }).waitFor();
        await play(popup.getByRole('button', { name: pt ? 'Ouvir' : 'Listen', exact: true }), 'Spoor');
        for (const [i, [text, en, br, hint]] of phrases.slice(1).entries()) {
          await popup.getByText(pt ? br : en, { exact: true }).waitFor();
          await popup.getByText(hint, { exact: true }).waitFor();
          await play(popup.getByRole('button', { name: pt ? `Ouvir exemplo ${i + 1}` : `Listen to example ${i + 1}` }), text);
        }
        await page.keyboard.press('Escape');
        assert.ok(await word.evaluate(el => document.activeElement === el));
        await page.locator('a.language-switch').press('Enter');
        await page.waitForURL(`${base}${pt ? '' : 'pt-br/'}lessons/${trainPath}/`);
      } finally {
        await page.close();
      }
    }
  } finally {
    await browser.close();
  }
  console.log('Chromium at 320 CSS px: EN/pt-BR train dialogue, recall and popup play the reviewed MP3 slices.');
}

run().catch(error => { console.error(error); process.exitCode = 1; });
