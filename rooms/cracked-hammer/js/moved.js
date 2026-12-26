// Written by game/tools/build.py: files this room shares with another.
import { DefaultLoadingManager } from '../../cracked-hammer/vendor/three.module.js';
export const MOVED = {
"assets/coats/stand-stray.webp": "../council/assets/coats/stand-firetooth.webp",
"assets/coats/stand-sphynx.webp": "../before/assets/coats/stand-sphynx.webp",
"assets/coats/stand-ptaxx.webp": "../before/assets/coats/stand-ptaxx.webp",
"assets/coats/stand-ismoke.webp": "../before/assets/coats/stand-ismoke.webp",
"assets/coats/stand-icream.webp": "../before/assets/coats/stand-icream.webp",
"assets/coats/stand-icocoa.webp": "../before/assets/coats/stand-icocoa.webp",
"assets/coats/stand-duskblue.webp": "../before/assets/coats/stand-duskblue.webp",
"assets/coats/stand-coon.webp": "../before/assets/coats/stand-coon.webp"
};
DefaultLoadingManager.setURLModifier((u) => MOVED[u] || u); window.__moved = MOVED;
const was = window.fetch; window.fetch = (u, o) => was(typeof u === 'string' && MOVED[u] || u, o);
const pic = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src'); Object.defineProperty(HTMLImageElement.prototype, 'src', { ...pic, set(u) { pic.set.call(this, MOVED[u] || u); } });
