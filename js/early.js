// Small pictures first, sharp ones once she is walking. build.py writes a small twin (s/xxxxx.webp) of every heavy picture and lists them in small.js.
// A room asks for its pictures as it always did. It gets the twin, opens, and then each sharp picture takes its twin's place on the same texture, paintings first.
// The twins and the small prop files travel together in packs (p/*.bin), because one link holds 512 files at most. PACKED says where each one lies: [pack, start, length].
import { DefaultLoadingManager, ImageLoader, Texture, TextureLoader, WebGLRenderer } from '../rooms/cracked-hammer/vendor/three.module.js';
import { SMALL, LATE, PACKED } from './small.js';

const root = new URL('../', import.meta.url).href, small = new Map(Object.entries(SMALL)), late = new Set(LATE), queue = [], was = TextureLoader.prototype.load;
let open = false, busy = 0, texLive = 0;
const packs = new Map(), rawFetch = window.fetch.bind(window);
const name = (u) => { try { const at = new URL(window.__moved?.[u] || u, document.baseURI).href; return at.startsWith(root) ? at.slice(root.length) : ''; } catch { return ''; } };

function gpuInfo() {
  try {
    const c = document.createElement('canvas');
    const g = c.getContext('webgl') || c.getContext('experimental-webgl');
    if (!g) return { soft: true, renderer: 'none' };
    const d = g.getExtension('WEBGL_debug_renderer_info');
    const renderer = String(d ? g.getParameter(d.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER) || '');
    const soft = /swiftshader|llvmpipe|softpipe|software|microsoft basic render/i.test(renderer);
    g.getExtension('WEBGL_lose_context')?.loseContext();
    return { soft, renderer };
  } catch { return { soft: false, renderer: '' }; }
}
const GPU = gpuInfo();
const MAX_TEX = GPU.soft ? 1024 : 2048;
window.__gpu = { ...GPU, maxTex: MAX_TEX, get textures() { return texLive; }, get queue() { return queue.length + busy; } };

if (GPU.soft) {
  const setPR = WebGLRenderer.prototype.setPixelRatio;
  WebGLRenderer.prototype.setPixelRatio = function (v) { return setPR.call(this, 1); };
  const setSize = WebGLRenderer.prototype.setSize;
  WebGLRenderer.prototype.setSize = function (w, h, updateStyle) {
    const cap = 960 / Math.max(w, 1);
    if (cap < 1) { w = Math.max(1, Math.round(w * cap)); h = Math.max(1, Math.round(h * cap)); }
    return setSize.call(this, w, h, updateStyle);
  };
  WebGLRenderer.prototype.compile = function () { return this.info?.programs || []; };
}

// Three.js calls getShaderInfoLog(...).trim(); after GL_OUT_OF_MEMORY the log is null and that throws.
for (const C of [window.WebGLRenderingContext, window.WebGL2RenderingContext]) {
  if (!C?.prototype?.getShaderInfoLog) continue;
  const orig = C.prototype.getShaderInfoLog;
  C.prototype.getShaderInfoLog = function (s) { return orig.call(this, s) || ''; };
  const origP = C.prototype.getProgramInfoLog;
  if (origP) C.prototype.getProgramInfoLog = function (p) { return origP.call(this, p) || ''; };
}

// Throttle concurrent network fetches so Chromium never rejects bursts with net::ERR_INSUFFICIENT_RESOURCES.
let activeF = 0; const waitF = [];
function fetched(u, o) {
  return new Promise((res, rej) => {
    const run = () => {
      activeF++;
      rawFetch(u, o).then(async (r) => {
        const buf = await r.arrayBuffer();
        const headers = new Headers(r.headers);
        headers.delete('content-encoding');
        headers.delete('content-length');
        headers.delete('transfer-encoding');
        return new Response(buf, { status: r.status, statusText: r.statusText, headers });
      }).then(res, rej).finally(() => { activeF--; waitF.shift()?.(); });
    };
    if (activeF < 6) run(); else waitF.push(run);
  });
}
window.fetch = (u, o) => {
  const href = typeof u === 'string' ? u : u?.url;
  const k = href ? name(href) : '';
  return PACKED[k] ? slice(k).then((b) => new Response(b)) : fetched(u, o);
};

/** The bytes of one packed file. A pack that fails to arrive is asked for once more, then forgotten so the next asker can try. */
async function slice(k) {
  const [p, a, n] = PACKED[k], url = `${root}p/${p}.bin`, get = () => fetched(url).then((r) => { if (!r.ok) throw new Error(`${url} ${r.status}`); return r.arrayBuffer(); });
  if (!packs.has(p)) { const job = get().catch(get); packs.set(p, job); job.catch(() => packs.delete(p)); }
  return (await packs.get(p)).slice(a, a + n);
}

async function fitImage(im) {
  const w = im.naturalWidth || im.width || 0, h = im.naturalHeight || im.height || 0;
  if (!w || !h || Math.max(w, h) <= MAX_TEX) return im;
  const s = MAX_TEX / Math.max(w, h);
  const rw = Math.max(1, Math.round(w * s)), rh = Math.max(1, Math.round(h * s));
  if (typeof createImageBitmap === 'function') {
    try { return await createImageBitmap(im, { resizeWidth: rw, resizeHeight: rh, resizeQuality: 'high' }); } catch { /* canvas fallback */ }
  }
  const cv = document.createElement('canvas');
  cv.width = rw; cv.height = rh;
  cv.getContext('2d').drawImage(im, 0, 0, rw, rh);
  return cv;
}

