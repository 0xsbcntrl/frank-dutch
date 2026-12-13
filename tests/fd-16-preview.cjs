const assert = require('node:assert/strict');
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright');

const base = new URL(process.argv[2] || 'http://127.0.0.1:8416/frank-dutch/');
const candidate = process.argv.includes('--candidate');
const canonicalArg = process.argv.find(arg => arg.startsWith('--canonical-base='));
const canonical = new URL(canonicalArg ? canonicalArg.split('=')[1] : base.href);
assert.equal(base.pathname, canonical.pathname, 'Serve the unmodified artifact at its built prefix');
const source = 'https://en.wikisource.org/wiki/English_Fairy_Tales/The_Story_of_the_Three_Little_Pigs';
const embed = 'https://archive.org/embed/englishfairytal00jacogoog';
const telemetry = /GTM-W7CS7PFM|googletagmanager\.com|google-analytics\.com/i;

async function run() {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    page.on('requestfailed', request => {
      if (new URL(request.url()).origin === base.origin && request.failure().errorText !== 'net::ERR_ABORTED') {
        console.error(`${request.url()}: ${request.failure().errorText}`);
      }
    });
    const trackingRequests = [];
    let live = false;
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (telemetry.test(url.href)) trackingRequests.push(url.href);
      if (url.origin === base.origin) return route.continue();
      if (live && (url.hostname === 'archive.org' || url.hostname.endsWith('.archive.org'))) return route.continue();
      if (url.href === source) {
        return route.fulfill({ contentType: 'text/html', body: '<h1>Original chapter</h1>' });
      }
      return route.abort();
    });

    const internal = href => {
      const url = new URL(href, base);
      assert.ok([base.origin, canonical.origin].includes(url.origin), href);
      assert.ok(url.pathname.startsWith(base.pathname), `Escapes project prefix: ${href}`);
      return new URL(url.pathname + url.search, base);
    };
    const get = async href => {
      const response = await page.request.get(internal(href).href, { maxRedirects: 0 });
      assert.equal(response.status(), 200, href);
      return response;
    };
    const locations = async href => {
      const xml = await (await get(href)).text();
      return page.evaluate(text => Array.from(new DOMParser().parseFromString(text, 'application/xml')
        .getElementsByTagName('loc'), loc => loc.textContent), xml);
    };
    const absolute = path => new URL(path, base).href;
    const published = path => new URL(path, canonical).href;
    assert.deepEqual((await locations('sitemap.xml')).sort(), [published('en/sitemap.xml'), published('pt-br/sitemap.xml')]);
    const assets = new Set();
    for (const [locale, mount, sitemap] of [['en', '', 'en'], ['pt-BR', 'pt-br/', 'pt-br']]) {
      const urls = await locations(`${sitemap}/sitemap.xml`);
      for (const path of ['', 'lessons/', 'lessons/pronunciation/sounds/', 'stories/', 'stories/drie-biggetjes/', 'vocabulary/']) {
        assert.ok(urls.includes(published(mount + path)), `Missing from sitemap: ${mount + path}`);
      }
      for (const href of urls) {
        const url = internal(href);
        assert.equal(url.pathname.startsWith(base.pathname + 'pt-br/'), locale === 'pt-BR');
        assert.equal((await page.goto(url.href)).status(), 200, href);
        assert.equal((await page.locator('html').getAttribute('lang')).toLowerCase(), locale.toLowerCase());
        assert.equal(await page.locator('link[rel=canonical]').getAttribute('href'), href);
        const robots = await page.locator('meta[name=robots]').evaluateAll(nodes => nodes.map(node => node.content).join(' '));
        if (candidate) assert.doesNotMatch(robots, /\bnoindex\b/);
        else assert.match(robots, /\bnoindex\b/);
        assert.doesNotMatch(await page.content(), telemetry);
        const linked = await page.locator('a[href], link[href], script[src], img[src], audio[src], source[src], #frank-vocabulary')
          .evaluateAll(nodes => nodes.flatMap(node => ['href', 'src', 'data-audio-index', 'data-phrase-audio-index', 'data-examples', 'data-glosses']
            .map(attr => node.getAttribute(attr)).filter(Boolean).map(attr => new URL(attr, document.baseURI).href)));
        for (const href of linked) {
          const { hostname, origin } = new URL(href);
          assert.notEqual(hostname, 'korean.akitaonrails.com');
          if (hostname === '0xsbcntrl.github.io') assert.equal(origin, canonical.origin, href);
          if (origin === base.origin || origin === canonical.origin) {
            const url = internal(href);
            url.hash = '';
            assets.add(url.href);
          }
        }
      }
      const slug = 'stories/drie-biggetjes/';
      await page.goto(absolute(mount + slug));
      for (const [lang, part] of [['en', ''], ['pt-BR', 'pt-br/']]) {
        assert.equal(await page.locator(`link[rel=alternate][hreflang="${lang}"]`).getAttribute('href'), published(part + slug));
      }
      const link = page.locator('#behind-the-story a[aria-haspopup=dialog]');
      const dialog = page.locator('#reference-dialog');
      const frame = dialog.locator('iframe');
      await link.click();
      await dialog.waitFor();
      assert.equal(await frame.getAttribute('src'), embed);
      assert.equal(await frame.getAttribute('sandbox'), 'allow-scripts allow-same-origin');
      assert.match(await dialog.locator('#reference-embed-publisher').innerText(), /Internet Archive/);
      assert.match(await dialog.locator('#reference-embed-note').innerText(), mount ? /Se a edição digitalizada não carregar/ : /If the scan does not load/);
      await page.keyboard.press('Escape');
      await page.waitForFunction(() => !document.querySelector('#reference-frame').hasAttribute('src'));
      assert.equal(await link.evaluate(node => node === document.activeElement), true);
      await link.press('Enter');
      const original = dialog.locator('#reference-source');
      assert.equal(await original.getAttribute('href'), source);
      assert.equal(await original.getAttribute('target'), null);
      await original.press('Enter');
      await page.waitForURL(source);
      assert.equal(await page.locator('h1').innerText(), 'Original chapter');
      assert.equal(page.context().pages().length, 1);
    }
    if (process.env.FD16_LIVE_EMBED) {
      live = true;
      await page.goto(absolute('stories/drie-biggetjes/'));
      await page.locator('#behind-the-story a[aria-haspopup=dialog]').click();
      const scan = page.frameLocator('#reference-frame').locator('.BRpageimage').first();
      await scan.waitFor({ timeout: 35000 });
      await scan.evaluate(image => image.decode());
      console.log('Live BookReader: a scanned page decoded inside the sandbox.');
    }
    for (const url of assets) await get(url);
    if (canonical.origin === base.origin) {
      await page.goto(absolute('en/'));
      await page.waitForURL(base.href);
    }
    if (candidate) {
      assert.match(await (await get('robots.txt')).text(), /User-agent: \*/);
      for (const [file, text] of [['404.html', /Page not found/], ['pt-br/404.html', /Página não encontrada/],
        ['fonts/OFL-figtree.txt', /SIL OPEN FONT LICENSE/], ['fonts/OFL-instrumentserif.txt', /SIL OPEN FONT LICENSE/]]) {
        assert.match(await (await get(file)).text(), text);
      }
    }
    const missing = await page.request.get(absolute('does-not-exist/'));
    assert.equal(missing.status(), 404);
    assert.match(await missing.text(), /Page not found/);
    if (base.pathname !== '/') assert.equal((await page.request.get(new URL('/stories/', base).href)).status(), 404);
    assert.deepEqual(trackingRequests, []);
    console.log(`EN/pt-BR: sitemap, canonical URLs, alternates, 404, ${assets.size} internal URLs, iframe fallback and no inherited telemetry.`);
  } finally { await browser.close(); }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
