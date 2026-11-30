const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
  page.on('console', m => { if (!/GPU stall|GL Driver/.test(m.text())) console.log('[page]', m.text()); });
  page.on('pageerror', e => console.log('[pageerror]', e.message));
  await page.goto('http://localhost:8124/index.html?render');
  await page.waitForFunction('window.ready === true', null, { timeout: 120000 });
  const times = process.argv.slice(2).map(Number);
  for (const t of times) {
    const t0 = Date.now();
    await page.evaluate(t => window.renderFrame(t), t);
    await page.screenshot({ path: `/tmp/claude-0/trainshots/t${String(t).replace('.', '_')}.png` });
    console.log('t', t, 'ms', Date.now() - t0);
  }
  await browser.close();
})();
