// Render each wireframe of wireframe.html into the thesis folder: node render.js
const path = require("path");
const { chromium } = require("playwright");

(async () => {
  const out = path.resolve(__dirname, "../../../SOICT_DATN_Application_VIE_Template/Hinhve/so-do");
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1240, height: 2200 }, deviceScaleFactor: 2 });
  await page.goto("file://" + path.join(__dirname, "wireframe.html"));
  for (const id of ["wf-trang-chu", "wf-phong-hop", "wf-chi-tiet"]) {
    await page.locator("#" + id).screenshot({ path: path.join(out, id + ".png") });
  }
  await browser.close();
})();
