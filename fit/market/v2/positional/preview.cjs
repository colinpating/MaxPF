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
cpSync(join(style, "vendor"), join(folder, "vendor"), { recursive: true });
const types = {
  json: "application/json",
  html: "text/html",
  js: "text/javascript",
  css: "text/css",
};
(async () => {
  const browser = await chromium.launch({ args: ["--no-sandbox"] });
  try {
    for (const lg of process.env.ONE ? [process.env.ONE] : ["sf", "1qb"]) {
      const file = "positional-" + lg + ".json";
      copyFileSync(join(__dirname, "..", file), join(output, file));
      const { months } = JSON.parse(readFileSync(join(output, file), "utf8"));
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
        const inspect = async (market, key, date) => {
          const index = months.findIndex((m) => m.month === date);
          assert.ok(index >= 0);
          await page.locator("#cursor").evaluate((slider, value) => {
            slider.value = value;
            slider.dispatchEvent(new Event("input"));
          }, index);
          const book = months[index][market][key];
          const total = Object.values(book)
            .flat()
            .reduce((a, b) => a + b, 0);
          const pct = (x) => (100 * x).toFixed(1) + "%";
          for (const [pos, [cash, left]] of Object.entries(book)) {
            const row = page.locator("#r" + pos);
            assert.equal(
              await row.locator("b").nth(1).textContent(),
              pct((cash + left) / total),
            );
            const label = await row.locator(".settlement").textContent();
            assert.ok(
              label.includes("earned (" + pct(cash / (cash + left)) + ")"),
              label,
            );
            assert.ok(
              label.includes("estimated (" + pct(left / (cash + left)) + ")"),
              label,
            );
          }
          await verify();
        };
        await page.selectOption("#rule", "lifetime");
        assert.equal(
          await page.locator(".month").first().textContent(),
          "Aug 2026",
        );
        assert.equal(
          await page.locator(".legends .projection").textContent(),
          "Lifetime",
        );
        await inspect("ktc", "lifetime", "2026-08");
        await inspect("ktc", "lifetime", "2023-08");
        await page.screenshot({
          path: join(output, lg + "-lifetime-" + width + ".png"),
          fullPage: true,
        });
        await page.locator("#cursor").press("End");
        assert.match(
          await page.locator("#coverage").textContent(),
          /Forecast only/,
        );
        assert.equal(await page.locator("#rWR b").nth(1).textContent(), "—");
        assert.equal(await page.locator(".settlement:visible").count(), 0);
        await verify();
        await page.click('[data-board="dp"]');
        await inspect("dp", "lifetime", "2023-08");
        if (lg === "sf") {
          await page.selectOption("#rule", "premiumLifetime");
          await inspect("dp", "premiumLifetime", "2023-08");
        }
        await page.selectOption("#rule", "live");
        assert.equal(await page.locator("#gap").textContent(), "Gap / team");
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
