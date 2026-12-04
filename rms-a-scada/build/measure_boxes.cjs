// Measure SVG bounding boxes in Chromium. usage: node measure_boxes.cjs <items.json> <defs.svg>
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const items = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const defs = fs.readFileSync(process.argv[3], 'utf8');
  const b = await chromium.launch(); const p = await b.newPage(); const out = {};
  for (const [k, v] of Object.entries(items)) {
    await p.setContent(`<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400">${defs}<g id="g">${v}</g></svg>`);
    out[k] = await p.evaluate(() => { const r = document.getElementById('g').getBBox(); return [r.x, r.y, r.width, r.height]; });
  }
  console.log(JSON.stringify(out)); await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
