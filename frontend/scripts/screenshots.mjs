// Captures README screenshots from the running CircuitMind app.
// Usage: node scripts/screenshots.mjs   (app must be on http://127.0.0.1:8123)
import puppeteer from "puppeteer-core";
import { mkdirSync } from "fs";
import { dirname, join } from "path";
import { fileURLToPath } from "url";

const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const BASE = "http://127.0.0.1:8123/";
const OUT = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "docs", "screenshots");
mkdirSync(OUT, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: true,
  args: ["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
  defaultViewport: { width: 1440, height: 900, deviceScaleFactor: 1.5 },
});

const page = await browser.newPage();
const shot = (name) => page.screenshot({ path: join(OUT, name) });

const clickButton = async (text) => {
  const ok = await page.evaluate((t) => {
    const el = [...document.querySelectorAll("button")].find((b) => b.textContent.trim().endsWith(t));
    if (el) { el.click(); return true; }
    return false;
  }, text);
  if (!ok) throw new Error("button not found: " + text);
};

// 1. landing page
await page.goto(BASE, { waitUntil: "networkidle0", timeout: 25000 });
await page.waitForFunction(() => document.querySelector("h1") !== null, { timeout: 15000 });
await new Promise((r) => setTimeout(r, 900));
await shot("01-landing.png");
console.log("01-landing.png");

// 2. open the plant-watering project
const opened = await page.evaluate(() => {
  const card = [...document.querySelectorAll("div")].find((d) => {
    const cls = typeof d.className === "string" ? d.className : "";
    const t = d.textContent || "";
    return cls.includes("cursor-pointer") && t.includes("Automatic Plant Watering");
  });
  if (card) { card.click(); return true; }
  return false;
});
if (!opened) throw new Error("project card not found");
await page.waitForFunction(() => [...document.querySelectorAll("button")].some((b) => b.textContent.includes("Simulate")), { timeout: 15000 });
await new Promise((r) => setTimeout(r, 1500));
await shot("02-builder.png");
console.log("02-builder.png");

// 3. simulate tab (make sure it is running first)
await clickButton("Simulate");
await new Promise((r) => setTimeout(r, 800));
await page.evaluate(() => {
  const main = document.querySelector("main");
  const btns = main ? [...main.querySelectorAll("button")] : [];
  const running = btns.find((b) => /Pause|Stop|⏸/.test(b.textContent));
  if (!running) {
    const play = btns.find((b) => /Play|Start|▶/.test(b.textContent));
    if (play) play.click();
  }
});
await new Promise((r) => setTimeout(r, 2200));
await shot("03-simulate.png");
console.log("03-simulate.png");

// 4. code tab
await clickButton("Code");
await page.waitForFunction(() => /void setup|#include/.test(document.body.textContent), { timeout: 8000 }).catch(() => {});
await new Promise((r) => setTimeout(r, 900));
await shot("04-code.png");
console.log("04-code.png");

// 5. BOM tab
await clickButton("BOM");
await page.waitForFunction(() => /Arduino Uno/.test(document.body.textContent) && document.body.textContent.includes("QTY"), { timeout: 10000 }).catch(() => {});
await new Promise((r) => setTimeout(r, 1500));
await shot("05-bom.png");
console.log("05-bom.png");

// 6. Build guide tab
await clickButton("Build");
await page.waitForFunction(() => /Step 1|Build guide|Wiring/.test(document.body.textContent), { timeout: 8000 }).catch(() => {});
await new Promise((r) => setTimeout(r, 1200));
await shot("06-build.png");
console.log("06-build.png");

await browser.close();
console.log("all screenshots saved to", OUT);
