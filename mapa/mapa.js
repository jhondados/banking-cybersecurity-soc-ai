// Desenha os municípios em um canvas. Cada contorno vira um Path2D uma vez só; depois, pintar os 5.570 custa poucos milissegundos.
const KX = Math.cos((15 * Math.PI) / 180);

export function abreContornos(buf) {
  const [nc, nd] = new Int32Array(buf.slice(0, 8)), cab = new Int32Array(buf.slice(8, 8 + 4 * nc)), d = new Int16Array(buf.slice(8 + 4 * nc, 8 + 4 * nc + 2 * nd));
  const out = new Map(); let i = 0, j = 0;
  while (i < cab.length) {
    const cod = cab[i++], q = cab[i++], aneis = [], cx = [1e9, 1e9, -1e9, -1e9]; let maior = null, am = 0;
    for (let a = 0; a < q; a++) {
      const n = cab[i++]; let x = cab[i++], y = cab[i++]; const p = new Float32Array(2 * n); let area = 0;
      for (let k = 0; k < n; k++) {
        if (k) { x += d[j++]; y += d[j++]; }
        p[2 * k] = x * KX; p[2 * k + 1] = -y;
        if (k) area += p[2 * k - 2] * p[2 * k + 1] - p[2 * k] * p[2 * k - 1];
        cx[0] = Math.min(cx[0], p[2 * k]); cx[1] = Math.min(cx[1], p[2 * k + 1]); cx[2] = Math.max(cx[2], p[2 * k]); cx[3] = Math.max(cx[3], p[2 * k + 1]);
      }
      aneis.push(p); if (Math.abs(area) > am) { am = Math.abs(area); maior = p; }
    }
    const path = new Path2D(); let sx = 0, sy = 0;
    for (const p of aneis) { path.moveTo(p[0], p[1]); for (let k = 2; k < p.length; k += 2) path.lineTo(p[k], p[k + 1]); path.closePath(); }
    if (maior) for (let k = 0; k < maior.length; k += 2) { sx += maior[k]; sy += maior[k + 1]; }
    out.set(cod, { path, aneis, cx, c: maior ? [sx / (maior.length / 2), sy / (maior.length / 2)] : null });
  }
  return out;
}
const dentro = (g, x, y) => {
  if (x < g.cx[0] || x > g.cx[2] || y < g.cx[1] || y > g.cx[3]) return false;
  let d = false;
  for (const p of g.aneis) for (let i = 0, j = p.length - 2; i < p.length; j = i, i += 2) if (p[i + 1] > y !== p[j + 1] > y && x < ((p[j] - p[i]) * (y - p[i + 1])) / (p[j + 1] - p[i + 1]) + p[i]) d = !d;
  return d;
};

