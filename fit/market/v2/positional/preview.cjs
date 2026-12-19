// Supply the approved Desk asset directory and an external preview directory.
const { chromium } = require("playwright");
const { readFileSync, mkdirSync, copyFileSync, cpSync } = require("node:fs");
const { join, resolve } = require("node:path");
const assert = require("node:assert/strict");
const [style, output] = process.argv.slice(2).map((p) => resolve(p));
const folder = join(output, "positional");
mkdirSync(folder, { recursive: true });
for (const file of ["positions.css", "positions.js", "index.html"])
  copyFileSync(join(__dirname, file), join(folder, file));
for (const f of ["vendor", "fonts"])
  cpSync(join(style, f), join(folder, f), { recursive: true });
const types = {
  json: "application/json",
  html: "text/html",
  js: "text/javascript",
  css: "text/css",
  woff2: "font/woff2",
};
(async () => {
  const browser = await chromium.launch({ args: ["--no-sandbox"] });
  try {
    for (const lg of process.env.ONE ? [process.env.ONE] : ["sf", "1qb"]) {
      const file = "positional-" + lg + ".json";
      copyFileSync(join(__dirname, "..", file), join(output, file));
      for (const width of [390, 1280]) {
        const page = await browser.newPage({
          viewport: { width, height: width === 390 ? 844 : 940 },
        });
        const errors = [];
        page.on("pageerror", (e) => errors.push(e.message));
        page.on("console", (m) => {
          if (m.type() === "error") errors.push(m.text());
        });
        await page.route("**/*", async (route) => {
          const url = new URL(route.request().url());
          if (url.hostname !== "desk.local") return route.abort();
          const path = join(output, url.pathname);
          await route.fulfill({
            body: readFileSync(path),
            contentType: types[path.split(".").pop()],
          });
        });
        await page.goto("http://desk.local/positional/index.html?lg=" + lg);
        await page.waitForSelector("#rPICK svg path", { timeout: 4500 });
        await page.evaluate(() => document.fonts.ready);
        const verify = async () => {
          assert.equal(await page.locator("svg").count(), 9);
          assert.equal(
            await page.evaluate(() => document.documentElement.scrollWidth),
            width,
          );
          assert.equal(await page.locator('path[d*="NaN"]').count(), 0);
          assert.deepEqual(errors, []);
        };
        await verify();
        await page.screenshot({
          path: join(output, lg + "-" + width + ".png"),
          fullPage: true,
        });
        await page.selectOption("#rule", "paid3");
        await verify();
        assert.equal(
          await page.locator(".month").first().textContent(),
          "Aug 2023",
        );
        await page.selectOption("#rule", "live");
        await page.click('[data-board="dp"]');
        assert.equal(
          await page.locator("[aria-pressed=true]").textContent(),
          "DynastyProcess",
        );
        await page.locator("#cursor").focus();
        await page.keyboard.press("Home");
        assert.equal(
          await page.locator(".month").first().textContent(),
          "Feb 2019",
        );
        await page.keyboard.press("End");
        await verify();
        if (!process.env.ONE && lg === "1qb") {
          await page.selectOption("#league", "sf");
          await page.waitForSelector("#rule option[value=current]", {
            state: "attached",
          });
          await page.selectOption("#rule", "current");
          await verify();
        }
        console.log(lg, width, "OK");
        await page.close();
      }
    }
  } finally {
    await browser.close();
  }
})().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
