// Make the home-screen icons in docs/ from the game's own dog drawing.
// Needs Playwright (npm i -D playwright). Run from the repository root:  node tools/make_icons.js
const { chromium } = require("playwright");
const path = require("path");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto("file://" + path.resolve("docs/index.html"));
  // the first setup screen draws the dogs; take the happy shiba from the breed list
  await page.fill("#ownerName", "아이");
  await page.click("#next0");
  const dog = await page.$eval('[data-breed="shiba"] svg', (s) => s.outerHTML);
  const make = async (file, size, scale) => {
    const p = await browser.newPage({ viewport: { width: size, height: size } });
    await p.setContent(`<html><body style="margin:0">
      <div style="width:${size}px;height:${size}px;display:grid;place-items:center;
        background:radial-gradient(circle at 50% 38%, #FFF3F7 0, #FFD3E1 55%, #FFB3C7 100%)">
        <div style="width:${size * scale}px;height:${size * scale}px">${dog.replace("<svg ", '<svg style="width:100%;height:100%;overflow:visible" ')}</div>
      </div></body></html>`);
    await p.screenshot({ path: "docs/" + file });
    await p.close();
  };
  await make("icon-512.png", 512, 0.86);
  await make("icon-192.png", 192, 0.86);
  await make("icon-180.png", 180, 0.86);
  await make("icon-maskable-512.png", 512, 0.66); // stays inside Android's round/squircle mask
  await browser.close();
  console.log("icons written to docs/");
})();