export function criaMapa({ cv, cp, mun, geo, geoUF, aoTocar, aoPassar }) {
  const g = cv.getContext('2d'), gp = cp.getContext('2d'), calmo = matchMedia('(prefers-reduced-motion:reduce)').matches;
  // ilhas oceânicas longe da costa não podem encolher o país inteiro na primeira tela
  const caixa = (cs) => cs.reduce((b, c) => [Math.min(b[0], c[0]), Math.min(b[1], c[1]), Math.max(b[2], c[2]), Math.max(b[3], c[3])], [1e9, 1e9, -1e9, -1e9]);
  const todos = mun.map((m) => geo.get(m.cod)).filter(Boolean), costa = -34.7 * 1000 * KX;
  const cxUF = new Map([...geoUF.keys()].map((u) => [u, caixa(mun.filter((m) => m.uf === u && geo.has(m.cod)).map((m) => { const c = geo.get(m.cod); return c.c[0] > costa ? null : [c.cx[0], c.cx[1], Math.min(c.cx[2], costa), c.cx[3]]; }).filter(Boolean))]));
  const cxBR = caixa([...cxUF.values()]);
  let W = 1, H = 1, dpr = 1, v = { x: 0, y: 0, e: 1 }, alvo = null, cor = [], sel = { uf: 0, k: -1 }, sobre = { uf: 0, k: -1 }, pulsos = [], quadro = 0, anim = 0;
  const enquadra = (b, f = .92) => { const e = Math.min((W * f) / (b[2] - b[0]), (H * f) / (b[3] - b[1])); return { e, x: W / 2 - (e * (b[0] + b[2])) / 2, y: H / 2 - (e * (b[1] + b[3])) / 2 }; };
  function pinta() {
    quadro = 0; g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H); g.setTransform(dpr * v.e, 0, 0, dpr * v.e, dpr * v.x, dpr * v.y);
    const x0 = -v.x / v.e, y0 = -v.y / v.e, x1 = (W - v.x) / v.e, y1 = (H - v.y) / v.e, perto = v.e > .045;
    g.lineJoin = 'round';
    for (let k = 0; k < mun.length; k++) {
      const c = geo.get(mun[k].cod); if (!c || c.cx[2] < x0 || c.cx[0] > x1 || c.cx[3] < y0 || c.cx[1] > y1) continue;
      const longe = sel.uf && mun[k].uf !== sel.uf, tom = longe ? '#11295c' : cor[k] || '#12306b'; g.fillStyle = tom; g.fill(c.path);
      // o traço da mesma cor tampa as frestas do contorno simplificado
      g.lineWidth = (perto ? .7 : .5) / v.e; g.strokeStyle = perto && !longe ? '#081736' : tom; g.stroke(c.path);
    }
    g.globalAlpha = 1; g.lineWidth = 1.1 / v.e; g.strokeStyle = '#e4f1ffb0'; for (const u of geoUF.values()) g.stroke(u.path);
    const realce = (p, c, l) => { g.lineWidth = l / v.e; g.strokeStyle = c; g.stroke(p); };
    if (sobre.uf) realce(geoUF.get(sobre.uf).path, '#ffffff', 2.4);
    if (sobre.k >= 0 && geo.has(mun[sobre.k].cod)) realce(geo.get(mun[sobre.k].cod).path, '#ffffff', 2);
    if (sel.k >= 0 && geo.has(mun[sel.k].cod)) realce(geo.get(mun[sel.k].cod).path, '#ffb35c', 3);
  }
  const pede = () => { quadro ||= requestAnimationFrame(pinta); };
  function vai(d) {
    cancelAnimationFrame(anim); alvo = d; if (calmo || W < 2) { v = d; return pede(); }
    const a = v, t0 = performance.now(), T = 750;
    // a posição acompanha a escala, então existe um ponto parado na tela e o voo não balança
    const passo = (t) => {
      const p = Math.min(1, (t - t0) / T), s = p < .5 ? 4 * p ** 3 : 1 - (-2 * p + 2) ** 3 / 2, e = a.e * (d.e / a.e) ** s, q = Math.abs(d.e / a.e - 1) < 1e-3 ? s : (e - a.e) / (d.e - a.e);
      v = p === 1 ? d : { e, x: a.x + (d.x - a.x) * q, y: a.y + (d.y - a.y) * q }; pinta(); if (p < 1) anim = requestAnimationFrame(passo);
    };
    anim = requestAnimationFrame(passo);
  }
  // a cidade aparece com a vizinhança em volta: um quarto do quadro, sem passar do limite de aproximação
  const casa = () => { const c = sel.k >= 0 && geo.get(mun[sel.k].cod); if (!c) return enquadra(sel.uf ? cxUF.get(sel.uf) : cxBR, sel.uf ? .8 : .94); const uf = enquadra(cxUF.get(sel.uf), .8).e, e = Math.max(uf, Math.min(enquadra(c.cx, .26).e, uf * 5)), m = [(c.cx[0] + c.cx[2]) / 2, (c.cx[1] + c.cx[3]) / 2]; return { e, x: W / 2 - e * m[0], y: H / 2 - e * m[1] }; };
  function mede() { const r = cv.parentElement.getBoundingClientRect(); W = r.width; H = r.height; dpr = Math.min(2, devicePixelRatio || 1); for (const c of [cv, cp]) { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); } v = alvo = casa(); pinta(); }
  const acha = (ev) => { const r = cv.getBoundingClientRect(), x = (ev.clientX - r.left - v.x) / v.e, y = (ev.clientY - r.top - v.y) / v.e; for (let k = 0; k < mun.length; k++) { const c = geo.get(mun[k].cod); if (c && dentro(c, x, y)) return k; } return -1; };
  let ini = null, andou = false;
  cv.addEventListener('pointerdown', (e) => { andou = false; ini = e.pointerType === 'mouse' ? { x: e.clientX, y: e.clientY, v } : null; });
  addEventListener('pointerup', () => { ini = null; });
  cv.addEventListener('pointermove', (e) => {
    if (ini && Math.hypot(e.clientX - ini.x, e.clientY - ini.y) > 5) { andou = true; cancelAnimationFrame(anim); v = { ...ini.v, x: ini.v.x + e.clientX - ini.x, y: ini.v.y + e.clientY - ini.y }; aoPassar(-1, e); return pede(); }
    const k = acha(e), uf = k >= 0 && !sel.uf ? mun[k].uf : 0, n = { uf, k: k >= 0 && sel.uf && mun[k].uf === sel.uf ? k : -1 };
    if (n.uf !== sobre.uf || n.k !== sobre.k) { sobre = n; pede(); } aoPassar(k, e);
  });
  cv.addEventListener('pointerleave', (e) => { sobre = { uf: 0, k: -1 }; pede(); aoPassar(-1, e); });
  cv.addEventListener('click', (e) => { if (andou) return; const k = acha(e); if (k >= 0) aoTocar(k); });
  const zoom = (f, x = W / 2, y = H / 2) => { const e = Math.max(.004, Math.min(1.2, v.e * f)); vai({ e, x: x - ((x - v.x) * e) / v.e, y: y - ((y - v.y) * e) / v.e }); };
  cv.addEventListener('wheel', (e) => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); const r = cv.getBoundingClientRect(), f = Math.exp(-e.deltaY / 300), x = e.clientX - r.left, y = e.clientY - r.top, n = Math.max(.004, Math.min(1.2, v.e * f)); cancelAnimationFrame(anim); v = { e: n, x: x - ((x - v.x) * n) / v.e, y: y - ((y - v.y) * n) / v.e }; pede(); }, { passive: false });
  let ligado = false;
  function pulsa(t) {
    gp.setTransform(dpr, 0, 0, dpr, 0, 0); gp.clearRect(0, 0, W, H); pulsos = pulsos.filter((p) => t - p.t < 1100);
    for (const p of pulsos) { const c = geo.get(mun[p.k].cod); if (!c) continue; const q = Math.max(0, (t - p.t) / 1100), x = c.c[0] * v.e + v.x, y = c.c[1] * v.e + v.y; gp.globalAlpha = 1 - q; gp.strokeStyle = gp.fillStyle = p.deu ? '#ff8a4c' : '#c9ecff'; gp.lineWidth = p.deu ? 2.4 : 1.4; gp.beginPath(); gp.arc(x, y, 2 + (p.deu ? 24 : 13) * q, 0, 7); gp.stroke(); if (q < .4) { gp.beginPath(); gp.arc(x, y, p.deu ? 2.6 : 1.6, 0, 7); gp.fill(); } }
    if (pulsos.length) requestAnimationFrame(pulsa); else { ligado = false; gp.clearRect(0, 0, W, H); }
  }
  new ResizeObserver(mede).observe(cv.parentElement);
  return {
    cores(c) { cor = c; pede(); },
    vaiPara(uf, k) { const mudou = uf !== sel.uf || k !== sel.k; sel = { uf, k }; sobre = { uf: 0, k: -1 }; if (mudou) vai(casa()); else pede(); },
    aproxima: (f) => zoom(f), volta: () => vai(casa()),
    solta(l) { if (calmo) return; const t = performance.now(); pulsos.push(...l.map((p) => ({ ...p, t: t + Math.random() * 380 }))); if (!ligado) { ligado = true; requestAnimationFrame(pulsa); } },
  };
}
