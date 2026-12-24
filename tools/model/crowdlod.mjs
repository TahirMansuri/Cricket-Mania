// दर्शकों के लिए सबसे हल्का मॉडल: f1 के LOD2 के वही बिंदु, सिर्फ़ कम तिकोन
import { MeshoptSimplifier as M } from 'meshoptimizer'; import fs from 'fs'; await M.ready;
const s = fs.readFileSync('../men.js', 'utf8'), b = Buffer.from(s.match(/"([A-Za-z0-9+/=]{1000,})"|'([A-Za-z0-9+/=]{1000,})'|`([A-Za-z0-9+/=]{1000,})`/).slice(1).find(Boolean), 'base64'), hl = b.readUInt32LE(0), head = JSON.parse(b.subarray(4, 4 + hl).toString()), o0 = 4 + hl, m = head.models.f1, l = m.lod[2], buf = b.buffer.slice(b.byteOffset, b.byteOffset + b.length);
const p = new Uint16Array(buf.slice(o0 + l.p, o0 + l.p + l.n * 6)), P = new Float32Array(l.n * 3); for (let i = 0; i < l.n * 3; i++) P[i] = m.mn[i % 3] + p[i] / 65535 * (m.mx[i % 3] - m.mn[i % 3]); const I = new Uint32Array(new Uint16Array(buf.slice(o0 + l.i, o0 + l.i + l.t * 6)));
console.log(l.n, l.t); for (const e of [.02, .05, .1, .2]) { const [r, er] = M.simplify(I, P, 3, 1200, e, []); console.log(e, r.length / 3, er); }
const u = new Uint16Array(buf.slice(o0 + l.u, o0 + l.u + l.n * 4)), U = new Float32Array(l.n * 2); for (let i = 0; i < l.n * 2; i++) U[i] = u[i] / 65535;
const f = M.simplifyWithAttributes ? M.simplifyWithAttributes(I, P, 3, U, 2, [.15, .15], null, 1350, .3, ['Prune']) : M.simplify(I, P, 3, 1350, .3); console.log('final', f[0].length / 3, f[1]);
fs.writeFileSync('../fanidx.txt', Buffer.from(new Uint16Array(f[0]).buffer).toString('base64'));
