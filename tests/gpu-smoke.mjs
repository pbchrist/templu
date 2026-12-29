#!/usr/bin/env node
// Headless smoke test for GPU load: each title door, then a hall GO ON resume.
import { createServer } from 'node:http';
import { readFileSync, existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { extname, join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const outDir = process.env.SMOKE_OUT || '/tmp/templu-gpu-smoke';
mkdirSync(outDir, { recursive: true });

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png', '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream', '.mp3': 'audio/mpeg', '.woff2': 'font/woff2', '.svg': 'image/svg+xml' };

function startServer() {
  return new Promise((resolve) => {
    const srv = createServer((req, res) => {
      const url = decodeURIComponent((req.url || '/').split('?')[0]);
      const path = join(root, url === '/' ? 'index.html' : url.replace(/^\//, ''));
      if (!path.startsWith(root) || !existsSync(path)) { res.writeHead(404); res.end('missing'); return; }
      res.writeHead(200, { 'content-type': MIME[extname(path)] || 'application/octet-stream', 'cache-control': 'no-store' });
      res.end(readFileSync(path));
    });
    srv.listen(0, '127.0.0.1', () => resolve(srv));
  });
}

async function loadPuppeteer() {
  const require = createRequire(import.meta.url);
  for (const id of ['puppeteer-core', '/tmp/puppeteer-smoke/node_modules/puppeteer-core']) {
    try { return require(id); } catch { /* next */ }
  }
  throw new Error('puppeteer-core is required (npm install puppeteer-core)');
}

const HALL_SAVE = {
  now: {
    v: 2, book: 'both', w: 1, place: 'hall', door: 'front', size: 1, turns: 0,
    seen: ['leba', 'chartruel', 'syrass', 'doye', 'axmar', 'orachys', 'ptaxx', 'keeper', 'stray'],
    solved: ['before', 'rock', 'morning', 'street'], opened: [], been: ['before', 'rock', 'manor', 'street', 'hall'],
    rooms: { before: { act: 'ground' }, hall: { begun: true, pike: 'mended', learned: true } },
    told: [], over: null
  },
  mark: null
};

function fatal(text) {
  return /GL_OUT_OF_MEMORY|Context Lost|CONTEXT_LOST_WEBGL|Shader Error 1282|useProgram: program not valid|reading 'trim'|net::ERR_INSUFFICIENT_RESOURCES/i.test(text);
}

async function shotStats(page, path) {
  await page.screenshot({ path, fullPage: true });
  const buf = readFileSync(path);
  // PNG is non-black if the file is more than a tiny flat frame.
  return { bytes: buf.length, path };
}

async function gpuSnap(page) {
  return page.evaluate(() => {
    const iframe = document.querySelector('#room iframe');
    const w = iframe?.contentWindow;
    const canvas = w?.document?.querySelector('#view');
    let renderer = null, textures = null, programs = null;
    try {
      const r = w?.__SLICE__?.st?.r;
      renderer = r ? 1 : 0;
      textures = r?.info?.memory?.textures ?? w?.__gpu?.textures ?? null;
      programs = r?.info?.programs?.length ?? null;
    } catch { /* iframe gone */ }
    return {
      iframes: document.querySelectorAll('#room iframe').length,
      menuHidden: document.querySelector('#menu')?.hidden,
      canvas: canvas ? [canvas.width, canvas.height] : null,
      disposed: !!w?.__disposed,
      paused: !!w?.__paused,
      renderer,
      textures,
      programs,
      soft: !!w?.__gpu?.soft,
      gpuRenderer: w?.__gpu?.renderer || null,
      earlyLeft: w?.__early?.left ?? null,
      body: w?.document?.body?.className || null
    };
  });
}

async function waitForRoom(page, timeoutMs) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    const snap = await gpuSnap(page).catch(() => null);
    let fadeOn = true;
    try {
      fadeOn = await page.evaluate(() => {
        const fade = document.querySelector('#room iframe')?.contentWindow?.document?.querySelector('#fade');
        return !fade || fade.classList.contains('on');
      });
    } catch { /* still loading */ }
    if (snap && snap.menuHidden === false && snap.canvas && !fadeOn) return snap;
    await new Promise((r) => setTimeout(r, 1000));
  }
  return gpuSnap(page).catch((e) => ({ error: String(e) }));
}

async function runCase(browser, base, name, start) {
  const page = await browser.newPage();
  await page.setViewport({ width: 1280, height: 800 });
  const errors = [];
  page.on('console', (m) => { const t = m.text(); if (fatal(t) || m.type() === 'error') errors.push(t); });
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('requestfailed', (r) => { const t = `${r.failure()?.errorText || ''} ${r.url()}`; if (fatal(t)) errors.push(t); });
  let crashed = false;
  page.on('error', () => { crashed = true; });
  await page.goto(base, { waitUntil: 'domcontentloaded', timeout: 30000 });
  await start(page);
  const loaded = await waitForRoom(page, 180000);
  const shot = await shotStats(page, join(outDir, `${name}.png`)).catch((e) => ({ error: String(e), bytes: 0 }));
  const tAlive = Date.now();
  while (Date.now() - tAlive < 32000) {
    await new Promise((r) => setTimeout(r, 4000));
    try { await gpuSnap(page); } catch { crashed = true; break; }
  }
  const after = crashed ? { crashed: true } : await gpuSnap(page).catch(() => ({ crashed: true }));
  const bad = errors.filter(fatal);
  const nonBlack = (shot.bytes || 0) > 80000;
  const ok = !crashed && !after.crashed && loaded?.menuHidden === false && nonBlack && bad.length === 0;
  const result = { name, ok, crashed, loaded, after, shot, errors: errors.slice(0, 20), fatal: bad };
  await page.close().catch(() => {});
  return result;
}

const puppeteer = await loadPuppeteer();
const srv = await startServer();
const { port } = srv.address();
const base = `http://127.0.0.1:${port}/`;
const browser = await puppeteer.launch({
  executablePath: process.env.CHROME || '/usr/bin/google-chrome',
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--window-size=1280,800', '--disable-dev-shm-usage']
});

const results = [];
for (const door of ['none', 'fv', 'dp', 'both']) {
  results.push(await runCase(browser, base, `door-${door}`, async (page) => {
    await page.evaluate(() => localStorage.clear());
    await page.reload({ waitUntil: 'domcontentloaded' });
    await page.click(`[data-b="${door}"]`);
  }));
}
results.push(await runCase(browser, base, 'hall-resume', async (page) => {
  await page.evaluate((save) => { localStorage.setItem('nyandor-game', JSON.stringify(save)); }, HALL_SAVE);
  await page.reload({ waitUntil: 'domcontentloaded' });
  await page.waitForSelector('#on', { timeout: 10000 });
  await page.click('#on');
}));

await browser.close();
srv.close();
const report = { base, swiftshader: true, results, passed: results.every((r) => r.ok) };
writeFileSync(join(outDir, 'report.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));
process.exit(report.passed ? 0 : 1);
