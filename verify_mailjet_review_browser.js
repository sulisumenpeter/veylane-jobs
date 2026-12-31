// Local, network-isolated browser verification of the private review artifact.
// Does not navigate to Mailjet or a real API; all requests are fulfilled from
// the generated static files and checked-in actual feed snapshot.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const artifact = path.resolve(process.argv[2] || 'firebase-dist-mailjet-review');
const offArtifact = path.resolve(process.argv[3] || 'firebase-dist-mailjet-off');
const feed = JSON.parse(fs.readFileSync(path.join(artifact, 'jobs.json'), 'utf8'));
const snapshot = feed.updated + 1; // Exercise actual historical feed as-of refresh, not live freshness.
const origin = 'http://rolesahead-review.invalid';
const provider = 'https://1g5rx.mjt.lu/wgt/1g5rx/svm2/form?c=7ce5de13';
const backend = 'https://veylane-jobs.vercel.app';
const contentTypes = {'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.svg':'image/svg+xml','.woff2':'font/woff2','.ico':'image/x-icon'};
const fresh = feed.jobs.filter(j => j.posted <= snapshot && j.posted > snapshot-86400 &&
  (!j.expires || j.expires > snapshot) && feed.sources[j.source]?.ok &&
  snapshot-feed.sources[j.source].last < 86400 && Array.isArray(j.markets) && j.markets.length);

async function run() {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM || undefined, headless:true,
    args:['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']});
  try {
    for (const viewport of [{width:1365,height:900},{width:375,height:812}]) {
      const context = await browser.newContext({viewport, serviceWorkers:'block'});
      const errors=[], requests=[], providerHits=[];
      await context.addInitScript(time => { Date.now = () => time * 1000; }, snapshot);
      let local = artifact;
      await context.route('**/*', async route => {
        const req = route.request(), url = new URL(req.url());
        requests.push([req.method(), url.href]);
        if (url.href === provider) {
          providerHits.push(url.href);
          return route.fulfill({status:200,contentType:'text/plain',body:'Local interception: no actual Mailjet signup.'});
        }
        if (url.origin === backend && url.pathname === '/api/jobs' && req.method() === 'GET') {
          return route.fulfill({status:200,contentType:'application/json',
            body:JSON.stringify(feed),headers:{'Access-Control-Allow-Origin':origin,'Date':new Date(snapshot*1000).toUTCString()}});
        }
        if (url.origin === origin) {
          const name = url.pathname === '/' ? 'index.html' : decodeURIComponent(url.pathname.slice(1));
          const file = path.resolve(local, name);
          if (file.startsWith(local + path.sep) && fs.existsSync(file) && fs.statSync(file).isFile()) {
            return route.fulfill({status:200,contentType:contentTypes[path.extname(file)] || 'application/octet-stream',body:fs.readFileSync(file)});
          }
          return route.fulfill({status:404,body:'not found'});
        }
        return route.abort('blockedbyclient');
      });
      const page = await context.newPage();
      page.on('pageerror', error => errors.push(error.message));
      await page.goto(origin + '/');
      const home = page.locator('#daily-alerts [data-mailjet-review-link]');
      await home.scrollIntoViewIfNeeded();
      assert.equal(await home.count(),1);
      assert(await home.isVisible());
      assert.equal(await home.getAttribute('href'),provider);
      assert.equal(await home.getAttribute('target'),'_blank');
      assert.equal(await home.getAttribute('referrerpolicy'),'no-referrer');
      assert.equal(await page.locator('#daily-alerts input[type=email]').count(),0);
      assert.equal(providerHits.length,0);
      const popupPromise = context.waitForEvent('page');
      await home.click();
      const popup = await popupPromise;
      await popup.waitForLoadState('domcontentloaded');
      assert.equal(popup.url(),provider);
      assert.equal(await popup.locator('body').innerText(),'Local interception: no actual Mailjet signup.');
      await popup.close();

      await page.locator('#daily-alerts .homeAlertsPreview').click();
      await page.waitForURL(origin + '/newsletter.html#newsletter-preview');
      await page.waitForFunction(() => document.querySelector('#nl-preview-status').textContent.startsWith('Showing'));
      assert.equal(await page.locator('#nl-jobs article').count(),12);
      assert.equal(await page.locator('#nl-category option').count(),14);
      assert.equal(await page.locator('#nl-market option').count(),7);
      const chosen = fresh[0];
      await page.selectOption('#nl-category', chosen.category);
      await page.selectOption('#nl-market', chosen.markets[0]);
      assert(await page.locator('#nl-jobs article').count() > 0);
      const titles = await page.locator('#nl-jobs article h3').allTextContents();
      assert(titles.every(t => fresh.some(j => j.title===t && j.category===chosen.category && j.markets.includes(chosen.markets[0]))));
      const detailLink = page.locator('[data-mailjet-review-link]');
      assert(await detailLink.isVisible());
      assert.equal(await detailLink.getAttribute('href'),provider);
      assert.equal(providerHits.length,1); // No background provider requests.
      assert.equal(await page.locator('form[action="/api/newsletter"]').count(),0);
      assert.equal(requests.filter(([method,url]) => method!=='GET' && url.startsWith(backend)).length,0);
      assert.equal(requests.filter(([,url]) => url.includes('/api/newsletter')).length,0);
      assert.equal(errors.length,0,errors.join('\n'));
      console.log('PASS private homepage, popup interception, newsletter preview selectors and no background email calls',viewport);

      if (viewport.width === 1365) {
        // Compare the existing normal artifact on the same UI, after closing
        // the private review. It has no provider link and retains disabled opt-in.
        local = offArtifact;
        await page.goto(origin + '/');
        await page.waitForFunction(() => document.querySelector('#home-nl-status').textContent.includes('not connected'));
        assert.equal(await page.locator('[data-mailjet-review-link]').count(),0);
        assert(await page.locator('#home-nl-email').isDisabled());
        await page.goto(origin+'/newsletter.html');
        await page.waitForFunction(() => document.querySelector('#nl-status').textContent.includes('not connected'));
        assert.equal(await page.locator('[data-mailjet-review-link]').count(),0);
        assert(await page.locator('#nl-submit').isDisabled());
        assert.equal(providerHits.length,1);
        assert.equal(errors.length,0,errors.join('\n'));
        console.log('PASS normal artifact still disabled and has no Mailjet form link');
      }
      await context.close();
    }
  } finally { await browser.close(); }
}
run().catch(error => {console.error(error); process.exitCode = 1;});
