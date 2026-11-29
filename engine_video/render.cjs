const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const FPS = 30, DUR = 5, N = FPS * DUR;
const outDir = path.join(__dirname, 'frames');
fs.rmSync(outDir, { recursive: true, force: true });
fs.mkdirSync(outDir, { recursive: true });

(async () => {
  const browser = await chromium.launch({
    args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'],
  });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
  page.on('console', m => console.log('[page]', m.text()));
  page.on('pageerror', e => console.log('[pageerror]', e.message));
  await page.goto('http://localhost:8123/index.html');
  await page.waitForFunction('window.ready === true', null, { timeout: 60000 });
  for (let i = 0; i < N; i++) {
    await page.evaluate(t => window.renderFrame(t), i / FPS);
    await page.screenshot({ path: path.join(outDir, `f${String(i).padStart(4, '0')}.png`) });
    if (i % 15 === 0) console.log('frame', i);
  }
  await browser.close();
})();