function applyImage(t, im) {
  const prev = t.image;
  t.image = im;
  t.needsUpdate = true;
  texLive++;
  if (prev && prev !== im && typeof prev.close === 'function') try { prev.close(); } catch { /* ImageBitmap */ }
}

/** What TextureLoader does, for a picture that lies in a pack. */
function unpack(k, ok, no) {
  const t = new Texture(); DefaultLoadingManager.itemStart(k);
  slice(k).then((b) => { const url = URL.createObjectURL(new Blob([b], { type: 'image/webp' })); return new ImageLoader().loadAsync(url).finally(() => URL.revokeObjectURL(url)); })
    .then(async (im) => { applyImage(t, await fitImage(im)); ok?.(t); }).catch((e) => { DefaultLoadingManager.itemError(k); no?.(e); }).finally(() => DefaultLoadingManager.itemEnd(k));
  return t;
}
/** And a plain picture that asks for a packed file by its own name (props.js does, for the ones that can come late). */
const src = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src');
Object.defineProperty(HTMLImageElement.prototype, 'src', { ...src, set(u) {
  const k = typeof u === 'string' ? name(u) : ''; if (!PACKED[k]) return void src.set.call(this, u);
  slice(k).then((b) => { const url = URL.createObjectURL(new Blob([b], { type: 'image/webp' })), done = () => URL.revokeObjectURL(url); this.addEventListener('load', done, { once: true }); src.set.call(this, url); }).catch(() => this.dispatchEvent(new Event('error')));
} });
const rank = (k) => (k.includes('/art/') || /pikes-|banner/.test(k) ? 0 : k.includes('/tex/') ? 1 : 2);
TextureLoader.prototype.load = function (u, ok, prog, no) {
  const at = new URL(window.__moved?.[u] || u, document.baseURI).href, k = name(u);
  if (late.has(k)) { const t = new Texture(); add({ t, at, k, rank: 3, then: ok }); return t; }
  if (!small.has(k)) {
    if (PACKED[k]) return unpack(k, ok, no);
    return was.call(this, u, async (t) => { try { if (t?.image) applyImage(t, await fitImage(t.image)); } catch { /* keep original */ } ok?.(t); }, prog, no);
  }
  const twin = `s/${small.get(k)}.webp`, then = (t) => { ok?.(t); if (!GPU.soft) add({ t, at, k, rank: rank(k) }); };
  return PACKED[twin] ? unpack(twin, then, no) : was.call(this, root + twin, then, no);
};
function add(q) { queue.push(q); if (open) next(); }
function start() { if (open) return; open = true; queue.sort((a, b) => a.rank - b.rank); next(); }
async function next() {
  if (busy >= 1 || !queue.length || window.__disposed) return; busy++; const q = queue.shift();
  try {
    const im = new Image(); im.decoding = 'async'; im.src = q.at;
    await im.decode();
    if (window.__disposed) return;
    const out = await fitImage(im);
    await turn();
    if (window.__disposed) return;
    q.t.dispose(); applyImage(q.t, out); q.then?.(q.t);
  } catch { /* the twin stays */ }
  finally { busy--; next(); }
}
/** One picture a frame goes to the graphics card, so a step never stalls behind ten of them. */
let last = Promise.resolve(); const turn = () => last = last.then(() => new Promise((ok) => { const t = setTimeout(ok, GPU.soft ? 80 : 140); requestAnimationFrame(() => { clearTimeout(t); setTimeout(ok, 40); }); }));
addEventListener('here', () => { window.__early.here = performance.now(); if (!GPU.soft) setTimeout(start, 800); }, { once: true });
if (!GPU.soft) setTimeout(start, 30000);
window.__early = { get left() { return GPU.soft ? 0 : queue.length + busy; } };

function disposeObject(root3d) {
  if (!root3d?.traverse) return;
  root3d.traverse((o) => {
    o.geometry?.dispose?.();
    const mats = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : [];
    for (const m of mats) {
      if (!m) continue;
      for (const v of Object.values(m)) if (v?.isTexture) try { v.dispose(); } catch { /* already gone */ }
      try { m.dispose?.(); } catch { /* already gone */ }
    }
  });
}
window.__disposeScene = disposeObject;
const wrapDispose = () => {
  const d = window.__dispose;
  if (!d || d.__gpuWrapped) return;
  const wrapped = () => { try { disposeObject(window.__SLICE__?.st?.scene); } catch { /* room already gone */ } d(); };
  wrapped.__gpuWrapped = true;
  window.__dispose = wrapped;
};
setInterval(wrapDispose, 400);
wrapDispose();

addEventListener('webglcontextlost', (e) => { e.preventDefault(); window.__paused = true; }, true);
addEventListener('webglcontextrestored', () => { if (!window.__disposed) window.__paused = false; }, true);
