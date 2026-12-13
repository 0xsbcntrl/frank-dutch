const assert = require('node:assert/strict');
const { readFile } = require('node:fs/promises');
const { createServer } = require('node:http');
const { extname, resolve, sep } = require('node:path');
const { chromium, devices } = require(process.env.PLAYWRIGHT || 'playwright');

const output = resolve(process.argv[2]);
const prefix = '/frank-dutch/';
const candidate = process.argv.includes('--candidate');
const pronunciation = 'lessons/pronunciation/';
const sounds = pronunciation + 'sounds/';
const words = 'lessons/everyday/first-words/';
const story = 'stories/drie-biggetjes/';
const types = { '.mjs': 'text/javascript', '.js': 'text/javascript', '.html': 'text/html', '.css': 'text/css',
  '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.json': 'application/json' };

async function run() {
  const server = createServer(async (req, res) => {
    const path = new URL(req.url, 'http://localhost').pathname;
    if (!path.startsWith(prefix)) return res.writeHead(404).end();
    const relative = path.slice(prefix.length);
    const file = resolve(output, relative, ...(path.endsWith('/') ? ['index.html'] : []));
    if (!file.startsWith(output + sep)) return res.writeHead(404).end();
    try {
      const bytes = await readFile(file);
      res.writeHead(200, { 'Content-Type': types[extname(file)] || 'application/octet-stream' }).end(bytes);
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
      const fallback = relative.startsWith('pt-br/') ? 'pt-br/404.html' : '404.html';
      res.writeHead(404, { 'Content-Type': 'text/html' }).end(await readFile(resolve(output, fallback)));
    }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const url = `http://127.0.0.1:${server.address().port}${prefix}`;
  const browser = await chromium.launch();
  const isolate = context => context.route('**/*', route => route.request().url().startsWith(url) ? route.continue() : route.abort());
  try {
    const offline = await browser.newContext({ javaScriptEnabled: false });
    await isolate(offline);
    const page = await offline.newPage();
    for (const local of [false, true]) {
      const locale = local ? 'pt-br/' : '';
      const home = url + locale;
      const title = local ? 'Os três porquinhos' : 'The Three Little Pigs';
      await page.goto(home);
      assert.equal(await page.title(), 'Frank Dutch');
      assert.match(await page.locator('meta[name=description]').getAttribute('content'), local ? /holandês/ : /Dutch/);
      assert.equal(await page.locator('meta[name=robots]').getAttribute('content'),
        candidate ? 'index, follow' : 'noindex, nofollow');
      assert.equal(await page.locator('link[rel=icon]').getAttribute('href'), prefix + 'dutch-mark.svg');
      assert.equal((await page.request.get(url + 'dutch-mark.svg')).status(), 200);
      const hero = page.locator('.hero-picture img');
      assert.match(await hero.getAttribute('alt'), local ? /canal holandês.*moinho/ : /Dutch canal.*windmill/);
      await hero.evaluate(image => image.decode());
      const paths = [pronunciation, words, 'stories/', 'vocabulary/'];
      assert.deepEqual(await page.locator('.path-links a').evaluateAll(links => links.map(a => a.href)), paths.map(path => home + path));
      assert.equal(await page.locator('a[href*=hangul], [lang=ko]').count(), 0);
      const browse = page.locator('.browse-menu');
      await browse.locator('summary').press('Enter');
      assert.equal(await browse.locator('summary').evaluate(node => getComputedStyle(node).outlineStyle), 'solid');
      for (const path of paths) assert.equal(await browse.locator(`a[href="${prefix + locale + path}"]`).isVisible(), true);
      await browse.locator('summary').press('Enter');
      const card = page.locator('.home-story');
      assert.equal(await card.getByRole('heading', { name: title }).isVisible(), true);
      assert.match(await card.locator('img').getAttribute('alt'), local ? /palha.*galhos.*pedra/ : /straw.*sticks.*stone/);
      await card.getByRole('link').click();
      assert.equal(page.url(), home + story);
      await page.goto(home);
      await page.locator('.path-links a').first().click();
      assert.equal(page.url(), home + pronunciation);
      await page.getByRole('main').getByRole('link', { name: local ? /Primeiros sons/ : /First sounds/ }).click();
      assert.equal(page.url(), home + sounds);
      await page.locator('.series-nav a').click();
      assert.equal(page.url(), home + words);
      await page.locator('.series-nav a').click();
      assert.equal(page.url(), home + sounds);
      await page.locator('.site-footer a').last().click();
      assert.equal(page.url(), home + sounds);
      await page.goto(home + 'stories/');
      assert.deepEqual(await page.locator('.story-group h2').allTextContents(), [local ? 'Primeiras histórias' : 'First stories']);
      assert.deepEqual(await page.locator('.story-card h3').allTextContents(), [title]);
      assert.equal((await page.goto(home + 'not-a-page/')).status(), 404);
      await page.getByRole('main').getByRole('link').click();
      assert.equal(page.url(), home);
    }
    await offline.close();

    const mobile = await browser.newContext({ ...devices['Pixel 7'], viewport: { width: 320, height: 760 } });
    await isolate(mobile);
    const phone = await mobile.newPage();
    const fits = async page => {
      await page.evaluate(() => document.fonts.ready);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, page.url());
    };
    for (const locale of ['', 'pt-br/']) {
      await phone.goto(url + locale);
      await fits(phone);
      const browse = phone.locator('.browse-menu > summary');
      assert.ok((await browse.boundingBox()).height >= 44);
      await browse.tap();
      await fits(phone);
      await browse.tap();
      await phone.locator('.hero .action').tap();
      await phone.waitForURL(url + locale + sounds, { timeout: 5000 });
      const audio = phone.waitForResponse(response => response.url().endsWith('.bin') && response.ok());
      const play = phone.locator('button[data-say=maan]');
      await play.tap();
      assert.ok((await (await audio).body()).length > 1000);
      await phone.locator('.series-nav a').tap();
      await phone.waitForURL(url + locale + words, { timeout: 5000 });
      const recall = phone.locator('.recall').filter({ has: phone.locator('button[data-say="Eén huis blijft staan."]') });
      await recall.locator('summary').tap();
      assert.equal(await recall.getByText('Eén huis blijft staan.', { exact: true }).isVisible(), true);
      await fits(phone);
    }
    await phone.goto(url + story);
    await fits(phone);
    await phone.getByRole('button', { name: 'huizen', exact: true }).first().tap();
    await phone.getByRole('button', { name: 'Save word', exact: true }).tap();
    await phone.getByRole('button', { name: 'Close word', exact: true }).tap();
    await phone.locator('.language-switch').tap();
    await phone.waitForURL(url + 'pt-br/' + story, { timeout: 5000 });
    await phone.getByRole('link', { name: 'Minhas palavras', exact: true }).first().tap();
    await phone.waitForURL(url + 'pt-br/vocabulary/', { timeout: 5000 });
    assert.deepEqual(await phone.locator('[data-notebook] li h2').allTextContents(), ['huis']);

    // At 200% zoom a 1280 px desktop has the layout width of 640 CSS px.
    const zoom = await browser.newContext({ viewport: { width: 640, height: 800 }, deviceScaleFactor: 2 });
    await isolate(zoom);
    const reflow = await zoom.newPage();
    for (const path of ['pt-br/', 'pt-br/' + story, 'pt-br/' + words]) {
      await reflow.goto(url + path);
      await fits(reflow);
    }
    await reflow.locator('.reading').evaluate(reading => {
      const sample = document.createElement('p');
      sample.lang = 'nl';
      sample.className = 'study-line';
      sample.textContent = 'langetermijngeheugentraining';
      reading.append(sample);
    });
    await fits(reflow);
    if (process.env.FD10_SCREENSHOTS) {
      const desktop = await browser.newContext({ viewport: { width: 1280, height: 860 } });
      await isolate(desktop);
      const wide = await desktop.newPage();
      for (const [view, name, path] of [[wide, 'desktop-en', ''], [phone, 'mobile-pt-br', 'pt-br/'], [reflow, 'reflow-pt-br', 'pt-br/' + words]]) {
        await view.goto(url + path);
        await view.screenshot({ path: `${process.env.FD10_SCREENSHOTS}/${name}.png`, fullPage: true });
      }
    }
    console.log('Chromium: bilingual prefixed home, Browse, lesson sequence, no-JS story, 404, mobile audio, notebook and reflow passed.');
  } finally {
    await browser.close();
    server.close();
  }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
