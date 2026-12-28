// Small pictures first, sharp ones once she is walking. build.py writes a small twin (s/xxxxx.webp) of every heavy picture and lists them in small.js.
// A room asks for its pictures as it always did. It gets the twin, opens, and then each sharp picture takes its twin's place on the same texture, paintings first.
// The twins and the small prop files travel together in packs (p/*.bin), because one link holds 512 files at most. PACKED says where each one lies: [pack, start, length].
import { DefaultLoadingManager, ImageLoader, Texture, TextureLoader } from '../rooms/cracked-hammer/vendor/three.module.js';
import { SMALL, LATE, PACKED } from './small.js';
const root = new URL('../', import.meta.url).href, small = new Map(Object.entries(SMALL)), late = new Set(LATE), queue = [], was = TextureLoader.prototype.load; let open = false, busy = 0;
const MAX_TEX = 2048;
const packs = new Map(), rawFetch = window.fetch, name = (u) => { const at = new URL(window.__moved?.[u] || u, document.baseURI).href; return at.startsWith(root) ? at.slice(root.length) : ''; };
// Throttle concurrent network fetches to 6 so Chromium never rejects bursts with net::ERR_INSUFFICIENT_RESOURCES.
let activeF = 0; const waitF = [];
function fetched(u, o) {
  return new Promise((res, rej) => {
    const run = () => {
      activeF++;
      rawFetch(u, o).then((r) => r.arrayBuffer().then((b) => new Response(b, { status: r.status, statusText: r.statusText, headers: r.headers }))).then(res, rej).finally(() => { activeF--; if (waitF.length) waitF.shift()(); });
    };
    if (activeF < 6) run(); else waitF.push(run);
  });
}
/** The bytes of one packed file. A pack that fails to arrive is asked for once more, then forgotten so the next asker can try. */
async function slice(k) {
  const [p, a, n] = PACKED[k], url = `${root}p/${p}.bin`, get = () => fetched(url).then((r) => { if (!r.ok) throw new Error(`${url} ${r.status}`); return r.arrayBuffer(); });
  if (!packs.has(p)) { const job = get().catch(get); packs.set(p, job); job.catch(() => packs.delete(p)); }
  return (await packs.get(p)).slice(a, a + n);
}
window.fetch = (u, o) => { const k = typeof u === 'string' ? name(u) : ''; return PACKED[k] ? slice(k).then((b) => new Response(b)) : fetched(u, o); };
/** What TextureLoader does, for a picture that lies in a pack. */
function unpack(k, ok, no) {
  const t = new Texture(); DefaultLoadingManager.itemStart(k);
  slice(k).then((b) => { const url = URL.createObjectURL(new Blob([b], { type: 'image/webp' })); return new ImageLoader().loadAsync(url).finally(() => URL.revokeObjectURL(url)); })
    .then((im) => { t.image = im; t.needsUpdate = true; ok?.(t); }).catch((e) => { DefaultLoadingManager.itemError(k); no?.(e); }).finally(() => DefaultLoadingManager.itemEnd(k));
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
  if (!small.has(k)) return PACKED[k] ? unpack(k, ok, no) : was.call(this, u, ok, prog, no);
  const twin = `s/${small.get(k)}.webp`, then = (t) => { ok?.(t); add({ t, at, k, rank: rank(k) }); };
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
    let out = im;
    const w = im.naturalWidth || im.width || 0, h = im.naturalHeight || im.height || 0;
    if (Math.max(w, h) > MAX_TEX) {
      const s = MAX_TEX / Math.max(w, h);
      const cv = document.createElement('canvas');
      cv.width = Math.max(1, Math.round(w * s));
      cv.height = Math.max(1, Math.round(h * s));
      cv.getContext('2d').drawImage(im, 0, 0, cv.width, cv.height);
      out = cv;
    }
    await turn();
    if (window.__disposed) return;
    q.t.dispose(); q.t.image = out; q.t.needsUpdate = true; q.then?.(q.t);
  } catch { /* the twin stays */ }
  finally { busy--; next(); }
}
/** One picture a frame goes to the graphics card, so a step never stalls behind ten of them. */
let last = Promise.resolve(); const turn = () => last = last.then(() => new Promise((ok) => { const t = setTimeout(ok, 140); requestAnimationFrame(() => { clearTimeout(t); setTimeout(ok, 60); }); }));
addEventListener('here', () => { window.__early.here = performance.now(); setTimeout(start, 800); }, { once: true });
setTimeout(start, 30000);
window.__early = { get left() { return queue.length + busy; } };
