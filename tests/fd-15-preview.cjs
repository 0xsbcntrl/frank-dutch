const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { chromium, devices } = require(process.env.PLAYWRIGHT || 'playwright');

const base = process.argv[2];
const stories = {
  'brabo-en-antigoon': {
    lemma: 'reus', form: 'reus', definitions: ['giant', 'gigante'],
    source: 'https://visit.antwerpen.be/en/grote-markt',
    embed: 'https://en.wikipedia.org/wiki/Brabo_Fountain', credit: ['Wikipedia', 'Wikipédia'],
    prerequisite: 'everyday/numbers-and-orders',
  },
  'vrouwtje-van-stavoren': {
    lemma: 'schip', form: 'schip', definitions: ['ship', 'navio'],
    source: 'https://www.friesmuseum.nl/collectie/objecten-verhalen/de-frouwe-van-starum',
    embed: 'https://nl.wikisource.org/wiki/Echt_verhaal_van_het_Vrouwtje_van_Stavoren', credit: ['Wikisource', 'Wikisource'],
    prerequisite: 'travel/train-platform',
  },
};

async function run() {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ ...devices['Pixel 7'], viewport: { width: 320, height: 720 } });
    page.setDefaultTimeout(10000);
    const selected = process.argv[3] ? [process.argv[3]] : Object.keys(stories);
    await page.route('**/*', route => {
      const url = route.request().url();
      if (url.startsWith(base)) return route.continue();
      if (Object.values(stories).some(story => story.source === url)) {
        return route.fulfill({ contentType: 'text/html', body: '<h1>Original source</h1>' });
      }
      if (process.env.FD15_LIVE_EMBED && /\.(wikipedia|wikisource)\.org$/.test(new URL(url).hostname)) return route.continue();
      return route.abort();
    });
    await page.addInitScript(() => {
      const { start } = AudioBufferSourceNode.prototype;
      window.played = [];
      AudioBufferSourceNode.prototype.start = function (...args) {
        start.apply(this, args);
        played.push(this.buffer.duration);
      };
      Object.defineProperty(window, 'speechSynthesis', { get() { throw new Error('Expected recorded audio'); } });
    });
    for (const slug of selected) {
      const story = stories[slug];
      const snapshots = [];
      for (const [i, locale] of ['', 'pt-br/'].entries()) {
        await page.goto(base + locale + 'stories/');
        await page.locator(`a.story-card[href$="/${slug}/"]`).click();
        assert.equal(page.url(), base + locale + `stories/${slug}/`);
        const lesson = page.locator(`main a[href$="/lessons/${story.prerequisite}/"]`);
        assert.equal(await lesson.getAttribute('href'), new URL(`${locale}lessons/${story.prerequisite}/`, base).pathname);
        await page.locator('.spread-art img').evaluateAll(async images => {
          for (const image of images) { image.loading = 'eager'; await image.decode(); }
        });
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 320);
        const translations = page.locator('.spread details');
        assert.deepEqual(await translations.evaluateAll(details => details.map(node => node.open)), [false, false]);
        await translations.first().locator('summary').press('Enter');
        assert.equal(await translations.first().evaluate(node => node.open), true);
        const toggle = page.locator('[data-show-story-pronunciation]');
        await toggle.waitFor();
        await toggle.press('Space');
        const visibleHints = page.locator('[data-story-pronunciation]:visible [lang=nl]');
        await visibleHints.first().waitFor();
        const hints = await visibleHints.allTextContents();
        assert.equal(hints.length, await page.locator('.spread .study-line').count());

        const popup = page.locator('.word-dialog');
        await page.locator(`button[data-word="${story.lemma}"]`).first().press('Enter');
        assert.equal(await popup.locator('h2').textContent(), story.form);
        assert.equal(await popup.locator('#word-dialog-definition').textContent(), story.definitions[i]);
        await popup.getByRole('button', { name: i ? 'Ouvir exemplo 1' : 'Listen to example 1' }).click();
        await page.waitForFunction(() => played.some(seconds => seconds > 1));
        await page.keyboard.press('Escape');
        await popup.waitFor({ state: 'hidden' });

        const players = page.locator('audio[data-passage-audio]');
        assert.equal(await players.count(), 2);
        const recordings = [];
        for (const n of [0, 1]) {
          const player = players.nth(n);
          const src = await player.getAttribute('src');
          assert.match(src, /^\/frank-dutch\/audio\/passages\/[a-f0-9]{20}\.mp3$/);
          const response = page.waitForResponse(r => r.url() === new URL(src, base).href);
          await player.evaluate(audio => audio.play());
          const bytes = await (await response).body();
          await page.waitForFunction(n => document.querySelectorAll('audio[data-passage-audio]')[n].ended, n, { timeout: 25000 });
          const duration = await player.evaluate(audio => audio.duration);
          assert.ok(duration > 4);
          recordings.push({ src, duration, hash: createHash('sha256').update(bytes).digest('hex') });
        }
        const link = page.locator('#behind-the-story a[aria-haspopup=dialog]');
        const dialog = page.locator('#reference-dialog');
        await link.press('Enter');
        await dialog.waitFor();
        assert.equal(await dialog.locator('iframe').getAttribute('src'), story.embed);
        assert.match(await dialog.locator('#reference-embed-publisher').innerText(), new RegExp(story.credit[i]));
        assert.match(await dialog.locator('#reference-embed-note').innerText(), i ? /Se a prévia não carregar/ : /If the preview does not load/);
        if (process.env.FD15_LIVE_EMBED && !i) {
          await dialog.frameLocator('iframe').locator('#firstHeading').waitFor({ timeout: 20000 });
        }
        await page.keyboard.press('Escape');
        await dialog.waitFor({ state: 'hidden' });
        await page.waitForFunction(() => !document.querySelector('#reference-frame').hasAttribute('src'));
        assert.equal(await link.evaluate(node => node === document.activeElement), true);
        await link.press('Enter');
        const original = dialog.locator('#reference-source');
        assert.equal(await original.getAttribute('href'), story.source);
        await original.press('Enter');
        await page.waitForURL(story.source);
        assert.equal(page.context().pages().length, 1);
        snapshots.push({ hints, recordings });
      }
      assert.deepEqual(snapshots[0], snapshots[1]);
      console.log(`${slug}: EN/pt-BR hints, full playback (${snapshots[0].recordings.map(r => r.duration.toFixed(3)).join(' s / ')} s), popup, and reference fallback verified.`);
    }
  } finally { await browser.close(); }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
