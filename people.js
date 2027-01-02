/* ===== खिलाड़ी =====
   हर खिलाड़ी असली इंसानी मॉडल है, जिसमें हड्डियाँ हैं। एक "pose" बताता है कि कमर, हाथ और पैर कहाँ हैं; कोहनी और घुटने अपने आप सही मुड़ते हैं (IK)।
   अपने हिसाब से: +z सामने, +x बायाँ हाथ, y ऊपर। नाप मीटर में। */
const People = (() => {
  const T = THREE, V = T.Vector3;

  // कई टुकड़ों को रंग के साथ एक ज्योमेट्री में जोड़ता है
  class Lump {
    constructor() { this.p = []; this.n = []; this.c = []; }
    add(geo, color, { at = [0, 0, 0], rot = [0, 0, 0], sc = [1, 1, 1], paint } = {}) {
      const g = geo.index ? geo.toNonIndexed() : geo.clone(), m = new T.Matrix4().compose(new V(...at), new T.Quaternion().setFromEuler(new T.Euler(...rot)), new V(...sc));
      if (paint === undefined) g.applyMatrix4(m);
      const P = g.attributes.position, N = g.attributes.normal, a = new T.Color(color), b = new T.Color();
      for (let i = 0; i < P.count; i++) {
        const y = P.getY(i);
        b.copy(a); if (paint) b.set(paint(P.getX(i), y, P.getZ(i)));
        this.c.push(b.r, b.g, b.b);
      }
      if (paint !== undefined) g.applyMatrix4(m);
      this.p.push(...P.array); this.n.push(...N.array); return this;
    }
    geo() {
      const g = new T.BufferGeometry();
      g.setAttribute('position', new T.Float32BufferAttribute(this.p, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(this.n, 3)); g.setAttribute('color', new T.Float32BufferAttribute(this.c, 3)); return g;
    }
  }
  const lathe = (pts, n = 14) => (pts[0][1] > pts[pts.length - 1][1] && (pts = [...pts].reverse()), new T.LatheGeometry(new T.SplineCurve(pts.map(p => new T.Vector2(...p))).getPoints(pts.length * 4).map(p => (p.x = Math.max(0, p.x), p)), n));          // नीचे से ऊपर, वरना सतह उलटी बनती है
  const ball = (r, w = 16, h = 12) => new T.SphereGeometry(r, w, h);
  const mat = new T.MeshStandardMaterial({ vertexColors: true, roughness: .78 });

  const a = new V(), b = new V(), c = new V(), d = new V(), e = new V(), M = new T.Matrix4(), E = new T.Euler(), PO = new V(), KNEE = new V(0, .1, 1), EL = [new V(.75, -.35, -.7), new V(-.75, -.35, -.7)];
/* ---------- असली इंसानी मॉडल (MakeHuman, CC0) ----------
     men.js में चार लोग हैं, हर एक तीन बारीकियों में। हड्डियाँ सीधी खिलाड़ी के ग्रुप में रहती हैं;
     set() हर हड्डी की जगह और दिशा ख़ुद निकालता है। */
  const MS = .94, Q = T.Quaternion, WHITE = [.80, .875], GLOSS = [.945, .875], bank = {}, tex = {}, geoms = {};
  const q0 = new Q(), basis = (out, y, z) => { b.copy(y).negate().normalize(); c.copy(z).addScaledVector(b, -z.dot(b)).normalize(); a.crossVectors(b, c); return out.setFromRotationMatrix(M.makeBasis(a, b, c)); };      // -y = y दिशा, +z = z दिशा
  /* जर्सी पर टीम का नाम: तस्वीर में छपा नहीं है, यहीं लिखा जाता है। model/bake.py का spots() जगह बताता है:
     [एक मीटर कितने पिक्सेल (दाएँ, नीचे), बीच का बिंदु], नाम ज़्यादा से ज़्यादा इतने मीटर चौड़ा */
  const SPOT = { back: { sx: 576.5, sy: 564.6, x: 182.3, y: 113.8, w: .25, h: .062 }, front: { sx: 640.7, sy: 609.9, x: 572, y: 222.6, w: .205, h: .05 } }, raw = {};
  // जर्सी का रंग बदलना: असली तस्वीर के मुख्य रंग (from) को नए रंग से बदलते हैं; सिलवटें, पीली पट्टी और नंबर वैसे ही रहते हैं। रंग = [hue, saturation, lightness]
  const dye = (im, from, to) => { const c = document.createElement('canvas'), w = c.width = im.width, h = c.height = im.height, x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0); if (!to) return c; const o = x.getImageData(0, 0, w, h), d = o.data, [H0, S0, L0, R0] = from, [H, S, L] = to, hx = ((H % 360) + 360) % 360 / 60, hi = Math.floor(hx), hf = 1 - Math.abs(hx % 2 - 1);
    for (let i = 0; i < d.length; i += 4) { const r = d[i], g = d[i + 1], b = d[i + 2], mx = Math.max(r, g, b), mn = Math.min(r, g, b), q = mx - mn; if (q < 14) continue; let u = mx === r ? (g - b) / q : mx === g ? (b - r) / q + 2 : (r - g) / q + 4; u = Math.abs(((u * 60 - H0) % 360 + 540) % 360 - 180); if (u > R0 + 9) continue; const l = (mx + mn) / 510, s = q / 255 / (1 - Math.abs(2 * l - 1) + 1e-4), k = Math.min(1, (R0 + 9 - u) / 9) * Math.min(1, Math.max(0, (s - .22) / .18)); if (k <= 0) continue;
      const l2 = Math.min(.95, l / L0 * L), s2 = Math.min(1, s / S0 * S), C = (1 - Math.abs(2 * l2 - 1)) * s2, X = C * hf, m = l2 - C / 2, v = hi === 0 ? [C, X, 0] : hi === 1 ? [X, C, 0] : hi === 2 ? [0, C, X] : hi === 3 ? [0, X, C] : hi === 4 ? [X, 0, C] : [C, 0, X]; d[i] = r + ((v[0] + m) * 255 - r) * k; d[i + 1] = g + ((v[1] + m) * 255 - g) * k; d[i + 2] = b + ((v[2] + m) * 255 - b) * k; } x.putImageData(o, 0, 0); return c; };
  const dyed = {}; const print = (keys, name, trim, edge, from, to) => { for (const k of keys) { const t = tex['c_' + k]; if (!t) continue; const src = raw[k] || (raw[k] = t.image), dk = String(to || ''), im = !to ? src : dyed[k] && dyed[k].k === dk ? dyed[k].c : (dyed[k] = { k: dk, c: dye(src, from, to) }).c, c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const x = c.getContext('2d'), z = im.width / 1024; x.drawImage(im, 0, 0); x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineJoin = 'round';
    for (const s in SPOT) { const q = SPOT[s]; x.save(); x.setTransform(q.sx * z / 1000, 0, 0, q.sy * z / 1000, q.x * z, q.y * z); let f = q.h * 1000 * 1.35; x.font = `800 ${f}px "Baloo 2","Noto Sans Devanagari",sans-serif`; f *= Math.min(1, q.w * 1000 / x.measureText(name).width); x.font = `800 ${f}px "Baloo 2","Noto Sans Devanagari",sans-serif`; if (s === 'front') { x.lineWidth = f * .2; x.strokeStyle = edge; x.strokeText(name, 0, f * .06); } x.fillStyle = s === 'front' ? '#fff' : trim; x.fillText(name, 0, f * .06); x.restore(); } t.image = c; t.needsUpdate = true; } };
  async function load(base = '', tick) {
    const names = ['s_bat', 's_f1', 's_f2', 's_f3', 's_ump', 'c_home', 'c_red1', 'c_red2', 'c_red3', 'c_civil', 'c_home1', 'c_home2', 'c_home3', 'c_redbat', 'c_ump', 'folds', 'folds_u'], L = new T.TextureLoader(); let n = 0; const done = () => tick && tick(++n / (names.length + 1));
    const [buf] = await Promise.all([Promise.resolve().then(() => { const t = atob(window.MEN), u = new Uint8Array(t.length); for (let i = 0; i < t.length; i++) u[i] = t.charCodeAt(i); window.MEN = null; return u.buffer; }).then(x => (done(), x)), ...names.map(k => L.loadAsync(base + k + '.webp').then(t => { t.flipY = false; t.anisotropy = 4; if (k[0] === 'f') t.wrapS = T.RepeatWrapping; else t.colorSpace = T.SRGBColorSpace; tex[k] = t; done(); }))]);
    const hl = new DataView(buf).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, hl))), o0 = 4 + hl;
    for (const k in head.models) { const m = bank[k] = head.models[k]; for (const o of ['J', 'T']) for (const n in m[o]) m[o][n] = new V(...m[o][n]); for (const h in m.grip) for (const n in m.grip[h]) m.grip[h][n] = new V(...m.grip[h][n]);
      m.data = m.lod.map(l => { const p = new Uint16Array(buf, o0 + l.p, l.n * 3), P = new Float32Array(l.n * 3), nn = new Int8Array(buf, o0 + l.nn, l.n * 4), N = new Float32Array(l.n * 3), u = new Uint16Array(buf, o0 + l.u, l.n * 2), U = new Float32Array(l.n * 2), w = new Uint8Array(buf, o0 + l.w, l.n * 4), W = new Float32Array(l.n * 4); for (let i = 0; i < l.n * 3; i++) P[i] = m.mn[i % 3] + p[i] / 65535 * (m.mx[i % 3] - m.mn[i % 3]); for (let i = 0; i < l.n; i++) for (let q = 0; q < 3; q++) N[i * 3 + q] = nn[i * 4 + q] / 127; const KK = new Uint8Array(buf, o0 + l.k, l.n), A = new Float32Array(l.n); for (let i = 0; i < l.n * 2; i++) U[i] = u[i] / 65535 + (i % 2 === 0 && KK[i >> 1] === 1 ? 1 : 0); for (let i = 0; i < l.n; i++) A[i] = nn[i * 4 + 3] / 127; for (let i = 0; i < l.n * 4; i++) W[i] = w[i] / 255; return { P, N, U, W, A, J: new Uint8Array(buf, o0 + l.j, l.n * 4), K: new Uint8Array(buf, o0 + l.k, l.n), I: new Uint16Array(buf, o0 + l.i, l.t * 3) }; });
      // आराम की हालत में हर हड्डी की दिशा
      const J = m.J, B = m.rest = {}; m.len = {}; m.id = Object.fromEntries(m.bones.map((n, i) => [n, i]));
      for (const s of ['Left', 'Right']) { for (const [x, y, z] of [['Arm', 'ForeArm', 'Hand'], ['UpLeg', 'Leg', 'Foot']]) { const A = J[s + x], C = J[s + y], E = J[s + z], pole = C.clone().sub(A.clone().add(E).multiplyScalar(.5)); B[s + x] = basis(new Q(), C.clone().sub(A), pole).invert(); B[s + y] = basis(new Q(), E.clone().sub(C), pole).invert(); m.len[s + x] = A.distanceTo(C) * MS; m.len[s + y] = C.distanceTo(E) * MS; } const g = m.grip[s]; B[s + 'Hand'] = basis(new Q(), g.f, g.k).invert(); g.at = g.f.clone().multiplyScalar(.085).addScaledVector(g.palm, .034).multiplyScalar(MS); }
    }
  }
  // सतह बनाना: f(u, v) -> [x, y, z]
  const grid = (f, nu, nv, col, flip) => { const g = new T.PlaneGeometry(1, 1, nu, nv), P = g.attributes.position, U = g.attributes.uv; for (let i = 0; i < P.count; i++) P.setXYZ(i, ...f(U.getX(i), U.getY(i))); if (flip) { const x = g.index.array; for (let i = 0; i < x.length; i += 3) [x[i], x[i + 1]] = [x[i + 1], x[i]]; } g.computeVertexNormals(); return g; };
  const cap3 = (r, l) => new T.CapsuleGeometry(r, l, 4, 10);
  /* किट: पैड, दस्ताने, हेलमेट, टोपी। हर टुकड़ा एक हड्डी से बँधा है। */
  const GEAR = {
    pads(m, put, strap = '#0e7c86') { for (const s of ['Left', 'Right']) { const L = new Lump(), top = .155, bot = -.395, R0 = (v) => .083 + .012 * Math.sin(v * 3.1) + (v > .72 ? .012 : 0);
      const sf = (th) => (u, v) => { const an = (u - .5) * 3.05, y = bot + (top - bot) * v, knee = v > .66 && v < .84, rib = knee ? Math.abs(Math.sin((v - .66) / .18 * Math.PI * 3)) * .013 : Math.pow(Math.abs(Math.cos(an * 3.1)), .6) * .012, r = R0(v) + th * (.012 + rib) * (Math.abs(u - .5) > .47 ? .3 : 1), w = v > .84 ? 1 - (v - .84) * 1.5 : 1; return [Math.sin(an * w) * r * .98, y, Math.cos(an * w) * r + .004]; };
      L.add(grid(sf(1), 60, 48), 0, { paint: (x, y, z) => { const v = (y - bot) / (top - bot), an = Math.atan2(x, z), k = v > .66 && v < .84 ? Math.abs(Math.sin((v - .66) / .18 * Math.PI * 3)) : Math.pow(Math.abs(Math.cos(an * 3.1)), .6), q = .72 + .28 * Math.min(1, k * 1.5); const d = Math.max(0, (.3 - v) / .3) * (.5 + .5 * Math.sin(x * 71 + y * 53) * Math.sin(z * 67 - y * 31)) * .3, n = .97 + .03 * Math.sin(y * 420); return `rgb(${(244 * q * (1 - d * .45)) * n | 0},${(240 * q * (1 - d * .7)) * n | 0},${(229 * q * (1 - d * 1.1)) * n | 0})`; } }).add(grid(sf(0), 14, 6, 0, true), '#cfc9b8'); for (const y of [-.31, -.17, -.03]) L.add(new T.TorusGeometry(.081, .009, 5, 18, 3.4), strap, { at: [0, y, .002], rot: [Math.PI / 2, 0, Math.PI - .13 ], sc: [1, 1, 1.5] }); put(s + 'Leg', L); } },
    helmet(m, put, C = '#0c5a68', C2 = '#0a3f4a') { const L = new Lump(), lim = a => { const k = Math.abs(a); return k < .85 ? 1.18 : k < 1.25 ? 1.18 + (k - .85) / .4 * .78 : k < 2.2 ? 1.96 : 1.96 - (k - 2.2) * .14; }, sh = (e) => (u, v) => { const an = (u - .5) * 6.2832, th = v * lim(an), r = 1 + e; return [Math.sin(an) * Math.sin(th) * .0975 * r, .118 + Math.cos(th) * .121 * r, Math.cos(an) * Math.sin(th) * .121 * r + .012]; };
      L.add(grid(sh(0), 54, 18), C).add(grid(sh(-.045), 40, 10, 0, true), '#1b1c20').add(grid((u, v) => { const an = (u - .5) * 2.1, r = .1 + v * .066; return [Math.sin(an) * r * .93, .158 - v * v * .022 - (1 - Math.cos(an)) * .02, Math.cos(an) * r * 1.13 + .016]; }, 22, 6), C).add(grid((u, v) => { const an = (u - .5) * 2.1, r = .1 + v * .066; return [Math.sin(an) * r * .93, .152 - v * v * .022 - (1 - Math.cos(an)) * .02, Math.cos(an) * r * 1.13 + .016]; }, 22, 4, 0, true), C2);
      for (const y of [.108, .083, .058, .033]) L.add(new T.TubeGeometry(new T.CatmullRomCurve3([...Array(9)].map((_, i) => { const an = (i / 8 - .5) * 2.75; return new V(Math.sin(an) * .108, y - .004 * Math.cos(an), Math.cos(an) * .142 + .012); })), 26, .0032, 5), '#aab0b4'); for (const x of [-.055, .055]) L.add(new T.TubeGeometry(new T.CatmullRomCurve3([new V(x, .15, .147), new V(x, .1, .143), new V(x, .03, .139)]), 8, .0032, 5), '#aab0b4'); L.add(ball(.011, 8, 6), '#ffc52e', { at: [0, .24, .01], sc: [1, .5, 1] }).add(new T.SphereGeometry(.02, 12, 8), '#ffc52e', { at: [0, .182, .118], sc: [1, .8, .35] }); put('Head', L, true, true); },
    // टोपी सिर की असली नाप (m.sk) पर बैठती है: छह फाँकें, सिलाई, आगे मुड़ा हुआ छज्जा
    cap(m, put, col = '#1b2238') { const L = new Lump(), sk = m.sk, R = (an, th) => { let a = (an / 6.2832 + .5) * 24, t = Math.max(0, Math.min(7.999, (th - .02) / 1.98 * 8)); a = ((a % 24) + 24) % 24; const i = a | 0, j = t | 0, f = a - i, g = t - j, q = (x, y) => sk[y * 24 + x % 24]; return (q(i, j) * (1 - f) + q(i + 1, j) * f) * (1 - g) + (q(i, j + 1) * (1 - f) + q(i + 1, j + 1) * f) * g; }, C0 = new T.Color(col), rgb = k => '#' + C0.clone().multiplyScalar(k).getHexString();
      const sm = (an, th) => (R(an, th) * 2 + R(an - .3, th) + R(an + .3, th) + R(an, th - .25) + R(an, th + .25)) / 6, lim = an => 1.42 + .22 * (1 - Math.cos(an)) * .5, pt = (u, v, e) => { const an = (u - .5) * 6.2832, th = Math.max(.001, v * lim(an)), front = Math.max(0, Math.cos(an)), r = sm(an, th) + .0085 + e + .009 * front * Math.sin(th) * Math.sin(Math.min(1, v * 1.25) * 3.14) - .0016 * Math.pow(Math.abs(Math.cos(an * 3)), 30); return [Math.sin(an) * Math.sin(th) * r, .116 + Math.cos(th) * r, Math.cos(an) * Math.sin(th) * r + .006]; };
      const seam = (x, z) => .82 + .18 * Math.min(1, Math.abs(Math.sin(Math.atan2(x, z) * 3 + Math.PI / 2)) * 14);
      L.add(grid((u, v) => pt(u, v, 0), 72, 16), 0, { paint: (x, y, z) => rgb((y > .225 ? 1 : seam(x, z)) * (y < .108 ? .86 : 1)) }).add(grid((u, v) => pt(u, .8 + v * .2, -.006), 48, 2, 0, true), rgb(.5));
      const br = e => (u, v) => { const an = (u - .5) * 2.05, b0 = pt(.5 + an / 6.2832, 1, 0), w = Math.cos(an * .76), o = v * .072 * Math.pow(Math.max(0, w), .55); return [b0[0] * (1 + v * .10), b0[1] - .002 - e - v * .014 * w - Math.pow(Math.abs(u - .5) * 2, 2) * .016 * v, b0[2] + o]; };
      L.add(grid(br(0), 26, 8), 0, { paint: (x, y, z) => rgb(.93 + .07 * Math.sign(Math.sin(z * 900))) }).add(grid(br(.0045), 26, 5, 0, true), rgb(.42)); L.add(ball(.008, 10, 8), rgb(.9), { at: [0, pt(.5, 0, 0)[1] + .001, .006], sc: [1, .55, 1] }); L.add(new T.CircleGeometry(.0165, 20), '#ffc52e', { at: [0, pt(.5, .66, 0)[1], pt(.5, .66, 0)[2] + .0035], rot: [-.42, 0, 0] }).add(new T.CircleGeometry(.0118, 20), rgb(.75), { at: [0, pt(.5, .66, 0)[1] + .0006, pt(.5, .66, 0)[2] + .0048], rot: [-.42, 0, 0] }); put('Head', L, true); },
    gloves(m, put, col = '#f3f0e6', roll = '#0e7c86') { for (const s of ['Left', 'Right']) { const g = m.grip[s], L = new Lump(), k = g.k, o = new T.Object3D(); const C = g.f.clone().multiplyScalar(.072).addScaledVector(g.palm, .03); for (let i = 0; i < 4; i++) for (let n = 0; n < 4; n++) { const th = -.35 + n * .62, d = g.palm.clone().multiplyScalar(-Math.cos(th)).addScaledVector(g.f, Math.sin(th)), t = g.palm.clone().multiplyScalar(Math.sin(th)).addScaledVector(g.f, Math.cos(th)), p = C.clone().addScaledVector(k, .034 - i * .0225).addScaledVector(d, .05); o.up.copy(k); o.quaternion.setFromUnitVectors(new V(0, 1, 0), t); const e = new T.Euler().setFromQuaternion(o.quaternion); L.add(cap3(.0125, .014), n % 2 ? roll : col, { at: p.toArray(), rot: [e.x, e.y, e.z] }); }
        o.quaternion.setFromUnitVectors(new V(0, 1, 0), g.f); const e = new T.Euler().setFromQuaternion(o.quaternion); L.add(new T.CylinderGeometry(.042, .046, .06, 16, 1, true), col, { at: g.f.clone().multiplyScalar(-.012).toArray(), rot: [e.x, e.y, e.z] }).add(new T.TorusGeometry(.0455, .005, 5, 16), roll, { at: g.f.clone().multiplyScalar(-.04).toArray(), rot: [e.x + Math.PI / 2, e.y, e.z] }); put(s + 'Hand', L, true); } },
  };
  // मॉडल + किट + रंग = एक ज्योमेट्री
  function geometry(model, lod, gear = [], tint) {
    const key = [model, lod, gear.map(g => [].concat(g).join(':')), tint].join('|'); if (geoms[key]) return geoms[key];
    const m = bank[model], D = m.data[lod], n = D.K.length, P = [D.P.slice()], N = [D.N], U = [D.U.slice()], J = [D.J], W = [D.W], C = [Float32Array.from({ length: n * 3 }, (_, i) => { const a = D.A[i / 3 | 0]; return (i % 3 ? .34 : .40) + (i % 3 ? .66 : .60) * a; })], I = D.I; let at = n; const I2 = []; const names = gear.map(g => [].concat(g)[0]), tt = tint ? tint.split('/') : [], tc = tint && new T.Color(tt[0]), t2 = tt[1] && new T.Color(tt[1]), gl = gear.map(g => [].concat(g)).find(g => g[0] === 'gloves'), gc = gl && new T.Color(gl[1] || '#f3f0e6');
    for (let i = 0; i < n; i++) { const u = D.U[i * 2], v = D.U[i * 2 + 1]; const k1 = D.K[i] === 1; if (k1 && model !== 'ump') for (let q = 0; q < 3; q++) P[0][i * 3 + q] += D.N[i * 3 + q] * (v < .41 ? .0055 : -.001); if (k1 && tc && v < .41) { C[0][i * 3] *= tc.r; C[0][i * 3 + 1] *= tc.g; C[0][i * 3 + 2] *= tc.b; } else if (k1 && t2 && v >= .41) { C[0][i * 3] *= t2.r; C[0][i * 3 + 1] *= t2.g; C[0][i * 3 + 2] *= t2.b; } if (gl && D.K[i] === 0 && (D.J[i * 4] === m.id.LeftHand || D.J[i * 4] === m.id.RightHand) && D.W[i * 4] > .5) { for (let q = 0; q < 3; q++) P[0][i * 3 + q] += D.N[i * 3 + q] * .0075; U[0].set(WHITE, i * 2); C[0].set([gc.r, gc.g, gc.b], i * 3); } }
    // टोपी या हेलमेट के अंदर के बाल और खोपड़ी हटाना, ताकि कुछ बाहर न निकले
    const lid = names.includes('cap') || names.includes('helmet'), hy = m.J.Head.y, hz = m.J.Head.z, up = i => D.K[i] === 5 && D.P[i * 3 + 1] - hy > .098 + Math.max(0, D.P[i * 3 + 2] - hz) * .16; for (let i = 0; i < I.length; i += 3) if (!lid || !(up(I[i]) || up(I[i + 1]) || up(I[i + 2]))) I2.push(I[i], I[i + 1], I[i + 2]);
    const put = (bone, L, raw, gloss) => { const k = L.p.length / 3, p = new Float32Array(L.p), nn = new Float32Array(L.n), q = raw ? q0 : m.rest[bone].clone().invert(), o = m.J[bone], j = new Uint8Array(k * 4), w = new Float32Array(k * 4), u = new Float32Array(k * 2); for (let i = 0; i < k; i++) { d.fromArray(p, i * 3).multiplyScalar(raw ? 1 : 1 / MS).applyQuaternion(q).add(o).toArray(p, i * 3); d.fromArray(nn, i * 3).applyQuaternion(q).toArray(nn, i * 3); j[i * 4] = m.id[bone]; w[i * 4] = 1; u.set(gloss ? GLOSS : WHITE, i * 2); I2.push(at + i); } at += k; P.push(p); N.push(nn); U.push(u); J.push(j); W.push(w); C.push(new Float32Array(L.c)); };
    for (const g of gear) { const [k, ...r] = [].concat(g); if (lod < 2) GEAR[k](m, put, ...r); }
    const join = (A, X) => { const o = new X(A.reduce((s, x) => s + x.length, 0)); let i = 0; for (const x of A) { o.set(x, i); i += x.length; } return o; }, g = new T.BufferGeometry(), F = Float32Array; g.setAttribute('position', new T.BufferAttribute(join(P, F), 3)); g.setAttribute('normal', new T.BufferAttribute(join(N, F), 3)); g.setAttribute('uv', new T.BufferAttribute(join(U, F), 2)); g.setAttribute('color', new T.BufferAttribute(join(C, F), 3)); g.setAttribute('skinIndex', new T.BufferAttribute(join(J, Uint8Array), 4)); g.setAttribute('skinWeight', new T.BufferAttribute(join(W, F), 4)); g.setIndex(I2); return geoms[key] = g;
  }
  /* हर आदमी की चमड़ी (s_*) और वर्दी (c_*) अलग तस्वीर है; कपड़े का u 1 से 2 तक है।
     चमड़ी में किनारों पर हल्की लाली, कपड़े पर रोएँ की हल्की चमक, हेलमेट पर आसमान की परछाईं। */
  const mats = {}, light = { sky: { value: new T.Color('#9fc0e6') }, gnd: { value: new T.Color('#8a6a48') } }; const skinMat = (k, who = 'f1') => mats[k + who] || (mats[k + who] = (() => { const m = new T.MeshStandardMaterial({ map: tex['s_' + who], normalMap: tex[who === 'ump' ? 'folds_u' : 'folds'], normalScale: new T.Vector2(1.5, -1.5), vertexColors: true, alphaTest: .42, roughness: .85, side: T.DoubleSide, shadowSide: T.BackSide });
    m.onBeforeCompile = s => { s.uniforms.uCloth = { value: tex['c_' + k] }; s.uniforms.uSky = light.sky; s.uniforms.uGnd = light.gnd; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uCloth;uniform vec3 uSky,uGnd;')
      .replace('#include <map_fragment>', 'vec4 sA=texture2D(map,vMapUv),sB=texture2D(uCloth,vMapUv-vec2(1.,0.));float isC=step(1.,vMapUv.x);diffuseColor*=mix(sA,vec4(sB.rgb,1.),isC);')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=.88;float isS=0.,isG=0.;if(vMapUv.x<1.){if(vMapUv.x<.5){roughnessFactor=.52;isS=1.;}else if(vMapUv.y<.5)roughnessFactor=.6;else if(vMapUv.y<.75)roughnessFactor=vMapUv.x<.75?.55:.9;else if(vMapUv.x<.625&&vMapUv.y<.875)roughnessFactor=.14;else if(vMapUv.x>.875){roughnessFactor=.3;isG=1.;}else roughnessFactor=.8;}')
      .replace('#include <normal_fragment_maps>', s.fragmentShader.includes('#include <normal_fragment_maps>') ? T.ShaderChunk.normal_fragment_maps.replace('mapN.xy *= normalScale;', 'mapN.xy *= normalScale*isC;') : '')
      .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n{vec3 vd=normalize(vViewPosition);float nv=saturate(dot(normal,vd)),fr=pow(1.-nv,3.);vec3 up=(viewMatrix*vec4(0.,1.,0.,0.)).xyz;reflectedLight.indirectDiffuse+=diffuseColor.rgb*fr*(isS*vec3(.34,.15,.09)+isC*.22)*(uSky+.25);if(isG>.5){vec3 rf=reflect(-vd,normal);reflectedLight.indirectSpecular+=mix(uGnd*.5,uSky,smoothstep(-.12,.2,dot(rf,up)))*(.018+.34*fr);}}'); }; return m; })());

  const qT = new Q(), qH = new Q(), qI = new Q(), KN = new V(), H1 = new V(), H2 = new V(), H3 = new V(), H4 = new V();
  class Person {
    constructor({ m = 'f1', tex: t = 'red1', gear = [], tint } = {}, size = 1) {
      const B = this.m = bank[m], g = this.g = new T.Group(); this.bones = B.bones.map(() => { const b = new T.Bone(); b.scale.setScalar(MS); g.add(b); return b; }); this.b = Object.fromEntries(B.bones.map((n, i) => [n, this.bones[i]]));
      const sk = new T.Skeleton(this.bones, B.bones.map(n => new T.Matrix4().makeTranslation(-B.J[n].x, -B.J[n].y, -B.J[n].z))); this.lods = [0, 1].map(l => { const x = new T.SkinnedMesh(geometry(m, l, gear, tint), skinMat(t, m)); x.bind(sk, new T.Matrix4()); x.castShadow = x.receiveShadow = true; x.frustumCulled = false; x.visible = l === 1; g.add(x); return x; }); this.near = false;
      g.scale.setScalar(size); this.size = size; this.x = this.z = this.yaw = this.y = 0; this.look = null; this.hq = new Q(); this.pose = POSE.stand(); this.hand = [new V(), new V()]; this.head = this.b.Head; this.spec = { m, t, gear, tint }; this.first = true;
    }
    // दूसरी टीम के कपड़े और किट पहनाना
    wear({ tex: t, gear = [], tint }) { const m = this.spec.m; this.lods.forEach((x, l) => { x.geometry = geometry(m, l, gear, tint); x.material = skinMat(t, m); }); this.spec = { m, t, gear, tint }; }
    detail(near) { if (near !== this.near) { this.near = near; this.lods[0].visible = near; this.lods[1].visible = !near; } }
    // एक हड्डी से अगली हड्डी की जगह
    next(from, to) { const A = this.b[from], J = this.m.J; return this.b[to].position.copy(J[to]).sub(J[from]).multiplyScalar(MS).applyQuaternion(A.quaternion).add(A.position); }
    // दो हड्डियों वाला अंग (जाँघ+पिंडली या बाँह+कलाई) मोड़कर to तक पहुँचाना
    limb(n1, n2, n3, to, pole) {
      const l1 = this.m.len[n1], l2 = this.m.len[n2], A = this.b[n1].position; d.subVectors(to, A); let L = d.length(); const mx = (l1 + l2) * .9985; if (L > mx) L = mx; if (L < .1) L = .1; d.normalize(); PO.copy(pole).addScaledVector(d, -pole.dot(d)).normalize();
      const x = Math.max(-l1, Math.min(l1, (l1 * l1 - l2 * l2 + L * L) / (2 * L))), h = Math.sqrt(Math.max(0, l1 * l1 - x * x)), K = this.b[n2].position.copy(A).addScaledVector(d, x).addScaledVector(PO, h), E = this.b[n3].position.copy(A).addScaledVector(d, L);
      KN.subVectors(K, A); H3.copy(PO); basis(this.b[n1].quaternion, KN, H3).multiply(this.m.rest[n1]); KN.subVectors(E, K); basis(this.b[n2].quaternion, KN, H3).multiply(this.m.rest[n2]); return E;
    }
    set(p) {
      this.pose = p; const g = this.g, b = this.b, m = this.m; g.position.set(this.x, this.y, this.z); g.rotation.set(0, this.yaw, 0); /* तीनों कोण: रीप्ले quaternion से घुमाता है, सिर्फ़ y बदलने पर बाक़ी दो उलटे रह जाते थे */
      qT.setFromEuler(E.set(p.lean[0], p.twist, p.lean[1], 'YXZ')); qI.identity();
      b.Hips.quaternion.slerpQuaternions(qI, qT, .42); b.Hips.position.set(0, .03, 0).applyQuaternion(b.Hips.quaternion).add(H1.fromArray(p.hip));
      let prev = 'Hips'; for (const [n, k] of [['Spine', .6], ['Spine1', .82], ['Spine2', 1]]) { this.next(prev, n); b[n].quaternion.slerpQuaternions(qI, qT, k); prev = n; }
      this.next('Spine2', 'Neck');
      if (this.look) { c.copy(this.look); g.updateMatrixWorld(); g.worldToLocal(c); c.sub(b.Neck.position); const ya = Math.atan2(c.x, c.z), dy = Math.max(-1.35, Math.min(1.35, Math.atan2(Math.sin(ya - p.twist), Math.cos(ya - p.twist)))), pi = Math.max(-.6, Math.min(.7, -Math.atan2(c.y - .1, Math.hypot(c.x, c.z)))); qH.setFromEuler(E.set(pi, p.twist + dy, 0, 'YXZ')); }
      else qH.setFromEuler(E.set(p.lean[0] * .35 + (p.nod || 0), p.twist, p.lean[1] * .4, 'YXZ'));
      this.hq.slerp(qH, this.first ? 1 : .2); this.first = false; b.Neck.quaternion.slerpQuaternions(qT, this.hq, .45); this.next('Neck', 'Head'); b.Head.quaternion.copy(this.hq);
      for (const i of [0, 1]) {
        const s = i ? -1 : 1, S = i ? 'Right' : 'Left', G = H4.fromArray(p.hands[i]);
        // हाथ ऊपर या आगे जाए तो कंधा भी साथ उठता है
        this.next('Spine2', S + 'Shoulder'); H1.copy(G).sub(b[S + 'Shoulder'].position).normalize().applyQuaternion(qH.copy(qT).invert()); b[S + 'Shoulder'].quaternion.copy(qT).multiply(qH.setFromEuler(E.set(0, -s * Math.max(0, H1.z) * .3, s * Math.max(-.12, H1.y * .5 + .05), 'YXZ'))); this.next(S + 'Shoulder', S + 'Arm');
        const el = p.elbow ? H2.fromArray(p.elbow[i]) : H2.copy(EL[i]).applyAxisAngle(UP, p.twist), hb = b[S + 'Hand'], gr = m.grip[S];
        if (p.grip) { // बल्ला पकड़ना: मुट्ठी हत्थे के चारों ओर, कलाई उसके हिसाब से
          const D = H1.fromArray(p.grip).normalize(); PT[0].copy(G); for (let n = 0; n < 3; n++) { this.limb(S + 'Arm', S + 'ForeArm', S + 'Hand', PT[0], el); PT[1].subVectors(hb.position, b[S + 'ForeArm'].position); PT[1].addScaledVector(D, -PT[1].dot(D) * .75).normalize(); PT[2].copy(D).addScaledVector(PT[1], -D.dot(PT[1])); basis(hb.quaternion, PT[1], PT[2]).multiply(m.rest[S + 'Hand']); PT[0].copy(gr.at).applyQuaternion(hb.quaternion).negate().add(G); } this.limb(S + 'Arm', S + 'ForeArm', S + 'Hand', PT[0], el); this.hand[i].copy(gr.at).applyQuaternion(hb.quaternion).add(hb.position);
        } else { this.limb(S + 'Arm', S + 'ForeArm', S + 'Hand', G, el); hb.quaternion.copy(b[S + 'ForeArm'].quaternion); this.hand[i].copy(gr.at).applyQuaternion(hb.quaternion).add(hb.position); }
        this.next('Hips', S + 'UpLeg'); const f = p.feet[i]; this.limb(S + 'UpLeg', S + 'Leg', S + 'Foot', PT[1].set(f[0], f[1], f[2]), PT[2].copy(KNEE).applyAxisAngle(UP, f[3] || 0)); b[S + 'Foot'].quaternion.setFromEuler(E.set(f[4] || 0, f[3] || 0, 0, 'YXZ'));
      }
    }
    handWorld(i, out) { return out.copy(this.hand[i]).multiplyScalar(this.size).applyAxisAngle(UP, this.yaw).add(PT[3].set(this.x, this.y, this.z)); }
    // ठहरी हुई मूर्ति (दर्शकों के लिए)
    bake(lod) { const { m, gear, tint } = this.spec, G = geometry(m, lod, gear, tint), n = G.attributes.position.count, P = new Float32Array(n * 3), N = new Float32Array(n * 3), X = this.bones.map((b, i) => { b.updateMatrix(); const o = this.m.J[this.m.bones[i]]; return b.matrix.clone().multiply(new T.Matrix4().makeTranslation(-o.x, -o.y, -o.z)).premultiply(new T.Matrix4().makeScale(this.size, this.size, this.size)); }), p = G.attributes.position.array, nn = G.attributes.normal.array, J = G.attributes.skinIndex.array, w = G.attributes.skinWeight.array; for (let i = 0; i < n; i++) { for (let k = 0; k < 4; k++) { const W = w[i * 4 + k]; if (!W) continue; const Y = X[J[i * 4 + k]]; d.fromArray(p, i * 3).applyMatrix4(Y); P[i * 3] += d.x * W; P[i * 3 + 1] += d.y * W; P[i * 3 + 2] += d.z * W; d.fromArray(nn, i * 3).transformDirection(Y); N[i * 3] += d.x * W; N[i * 3 + 1] += d.y * W; N[i * 3 + 2] += d.z * W; } } const o = new T.BufferGeometry(); o.setAttribute('position', new T.BufferAttribute(P, 3)); o.setAttribute('normal', new T.BufferAttribute(N, 3)); o.setAttribute('uv', G.attributes.uv); o.setAttribute('color', G.attributes.color); o.setIndex(G.index); return o; }
  }
  const PT = [new V(), new V(), new V(), new V()], UP = new V(0, 1, 0), S = Math.sin, C = Math.cos;

  const POSE = {
    stand: (t = 0) => ({ hip: [0, .855 + S(t * 1.7) * .004, 0], lean: [.03, 0], twist: S(t * .5) * .05, hands: [[.25, .74, .07], [-.25, .74, .07]], feet: [[.115, .07, .0, .22], [-.115, .07, 0, -.22]] }),
    waist: (t = 0) => ({ hip: [.02, .85, 0], lean: [.03, 0], twist: S(t * .4) * .1, hands: [[.19, .93, .09], [-.19, .93, .09]], feet: [[.15, .07, .02, .3], [-.13, .07, 0, -.3]] }),
    ready: (t = 0) => ({ hip: [0, .64 + S(t * 3) * .012, -.16], lean: [.72, 0], twist: 0, hands: [[.15, .5, .34], [-.15, .5, .34]], feet: [[.25, .07, .02, .3], [-.25, .07, .02, -.3]] }),
    keep: (t = 0) => ({ hip: [0, .47 + S(t * 3) * .01, -.17], lean: [.62, 0], twist: 0, hands: [[.08, .34, .36], [-.08, .34, .36]], feet: [[.22, .07, .0, .5], [-.22, .07, .0, -.5]] }),
    run(ph, k = 1) {
      const leg = q => { const s = S(q), up = Math.max(0, C(q)); return [0, .07 + up * .27 * k, s * .42 * k - .04, 0, s < 0 ? (1 - up) * .5 * -s + up * .9 : -.22 * s]; }, l = leg(ph), r = leg(ph + Math.PI); l[0] = .07; r[0] = -.07;
      return { hip: [0, .82 + Math.abs(S(ph)) * .035 * k, 0], lean: [.1 + .16 * k, 0], twist: -S(ph) * .16 * k, hands: [[.2, .98 + S(-ph) * .1 * k, .13 - S(ph) * .3 * k], [-.2, .98 + S(ph) * .1 * k, .13 + S(ph) * .3 * k]], feet: [l, r] };
    },
    pick: () => ({ hip: [0, .55, -.2], lean: [1.15, 0], twist: 0, hands: [[.05, .13, .36], [-.05, .13, .36]], feet: [[.17, .07, .22, .1], [-.16, .1, -.28, -.1, .4]] }),
    throwA: () => ({ hip: [0, .82, -.06], lean: [-.12, -.05], twist: -.75, hands: [[.12, 1.45, .45], [-.42, 1.42, -.28]], feet: [[.1, .07, .34, 0], [-.12, .07, -.24, -.7]] }),
    throwB: () => ({ hip: [0, .8, .14], lean: [.4, .05], twist: .5, hands: [[.3, .95, -.02], [-.05, 1.35, .6]], feet: [[.1, .07, .34, 0], [-.1, .13, -.3, -.2, .7]] }),
    high: () => ({ hip: [0, .84, 0], lean: [-.12, 0], twist: 0, hands: [[.07, 1.72, .2], [-.07, 1.72, .2]], feet: [[.14, .07, .06], [-.14, .07, -.04]] }),
    cheer: t => ({ hip: [0, .84, 0], lean: [-.05, 0], twist: S(t * 6) * .12, hands: [[.26, 1.66 + S(t * 13) * .06, .1], [-.26, 1.66 + C(t * 12) * .06, .1]], feet: [[.15, .07, .02, .2], [-.15, .07, 0, -.2]] }),
    sad: () => ({ hip: [0, .84, 0], lean: [.12, 0], twist: 0, nod: .25, hands: [[.1, 1.5, .02], [-.1, 1.5, .02]], elbow: [[1, .2, .25], [-1, .2, .25]], feet: [[.13, .07, .02, .2], [-.13, .07, 0, -.2]] }),
    sit: (k = 0) => ({ hip: [0, .5, 0], lean: [.12 + k * .1, 0], twist: k * .3, hands: k > .5 ? [[.2, 1.2, .16], [-.2, 1.2, .16]] : [[.13, .56, .36], [-.13, .56, .36]], feet: [[.12, .07, .4, .1], [-.12, .07, .44, -.1]] }),
  };
  const mix = (p, q, k) => { if (k <= 0) return p; if (k >= 1) return q; const o = {}, L = (x, y) => typeof x === 'number' ? x + ((y ?? 0) - x) * k : x.map((v, i) => L(v, y[i] ?? 0)); for (const n in q) o[n] = p[n] === undefined ? q[n] : L(p[n], q[n]); return o; };
  const ease = k => k <= 0 ? 0 : k >= 1 ? 1 : k * k * (3 - 2 * k);
  // [[समय, pose], ...] के बीच का pose
  const keys = (list, t) => { if (t <= list[0][0]) return list[0][1]; for (let i = 1; i < list.length; i++) if (t < list[i][0]) return mix(list[i - 1][1], list[i][1], ease((t - list[i - 1][0]) / (list[i][0] - list[i - 1][0]))); return list[list.length - 1][1]; };
  return { Person, POSE, mix, ease, keys, Lump, lathe, ball, load, print, skinMat, mat, light };
})();
