// Shapes, gathered by what they are made of and joined into one mesh each.
import * as THREE from '../../cracked-hammer/vendor/three.module.js';
import { mergeGeometries } from '../../cracked-hammer/vendor/BufferGeometryUtils.js';
export const PI = Math.PI, TAU = PI * 2, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), V2 = (x, y) => new THREE.Vector2(x, y);
export const rng = (a) => () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
export const M4 = (x, y, z, ry = 0, rx = 0, rz = 0, s = 1) => new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')), typeof s === 'number' ? V(s, s, s) : V(...s));
/** Where two materials lie in the very same plane one of them has to win, always the same one, or the picture flickers: gilt over wood, wood over floor, floor over wall. */
export const lay = (m, k, n) => { if (m.polygonOffset || m.transparent) return; const r = /gold|gilt|plain|brass|trim|mould|panel|gem|iron|lead/i.test(k) ? 3 : /dark|walnut|oak|wood|beam/i.test(k) ? 2 : /floor|tile|flag/i.test(k) ? 1 : 0; m.polygonOffset = true; m.polygonOffsetFactor = -r * .3 - n * .02; m.polygonOffsetUnits = -r * 24 - n * 2; };

export class Kit {
  constructor() { this.lot = new Map(); this.m = new THREE.Matrix4(); /* things in one zone are joined to each other and to nothing else, so what is out of sight costs nothing */ this.zone = ''; }
  /** Do something in a place of its own: everything inside is turned and moved together. */
  at(x, y, z, ry, f) { const was = this.m; this.m = was.clone().multiply(M4(x, y, z, ry)); f(); this.m = was; }
  put(k, geo, local, col) {
    geo = geo.index ? geo.toNonIndexed() : geo.clone(); for (const a of Object.keys(geo.attributes)) if (!/^(position|normal|uv|color)$/.test(a)) geo.deleteAttribute(a);
    if (local) geo.applyMatrix4(local); if (!geo.attributes.color) { const n = geo.attributes.position.count, c = new Float32Array(n * 3).fill(1); if (col) for (let i = 0; i < n; i++) c.set(col, i * 3); geo.setAttribute('color', new THREE.BufferAttribute(c, 3)); }
    geo.applyMatrix4(this.m); if (this.zone) k += `@${this.zone}`; if (!this.lot.has(k)) this.lot.set(k, []); this.lot.get(k).push(geo);
  }
  /** A picture that runs through from stone to stone, laid on by where the stone is. */
  planar(geo, k, oy = 0) { if (geo.index) geo = geo.toNonIndexed(); const p = geo.attributes.position, n = geo.attributes.normal, u = geo.attributes.uv; for (let i = 0; i < p.count; i++) { const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i)), az = Math.abs(n.getZ(i)); if (ay > ax && ay > az) u.setXY(i, p.getX(i) / k, -p.getZ(i) / k); else if (ax > az) u.setXY(i, p.getZ(i) / k, (p.getY(i) + oy) / k); else u.setXY(i, p.getX(i) / k, (p.getY(i) + oy) / k); } return geo; }
  box(k, x0, x1, y0, y1, z0, z1, tile = 1.7, col) { if (x1 - x0 < 1e-3 || y1 - y0 < 1e-3 || z1 - z0 < 1e-3) return; this.put(k, this.planar(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0).translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), tile), null, col); }
  /** A turned shape. Profile points are [radius, height]. */
  turn(k, prof, x, y, z, seg = 20, tile = 1.7, arc = TAU, a0 = 0) { const g = new THREE.LatheGeometry(prof.map(([a, b]) => V2(Math.max(a, 1e-4), b)), seg, a0, arc), u = g.attributes.uv, p = g.attributes.position, R = Math.max(...prof.map((q) => q[0])), n = Math.max(1, Math.round(R * arc / tile)); const L = [0]; for (let i = 1; i < prof.length; i++) L.push(L[i - 1] + Math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1])); for (let i = 0; i < p.count; i++) u.setXY(i, u.getX(i) * n, L[i % prof.length] / tile); this.put(k, g, M4(x, y, z)); }
  /** A moulding: a cut profile run from a to b. Profile points are [out, up]. ma and mb cut its ends on the slant, to meet another round a corner: 1 for a corner that stands out, -1 for one that goes in. */
  run(k, prof, a, b, out, tile = 1.7, ma = 0, mb = 0) { const up = V(0, 1, 0), L = a.distanceTo(b), along = V().subVectors(b, a).normalize(), pos = [], uv = [], pl = [0]; for (let i = 1; i < prof.length; i++) pl.push(pl[i - 1] + Math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1])); const pt = (e, i) => V().copy(e).addScaledVector(out, prof[i][0]).addScaledVector(up, prof[i][1]).addScaledVector(along, prof[i][0] * (e === a ? -ma : mb)), flip = V().crossVectors(V().subVectors(b, a), up).dot(out) < 0;
    for (let i = 0; i < prof.length - 1; i++) { const q = [[a, i, 0], [b, i, L], [b, i + 1, L], [a, i, 0], [b, i + 1, L], [a, i + 1, 0]]; if (flip) { [q[1], q[2]] = [q[2], q[1]]; [q[4], q[5]] = [q[5], q[4]]; } for (const [e, j, l] of q) { const v = pt(e, j); pos.push(v.x, v.y, v.z); uv.push(l / tile, pl[j] / tile); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.computeVertexNormals(); this.put(k, g); }
  /** The same moulding round all four sides of a block, its corners cut to meet. */
  crown(k, prof, x0, x1, y, z0, z1, tile) { const go = (a, b, o) => this.run(k, prof, a, b, o, tile, 1, 1); go(V(x0, y, z1), V(x1, y, z1), V(0, 0, 1)); go(V(x0, y, z0), V(x1, y, z0), V(0, 0, -1)); go(V(x0, y, z0), V(x0, y, z1), V(-1, 0, 0)); go(V(x1, y, z0), V(x1, y, z1), V(1, 0, 0)); }
  tube(k, pts, r, seg = 24, rad = 5, closed = false, col) { this.put(k, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, closed), seg, r, rad, closed), null, col); }
  /** A slab with an opening whose head is a pointed arch, or a round one. */
  arched(k, x0, x1, y0, y1, w, spring, z0, depth, { round = false, tile = 1.7, cx = 0 } = {}) {
    const r = w / 2, P = [[x0, y0], [cx - r, y0]], n = 14, q = Math.acos(1 / 3); if (round) for (let i = 0; i <= n * 2; i++) { const t = PI - i / (n * 2) * PI; P.push([cx + Math.cos(t) * r, spring + Math.sin(t) * r]); } else { for (let i = 0; i <= n; i++) { const t = PI - i / n * q; P.push([cx + r * .5 + Math.cos(t) * r * 1.5, spring + Math.sin(t) * r * 1.5]); } for (let i = 1; i <= n; i++) { const t = q - i / n * q; P.push([cx - r * .5 + Math.cos(t) * r * 1.5, spring + Math.sin(t) * r * 1.5]); } } P.push([cx + r, y0], [x1, y0], [x1, y1], [x0, y1]); const s = new THREE.Shape(P.map(([a, b]) => V2(a, b)));
    this.put(k, this.planar(new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: false, curveSegments: 14 }).translate(0, 0, z0), tile));
  }
  finish(scene, mats, opt = {}) { const out = {}; let n = 0; for (const [q, L] of this.lot) { const k = q.split('@')[0], g = mergeGeometries(L); g.computeBoundingSphere(); const m = out[q] = new THREE.Mesh(g, mats[k]); if (!mats[k]) throw new Error(`no material ${k}`); lay(mats[k], k, n++); m.castShadow = !(opt.noCast || []).includes(k); m.receiveShadow = true; m.matrixAutoUpdate = false; scene.add(m); } this.lot.clear(); return out; }
}
export const PROF = {
  OGEE: [[0, 0], [.04, 0], [.05, .03], [.08, .05], [.14, .1], [.16, .16], [.21, .17], [.21, .23], [0, .26]], BAND: [[0, 0], [.05, 0], [.07, .025], [.07, .1], [.05, .125], [0, .13]],
  FOOT: [[0, 0], [.12, 0], [.12, .34], [.09, .4], [.05, .43], [0, .46]], SILL: [[0, 0], [.07, 0], [.11, .03], [.11, .07], [0, .09]], BIG: [[0, 0], [.06, 0], [.08, .06], [.12, .1], [.12, .18], [.2, .26], [.3, .34], [.34, .36], [.34, .46], [0, .52]],
};
