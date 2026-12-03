// Render SVG documents to transparent PNGs with the preinstalled Chromium.
// usage: node render.cjs <jobs.json> <out_dir> <scale>
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
(async () => {
  const [jobsFile, outDir, scaleArg] = process.argv.slice(2);
  const scale = Number(scaleArg);
  const jobs = JSON.parse(fs.readFileSync(jobsFile, 'utf8'));
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ deviceScaleFactor: scale });
  const page = await ctx.newPage();
  for (const [name, svg] of Object.entries(jobs)) {
    const w = Number(/width="(\d+)"/.exec(svg)[1]);
    const h = Number(/height="(\d+)"/.exec(svg)[1]);
    await page.setViewportSize({ width: w, height: h });
    await page.setContent(`<html><body style="margin:0;background:transparent">${svg}</body></html>`);
    const file = path.join(outDir, scale === 1 ? `${name}.png` : `${name}@${scale}x.png`);
    await page.screenshot({ path: file, omitBackground: true, clip: { x: 0, y: 0, width: w, height: h } });
  }
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
