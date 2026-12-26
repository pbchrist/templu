// Written by game/tools/build.py: files this room shares with another.
import { DefaultLoadingManager } from '../../cracked-hammer/vendor/three.module.js';
export const MOVED = {
"../cracked-hammer/assets/coats/stand-stray.webp": "../council/assets/coats/stand-firetooth.webp",
"../cracked-hammer/assets/coats/stand-sphynx.webp": "../before/assets/coats/stand-sphynx.webp",
"../cracked-hammer/assets/coats/stand-ptaxx.webp": "../before/assets/coats/stand-ptaxx.webp",
"../cracked-hammer/assets/coats/stand-ismoke.webp": "../before/assets/coats/stand-ismoke.webp",
"../cracked-hammer/assets/coats/stand-icream.webp": "../before/assets/coats/stand-icream.webp",
"../cracked-hammer/assets/coats/stand-icocoa.webp": "../before/assets/coats/stand-icocoa.webp",
"../cracked-hammer/assets/coats/stand-duskblue.webp": "../before/assets/coats/stand-duskblue.webp",
"../cracked-hammer/assets/coats/stand-coon.webp": "../before/assets/coats/stand-coon.webp",
"assets/art/sol-sketch.webp": "../tol-manor/assets/art/sol-sketch.webp"
};
DefaultLoadingManager.setURLModifier((u) => MOVED[u] || u); window.__moved = MOVED;
const was = window.fetch; window.fetch = (u, o) => was(typeof u === 'string' && MOVED[u] || u, o);
const pic = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src'); Object.defineProperty(HTMLImageElement.prototype, 'src', { ...pic, set(u) { pic.set.call(this, MOVED[u] || u); } });
