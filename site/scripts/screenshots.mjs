// Screenshots of every page at 1280x720 (projector size) from the built site.
// Usage: node scripts/screenshots.mjs <base-url> <out-dir> [chrome-executable]
import { chromium } from 'playwright';
import fs from 'node:fs';

const [base = 'http://localhost:4173/', out = 'screens', exe] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch(exe ? { executablePath: exe } : {});
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
const errors = [];
page.on('pageerror', (e) => errors.push(String(e)));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });

const shots = [
  ['01-overview', '#/', null],
  ['02-overview-findings', '#/', async () => page.evaluate(() => window.scrollTo(0, 640))],
  ['03-explorer-main', '#/explorer?routine=MAIN&case=anchor_intersecting_5min&line=127', null],
  ['04-explorer-label', '#/explorer?routine=MAIN&case=anchor_intersecting_5min&line=127', async () => page.getByRole('button', { name: 'Label 25' }).click()],
  ['05-explorer-flow', '#/explorer?routine=MAIN&case=anchor_intersecting_5min', async () => page.getByRole('tab', { name: 'Flow diagram' }).click()],
  ['05b-explorer-flow-scrolled', '#/explorer?routine=MAIN&case=anchor_intersecting_5min', async () => { await page.getByRole('tab', { name: 'Flow diagram' }).click(); await page.evaluate(() => { document.querySelector('.side-body').scrollTop = 400; }); }],
  ['06-explorer-decomp-never', '#/explorer?routine=DECOMP&line=420', null],
  ['07-explorer-case-subst', '#/explorer?routine=MAIN&case=ratio_1to1&line=60', async () => page.getByRole('tab', { name: 'Case' }).click()],
  ['08-explorer-nonlin-flow', '#/explorer?routine=NONLIN&case=anchor_crossed_5min', async () => page.getByRole('tab', { name: 'Flow diagram' }).click()],
  ['09-side-by-side', '#/side-by-side?line=127', null],
  ['10-side-by-side-common', '#/side-by-side?line=25', null],
  ['11-validation', '#/validation', null],
  ['12-validation-expanded', '#/validation?case=ratio_1to1', null],
  ['13-validation-invalid', '#/validation?case=invalid_step_tiny', async () => { await page.getByLabel('Kind').selectOption('invalid'); await page.evaluate(() => window.scrollTo(0, 380)); }],
  ['14-assessment', '#/assessment', null],
];

const report = [];
for (const [name, hash, act] of shots) {
  await page.goto(base + hash);
  await page.waitForTimeout(250);
  if (act) { await act(); await page.waitForTimeout(250); }
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  const sy = await page.evaluate(() => window.scrollY);
  await page.screenshot({ path: `${out}/${name}.png` });
  report.push(`${name}: horizontal overflow ${overflow}px, scrollY ${sy}`);
}
await browser.close();
console.log(report.join('\n'));
console.log(errors.length ? `console errors:\n${errors.join('\n')}` : 'no console errors');
