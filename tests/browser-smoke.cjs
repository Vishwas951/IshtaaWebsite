// Optional browser checks. Use an already-installed Playwright; no project dependency.
// PLAYWRIGHT_MODULE=/path/to/playwright CHROME_BIN=/path/to/chrome node tests/browser-smoke.cjs
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = process.env.SITE_ROOT ? path.resolve(process.env.SITE_ROOT) : path.resolve(__dirname, '..');
const baseline = process.argv.includes('--baseline');
const csp = fs.readFileSync(path.join(root, '_headers'), 'utf8').match(/Content-Security-Policy: (.*)/)[1];
const mime = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.png': 'image/png' };

(async () => {
  const browser = await chromium.launch({headless: true, executablePath: process.env.CHROME_BIN || undefined});
  let cases = 0;
  async function context(viewport, options = {}) {
    const ctx = await browser.newContext({ viewport, reducedMotion: 'reduce', ...options });
    await ctx.route('**/*', async route => {
      const url = new URL(route.request().url());
      // No analytics, vendor requests or production writes during these tests.
      if (url.hostname !== 'ishtaa.test') return route.fulfill({status: 200, body: '', contentType: 'text/plain'});
      let name = decodeURIComponent(url.pathname).replace(/^\//, '');
      if (!name || name.endsWith('/')) name += 'index.html';
      else if (!path.extname(name)) name += '.html';
      if (options.missingScript && name === 'script.js') return route.fulfill({status: 404, body: ''});
      const file = path.resolve(root, name);
      if (!file.startsWith(root + path.sep) || !fs.existsSync(file)) return route.fulfill({status: 404, body: ''});
      return route.fulfill({status: 200, body: fs.readFileSync(file), contentType: mime[path.extname(file)] || 'text/plain', headers: {'Content-Security-Policy': csp}});
    });
    return ctx;
  }
  try {
    if (baseline) {
      const ctx = await context({width: 390, height: 844}, {isMobile: true, hasTouch: true});
      const page = await ctx.newPage();
      const errors = [];
      page.on('console', m => {if (m.type() === 'error') errors.push(m.text());});
      await page.goto('https://ishtaa.test/');
      console.log('BASELINE inline CSP rejection:', errors.some(x => x.includes('inline script')));
      await page.goto('https://ishtaa.test/menu');
      await page.locator('#menuSearch').fill('chicken');
      await page.locator('#menuSearch').press('ArrowUp');
      console.log('BASELINE ArrowUp active index:', await page.locator('#searchSuggest button').evaluateAll(bs => bs.findIndex(b => b.classList.contains('active'))), 'of', await page.locator('#searchSuggest button').count());
      await page.locator('#searchSuggest button').first().focus();
      await page.waitForTimeout(200);
      console.log('BASELINE suggestions hidden after keyboard focus:', await page.locator('#searchSuggest').evaluate(e => e.hidden));
      await page.locator('#searchClear').click();
      await page.locator('.stepper .plus').first().click();
      await page.locator('#trayBar').click();
      await page.locator('#tClear').focus();
      await page.locator('#tClear').press('Enter');
      console.log('BASELINE focus stays in hidden tray after clear:', await page.evaluate(() => !!document.activeElement.closest('#tray')));
      await ctx.close();
      return;
    }
    const designCases = [
      ['photo-dismissal', async page => {
        for (const viewport of [{width: 320, height: 568}, {width: 390, height: 844}, {width: 844, height: 390}, {width: 1280, height: 820}]) {
          await page.setViewportSize(viewport);
          for (const prefix of ['', 'zh/', 'ja/', 'ko/']) {
            for (const name of ['index.html', 'menu.html']) {
              await page.goto('https://ishtaa.test/' + prefix + name);
              const photo = page.locator('.dish img.dish-photo, .fav-card:not([hidden]) img.dish-photo').first();
              const dialog = page.locator('.photo-zoom');
              const close = page.locator('.photo-zoom-close');
              await photo.click();
              // The viewer swaps in its high-resolution source after opening.
              // decode() can reject during that valid source change.
              await page.waitForFunction(() => {
                const img = document.querySelector('.photo-zoom img');
                return img.complete && img.naturalWidth > 0;
              });
              assert.equal(await close.evaluate(e => getComputedStyle(e).opacity), '1', 'Close button must always be visible');
              assert(await close.getAttribute('aria-label'), 'Close has an accessible label');
              const buttonBox = await close.boundingBox(), imageBox = await dialog.locator('img').boundingBox();
              assert(buttonBox.width >= 44 && buttonBox.height >= 44, 'Comfortable close target');
              assert(buttonBox.y + buttonBox.height <= imageBox.y, 'Close must not cover the photo');
              for (const box of [buttonBox, imageBox]) {
                assert(box.x >= 0 && box.y >= 0 && box.x + box.width <= viewport.width + 1 && box.y + box.height <= viewport.height + 1, 'Photo and close must fit the viewport');
              }
              if (process.env.ARTIFACT_DIR && !prefix && name === 'menu.html') {
                fs.mkdirSync(process.env.ARTIFACT_DIR, {recursive: true});
                await page.screenshot({path: path.join(process.env.ARTIFACT_DIR, `${viewport.width}-photo-close.png`)});
              }
              await close.click();
              assert.equal(await dialog.isVisible(), false);
              assert(await photo.evaluate(e => e === document.activeElement), 'Close returns focus to opener');
              await photo.press('Enter');
              await page.keyboard.press('Escape');
              assert.equal(await dialog.isVisible(), false);
              assert(await photo.evaluate(e => e === document.activeElement), 'Escape returns focus');
              await photo.press('Space');
              await close.press('Enter');
              assert.equal(await dialog.isVisible(), false, 'Keyboard close works');
              await photo.click();
              await page.mouse.click(2, 2);
              assert.equal(await dialog.isVisible(), false, 'Backdrop still closes');
              assert(await photo.evaluate(e => e === document.activeElement));
            }
          }
        }
      }],
      ['estimate-charges', async page => {
        for (const prefix of ['', 'zh/', 'ja/', 'ko/']) {
          await page.goto('https://ishtaa.test/' + prefix + 'menu');
          assert.equal(await page.locator('#tService').isChecked(), false, 'No service charge by default');
          assert.equal(await page.locator('#tSst').isChecked(), false, 'No SST by default');
          assert.equal(await page.locator('#tTakeaway').isChecked(), false, 'Takeaway is optional');
          const plus = page.locator('.stepper .plus').first();
          const bar = page.locator('#trayBar');
          await plus.click();
          await bar.click();
          assert.equal(await page.locator('#tTotal').textContent(), 'RM 12.90');
          await page.locator('#tTakeaway').check();
          assert.equal(await page.locator('#tTakeawayAmt').textContent(), 'RM 2.00');
          assert.equal(await page.locator('#tTotal').textContent(), 'RM 14.90');
          assert((await bar.textContent()).includes('RM 14.90'), 'Summary includes takeaway');
          await bar.click();
          await plus.click();
          await bar.click();
          assert.equal(await page.locator('#tTotal').textContent(), 'RM 27.80', 'Two dishes still incur just RM 2');
          await page.locator('#tTakeaway').uncheck();
          assert.equal(await page.locator('#tTotal').textContent(), 'RM 25.80');
          await page.locator('#tService').check();
          await page.locator('#tSst').check();
          assert.equal(await page.locator('#tTotal').textContent(), 'RM 30.08', 'Existing optional charge calculation is unchanged');
          await page.locator('#tTakeaway').check();
          assert.equal(await page.locator('#tTotal').textContent(), 'RM 32.08', 'Takeaway remains a flat RM 2 addition');
          await page.locator('#tClear').click();
          assert.equal(await page.locator('#tTakeawayAmt').textContent(), 'RM 0.00', 'No fee for an empty estimate');
          assert.equal(await page.locator('#tTotal').textContent(), 'RM 0.00');
          assert.equal(await page.locator('#tray').isVisible(), false);
        }
      }],
      ['narrow-menu-reflow', async page => {
        await page.setViewportSize({width: 320, height: 568});
        for (const prefix of ['', 'zh/', 'ja/', 'ko/']) {
          await page.goto('https://ishtaa.test/' + prefix + 'menu');
          assert(await page.locator('.variant-switch').first().evaluate(e => e.getBoundingClientRect().right <= document.documentElement.clientWidth), 'Drink switches must fit the narrow page');
          await page.locator('.stepper .plus').first().click();
          await page.locator('#trayBar').click();
          await page.locator('#tTakeaway').check();
          assert(await page.locator('#tServiceAmt, #tSstAmt, #tTakeawayAmt').evaluateAll(amounts => amounts.every(e => {
            const range = document.createRange();
            range.selectNodeContents(e);
            const rects = [...range.getClientRects()];
            const panel = e.closest('.tray-panel').getBoundingClientRect();
            return rects.length === 1 && rects[0].right <= panel.right;
          })), 'Each currency amount must stay on one line within the estimate');
          await page.locator('#tClear').click();
        }
      }],
      ['reduced-motion-surfaces', async page => {
        assert.equal(await page.evaluate(() => getComputedStyle(document.documentElement).scrollBehavior), 'auto', 'Reduced motion must disable smooth scrolling');
        await page.locator('.dish img.dish-photo').first().click();
        assert.equal(await page.locator('.photo-zoom').evaluate(e => getComputedStyle(e, '::backdrop').animationName), 'none', 'Reduced motion must cover the dialog backdrop');
        await page.keyboard.press('Escape');
      }],
      ['reduced-motion-live', async page => {
        await page.addInitScript(() => {
          window.__shaderDraws = 0;
          const draw = WebGL2RenderingContext.prototype.drawArrays;
          WebGL2RenderingContext.prototype.drawArrays = function (...args) {
            window.__shaderDraws++;
            return draw.apply(this, args);
          };
        });
        await page.emulateMedia({reducedMotion: 'no-preference'});
        await page.goto('https://ishtaa.test/');
        await page.waitForTimeout(200);
        const initial = await page.evaluate(() => window.__shaderDraws);
        assert(initial > 1, 'Shader must animate with no motion preference');
        await page.emulateMedia({reducedMotion: 'reduce'});
        await page.waitForTimeout(100);
        const stopped = await page.evaluate(() => window.__shaderDraws);
        await page.waitForTimeout(200);
        assert.equal(await page.evaluate(() => window.__shaderDraws), stopped, 'Shader must stop when preference changes without reload');
        await page.emulateMedia({reducedMotion: 'no-preference'});
        await page.waitForTimeout(200);
        assert(await page.evaluate(() => window.__shaderDraws) > stopped + 1, 'Shader must resume when reduced motion is turned off');
        assert.equal(await page.locator('link[href*="Great+Vibes"]').count(), 0);
      }],
      ['filtered-empty-search', async page => {
        for (const prefix of ['', 'zh/', 'ja/', 'ko/']) {
          await page.goto('https://ishtaa.test/' + prefix + 'menu');
          const search = page.locator('#menuSearch');
          await page.locator('#vegToggle').click();
          await search.fill('chicken');
          assert(await page.locator('#noResultsVeg').isVisible(), 'Name the active Veg filter');
          await page.locator('#clearDietFilter').click();
          assert.equal(await search.inputValue(), 'chicken');
          assert.equal(await page.locator('#vegToggle').getAttribute('aria-pressed'), 'false');
          assert(await page.locator('.dish:visible .nonveg-ind').count() > 0);
          assert(await search.evaluate(e => e === document.activeElement), 'Do not leave focus on a now-hidden reset button');
          await search.fill('chai');
          await page.locator('#nonvegToggle').click();
          assert(await page.locator('#noResultsNonveg').isVisible(), 'Non-Veg also hides vegetarian drinks');
          await page.locator('#clearDietFilter').click();
          assert(await page.locator('.drink:visible').count() > 0);
          await page.locator('#vegToggle').click();
          await search.fill('zzzz-no-dish');
          assert(await page.locator('#noResultsGeneral').isVisible(), 'Do not blame the filter when no matching item exists');
          assert.equal(await page.locator('#clearDietFilter').isVisible(), false);
        }
      }],
      ['empty-estimate', async page => {
        assert.equal(await page.locator('#tray').isVisible(), false, 'Empty estimate must not leave a visible strip');
        await page.locator('#trayBar').focus();
        assert.equal(await page.locator('#trayBar').evaluate(e => e === document.activeElement), false, 'Empty estimate must not accept focus');
      }],
      ['estimate-keyboard', async page => {
        await page.locator('.stepper .plus').first().click();
        const bar = page.locator('#trayBar');
        const assertFocusNotCovered = async () => {
          const covered = await page.evaluate(() => {
            const focused = document.activeElement;
            const r = focused.getBoundingClientRect();
            const hit = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
            return hit?.closest('#tray') && !focused.closest('#tray')
              ? {focused: focused.outerHTML.slice(0, 250), coveredBy: hit.outerHTML.slice(0, 250), top: r.y, left: r.x}
              : null;
          });
          assert.equal(covered, null, 'Estimate covers the keyboard-focused control: ' + JSON.stringify(covered));
        };
        await bar.click();
        await bar.press('Shift+Tab');
        await assertFocusNotCovered();
        if (await bar.getAttribute('aria-expanded') === 'true') await bar.click();
        await bar.click();
        await page.keyboard.press('Escape');
        assert.equal(await bar.getAttribute('aria-expanded'), 'false', 'Escape must close the estimate');
        assert(await bar.evaluate(e => e === document.activeElement), 'Escape must return focus to the disclosure');
        for (const key of ['Tab', 'Shift+Tab']) {
          await bar.click();
          for (let i = 0; i < 12; i++) {
            await page.keyboard.press(key);
            await assertFocusNotCovered();
          }
          if (await bar.getAttribute('aria-expanded') === 'true') await bar.click();
        }
      }],
      ['drink-switch', async page => {
        const card = page.locator('.drink', {has: page.locator('h3', {hasText: /^Masala Chai$/})});
        const price = card.locator('.price');
        assert.equal(await price.textContent(), 'RM 5.00', 'Hot is the default');
        await card.locator('label', {hasText: 'Iced'}).click();
        assert.equal(await price.textContent(), 'RM 7.00', 'Iced shows the iced price');
        await card.locator('.stepper .plus').click();
        await card.locator('label', {hasText: 'Hot'}).click();
        assert.equal(await card.locator('.stepper').getAttribute('data-qty'), '0', 'Hot and Iced are counted separately');
        await card.locator('.stepper .plus').click();
        await page.locator('#trayBar').click();
        const rows = await page.locator('#trayItems .t-name').allTextContents();
        assert.deepEqual(rows.sort(), ['1 × Masala Chai (Hot)', '1 × Masala Chai (Iced)']);
        await page.locator('#trayBar').click();
        // Keyboard: arrow keys move between the two halves like any radio group
        await card.locator('input:checked').focus();
        await page.keyboard.press('ArrowRight');
        assert.equal(await price.textContent(), 'RM 7.00');
        // A drink with both photos swaps to the iced one
        const bru = page.locator('.drink', {has: page.locator('h3', {hasText: /^Bru Coffee$/})});
        await bru.locator('label', {hasText: 'Iced'}).click();
        assert((await bru.locator('.dish-photo').getAttribute('src')).endsWith('/photos/bru-coffee-iced.webp'));
        // Juice uses the same switch for flavour
        const juice = page.locator('.drink', {has: page.locator('h3', {hasText: /^Fresh Juice$/})});
        await juice.locator('label', {hasText: 'Carrot'}).click();
        assert.equal(await juice.locator('.stepper').getAttribute('data-item'), 'Fresh Carrot Juice');
        // Suggestions quote the price of the version currently chosen, and say which
        const search = page.locator('#menuSearch');
        const suggestion = name => page.locator('#searchSuggest button', {has: page.locator('span', {hasText: new RegExp('^' + name + '$')})}).locator('.s-price');
        await search.fill('masala chai');
        assert.equal(await suggestion('Masala Chai').textContent(), 'RM 7.00 · Iced');
        await page.locator('#searchClear').click();
        await card.locator('label', {hasText: 'Hot'}).click();
        await search.fill('masala chai');
        assert.equal(await suggestion('Masala Chai').textContent(), 'RM 5.00 · Hot');
        await search.fill('lemon chai');
        assert.equal(await suggestion('Lemon Chai').textContent(), 'RM 7.00 · Iced', 'Lemon Chai starts on its iced photo');
        // A flavour word finds the juice in suggestions as well as on the page
        await search.fill('carrot');
        assert.equal(await suggestion('Fresh Juice').count(), 1, 'Carrot suggests the juice');
        await page.locator('#searchClear').click();
      }],
      ['large-text-fits', async page => {
        // Visitors who enlarge text: headings with a time label and card footers wrap instead of running off screen
        await page.clock.install({time: new Date('2026-10-08T18:30:00+08:00')});
        for (const width of [320, 390]) {
          await page.setViewportSize({width, height: 844});
          for (const prefix of ['', 'zh/', 'ja/', 'ko/']) {
            await page.goto('https://ishtaa.test/' + prefix + 'menu');
            await page.addStyleTag({content: 'html{font-size:200%!important}'});
            const over = await page.evaluate(() => [...document.querySelectorAll('.sec-head *, .row-foot *, .dish .top *, .variant-switch')]
              .filter(e => e.getClientRects().length && e.getBoundingClientRect().right > innerWidth + 0.5).map(e => e.className || e.tagName));
            assert.deepEqual(over, [], `${width}px ${prefix || 'en'} at 200% text`);
          }
        }
      }],
      ['served-from-times', async page => {
        // 15:59:40 on a Thursday, Malaysia time: nasi lemak not yet, but still addable
        await page.clock.install({time: new Date('2026-10-08T15:59:40+08:00')});
        await page.goto('https://ishtaa.test/menu');
        const chip = page.locator('#nasi-lemak .sec-head .when');
        assert.equal(await chip.locator('.when-off').isVisible(), true, 'From 4 pm before four');
        const nl = page.locator('#nasi-lemak .stepper .plus').first();
        await nl.scrollIntoViewIfNeeded();
        await nl.click();
        await page.locator('#trayBar').click();
        assert.equal(await page.locator('#trayItems .t-note').first().textContent(), 'From 4 pm', 'The estimate says when it is served');
        await page.locator('#trayBar').click();
        // The label flips on its own at four, no reload
        await page.clock.fastForward(30000);
        assert.equal(await chip.locator('.when-on').isVisible(), true, 'Serving now after four');
        assert.equal(await page.locator('#evening-specials .sec-head .when .when-off').isVisible(), true, 'Evening specials still from 6 pm');
        assert.equal(await page.locator('#tea-time .sec-head .when .when-on').isVisible(), true, 'Tea time is serving at four');
        // Every boundary, on Malaysia time (this machine's own clock zone differs)
        const at = async t => { await page.clock.setSystemTime(new Date(t + '+08:00')); await page.clock.runFor(16000); };
        const on = id => page.locator(`#${id} .sec-head .when .when-on`).isVisible();
        await at('2026-10-08T14:59:30'); assert.equal(await on('tea-time'), false, 'tea not before 3 pm');
        await at('2026-10-08T15:00:00'); assert.equal(await on('tea-time'), true, 'tea from 3 pm');
        await at('2026-10-08T17:59:30'); assert.equal(await on('evening-specials'), false, 'evening not before 6 pm');
        await at('2026-10-08T18:00:00');
        assert.equal(await on('evening-specials'), true, 'evening from 6 pm');
        assert.equal(await on('tea-time'), false, 'tea ends at 6 pm');
        await at('2026-10-08T22:00:00');
        assert.equal(await on('nasi-lemak') || await on('evening-specials'), false, 'nothing after closing at 10 pm');
        // Closed on Mondays: never "serving now"
        await page.clock.setFixedTime(new Date('2026-10-12T17:00:00+08:00'));
        await page.goto('https://ishtaa.test/menu');
        assert.equal(await chip.locator('.when-off').isVisible(), true, 'Monday shows the time, not serving now');
      }],
    ];
    for (const [name, run] of designCases) {
      if (process.env.DESIGN_CASE && process.env.DESIGN_CASE !== name) continue;
      const ctx = await context({width: 390, height: 844});
      const page = await ctx.newPage();
      await page.goto('https://ishtaa.test/menu');
      await run(page);
      console.log('PASS design', name);
      cases++;
      await ctx.close();
    }
    if (process.env.DESIGN_CASE) return;
    for (const viewport of [{width: 320, height: 568}, {width: 390, height: 844}, {width: 1280, height: 820}]) {
      const ctx = await context(viewport, {isMobile: viewport.width < 600, hasTouch: viewport.width < 600});
      for (const prefix of ['', 'zh/', 'ja/', 'ko/']) {
        for (const name of ['index.html', 'menu.html']) {
          const page = await ctx.newPage();
          const errors = [];
          page.on('pageerror', e => errors.push(e.message));
          page.on('console', m => {if (m.type() === 'error') errors.push(m.text());});
          await page.goto('https://ishtaa.test/' + prefix + name);
          await page.waitForTimeout(250);
          assert(await page.locator('body').evaluate(e => e.scrollWidth <= innerWidth + 1), 'Horizontal overflow');
          const navToggle = page.locator(viewport.width < 600 ? '#navBurger' : '#langBtn');
          await navToggle.click();
          await page.keyboard.press('Escape');
          assert.equal(await navToggle.getAttribute('aria-expanded'), 'false');
          if (name === 'index.html') {
            assert.equal(await page.locator('#favourites .fav-card:not([hidden])').count(), 3);
            await page.locator('#favourites').scrollIntoViewIfNeeded();
            await page.waitForTimeout(100);
            assert.equal(await page.locator('#favourites').evaluate(e => getComputedStyle(e).opacity), '1');
          } else {
            const search = page.locator('#menuSearch');
            await search.fill('chicken');
            const suggestions = page.locator('#searchSuggest button');
            const count = await suggestions.count();
            assert(count > 1);
            await search.press('ArrowUp');
            assert.equal(await suggestions.evaluateAll(bs => bs.findIndex(b => b.classList.contains('active'))), count - 1);
            await search.press('Enter');
            assert.equal(await page.locator('#searchSuggest').evaluate(e => e.hidden), true);
            await search.fill('chicken');
            const firstName = await suggestions.first().locator('span').first().textContent();
            await suggestions.first().focus();
            await page.waitForTimeout(200);
            assert.equal(await page.locator('#searchSuggest').evaluate(e => e.hidden), false);
            await page.keyboard.press('Enter');
            assert.equal(await search.inputValue(), firstName);
            assert.equal(await search.evaluate(e => e === document.activeElement), true);
            await search.fill('chicken');
            if (viewport.width < 600) await suggestions.first().tap(); else await suggestions.first().click();
            assert.equal(await search.inputValue(), firstName);
            await page.locator('#vegToggle').click();
            assert.equal(await page.locator('.dish:visible .nonveg-ind').count(), 0);
            await page.locator('#searchClear').click();
            assert(await page.locator('.dish:visible').count() > 0);
            await page.locator('#nonvegToggle').click();
            assert.equal(await page.locator('.dish:visible .veg-ind').count(), 0);
            assert.equal(await page.locator('.drink:visible').count(), 0);
            await page.locator('#nonvegToggle').click();
            await search.fill('zzzz-no-dish');
            assert(await page.locator('#noResults').isVisible());
            await page.locator('#searchClear').click();
            assert.equal(await page.locator('.dish--soon .stepper:visible').count(), 0);
            const plus = page.locator('.stepper .plus').first();
            const second = page.locator('.stepper .plus').nth(1);
            // On a short phone, scroll the dish into the reading area first,
            // as a diner would, rather than auto-scrolling it under the FAB.
            const clickDish = async button => {
              await button.evaluate(e => e.scrollIntoView({block: 'center', behavior: 'instant'}));
              if (viewport.width < 600) await button.tap(); else await button.click();
            };
            await clickDish(plus);
            await clickDish(second);
            await page.locator('#trayBar').click();
            assert.equal(await page.locator('#trayBar').getAttribute('aria-expanded'), 'true');
            const box = await page.locator('#tray').boundingBox();
            const navBox = await page.locator('.nav').boundingBox();
            assert(box.y >= navBox.y + navBox.height, 'Tray overlaps navigation');
            await page.locator('#tService').uncheck();
            await page.locator('#tSst').uncheck();
            assert.equal(await page.locator('#tTotal').textContent(), await page.locator('#tSubtotal').textContent());
            await page.locator('[data-remove]').first().focus();
            await page.keyboard.press('Enter');
            assert.equal(await page.locator('[data-remove]').count(), 1);
            assert(await page.locator('[data-remove]').evaluate(e => e === document.activeElement));
            await page.locator('#tClear').focus();
            await page.keyboard.press('Enter');
            assert.equal(await page.locator('#trayBar').getAttribute('aria-expanded'), 'false');
            assert.equal(await page.evaluate(() => !!document.activeElement.closest('#tray')), false);
            await clickDish(plus);
            await page.locator('#trayBar').click();
            await page.locator('[data-remove]').focus();
            await page.keyboard.press('Enter');
            assert.equal(await page.locator('#trayBar').getAttribute('aria-expanded'), 'false');
            assert.equal(await page.evaluate(() => !!document.activeElement.closest('#tray')), false);
          }
          assert.deepEqual(errors, [], prefix + name + ' console/page errors');
          if (process.env.ARTIFACT_DIR && !prefix) {
            fs.mkdirSync(process.env.ARTIFACT_DIR, {recursive: true});
            await page.screenshot({path: path.join(process.env.ARTIFACT_DIR, `${viewport.width}-${name}.png`)});
          }
          console.log('PASS', viewport.width, prefix + name);
          cases++;
          await page.close();
        }
      }
      await ctx.close();
    }
    for (const failure of ['noJS', 'missingScript', 'observerUnavailable', 'observerSilent']) {
      const ctx = await context({width: 390, height: 844}, {javaScriptEnabled: failure !== 'noJS', missingScript: failure === 'missingScript'});
      const page = await ctx.newPage();
      if (failure === 'observerUnavailable') await page.addInitScript(() => {delete window.IntersectionObserver;});
      if (failure === 'observerSilent') await page.addInitScript(() => {window.IntersectionObserver = class {observe() {} unobserve() {} disconnect() {}};});
      await page.goto('https://ishtaa.test/');
      await page.waitForTimeout(2200);
      assert.equal(await page.locator('.reveal').first().evaluate(e => getComputedStyle(e).opacity), '1', failure);
      console.log('PASS reveal fallback', failure);
      cases++;
      await ctx.close();
    }
    console.log(`${cases} browser scenarios passed`);
  } finally { await browser.close(); }
})().catch(error => {console.error(error); process.exitCode = 1;});
