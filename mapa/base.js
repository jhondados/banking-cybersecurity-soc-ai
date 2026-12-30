// Ajudas de tela: formatos, dica e gráficos em SVG sem biblioteca externa
export const $ = (s, r = document) => r.querySelector(s);
export const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
export const num = (v, d = 0) => v == null || Number.isNaN(v) ? 'sem dado' : v.toLocaleString('pt-BR', { minimumFractionDigits: d, maximumFractionDigits: d });
const um = (v) => num(v, 1).replace(/,0$/, '');
export const curto = (v) => { const a = Math.abs(v); return a >= 1e12 ? num(v / 1e12, 2) + ' tri' : a >= 1e9 ? um(v / 1e9) + ' bi' : a >= 1e6 ? um(v / 1e6) + ' mi' : a >= 1e4 ? num(v / 1e3, 0) + ' mil' : num(v, a < 10 && v % 1 ? 1 : 0); };
export const reais = (v) => 'R$ ' + curto(v);
export const pct = (v, d = 1) => (Number.isFinite(v) ? num(100 * v, d) + '%' : 'sem dado');
export const sinal = (v, d = 0) => { if (!Number.isFinite(v)) return 'sem dado'; const t = num(Math.abs(100 * v), d); return (/[1-9]/.test(t) ? (v > 0 ? '+' : '−') : '') + t + '%'; };
export const MES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
export const MESES = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'];
export const cal = { ano: 2024 };
/** Meses contados de janeiro do primeiro ano. Negativo é antes. */
export const nomeMes = (m) => `${MES[((m % 12) + 12) % 12]} de ${cal.ano + Math.floor(m / 12)}`;
export const mesCurto = (m) => `${MES[((m % 12) + 12) % 12]} ${(cal.ano + Math.floor(m / 12)) % 100}`;
export function el(tag, at = {}, ...f) { const e = document.createElement(tag); for (const [k, v] of Object.entries(at)) k.startsWith('on') ? e.addEventListener(k.slice(2), v) : k === 'html' ? (e.innerHTML = v) : v != null && v !== false && e.setAttribute(k, v === true ? '' : v); e.append(...f.flat().filter((x) => x != null)); return e; }
export function mostraDica(d, quadro, ev, html) {
  if (!html) { d.hidden = true; return; }
  d.innerHTML = html; d.hidden = false; const r = quadro.getBoundingClientRect(), w = d.offsetWidth, h = d.offsetHeight; let x = ev.clientX - r.left + 16, y = ev.clientY - r.top + 16;
  if (x + w > r.width - 8) x = Math.max(6, ev.clientX - r.left - w - 14); if (y + h > r.height - 8) y = Math.max(6, ev.clientY - r.top - h - 14); d.style.left = x + 'px'; d.style.top = y + 'px';
}
const passoBom = (m) => { const p = 10 ** Math.floor(Math.log10(m)); return [1, 2, 2.5, 5, 10].map((k) => k * p).find((k) => k >= m); };
/** Linhas com faixa opcional e leitura ao passar o mouse. series: {nome, cor, v:[...], de, traco}; faixa: {de, baixo, alto} */
export function linhas({ series, faixa, n, rot, fmt = curto, alt = 300, larg = 860, marcos = [], alvo, ini = 0 }) {
  if (innerWidth < 641) { larg = 430; alt = 300; rot = rot.filter((_, i) => i % 2 === 0); }
  const W = larg, H = alt, E = 58, D = 118, T = 16, B = 30, max = Math.max(...series.flatMap((s) => s.v), ...(faixa ? faixa.alto : [])) || 1, p = passoBom(max / 4), topo = Math.ceil(max / p) * p;
  const X = (i) => E + ((W - E - D) * i) / (n - 1), Y = (v) => H - B - ((H - B - T) * v) / topo; let s = '';
  for (let v = 0; v <= topo + 1e-9; v += p) s += `<line class="g" x1="${E}" x2="${W - D}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${E - 9}" y="${Y(v) + 4}" text-anchor="end">${fmt(v)}</text>`;
  for (const [i, t] of rot) s += `<text x="${X(i)}" y="${H - 8}" text-anchor="middle">${t}</text>`;
  if (faixa) s += `<path d="M${faixa.alto.map((v, i) => X(faixa.de + i) + ',' + Y(v)).join('L')}L${[...faixa.baixo].map((v, i) => X(faixa.de + i) + ',' + Y(v)).reverse().join('L')}Z" fill="#f47230" fill-opacity=".17"/>`;
  for (const [i, t] of marcos) s += `<line x1="${X(i)}" x2="${X(i)}" y1="${T}" y2="${H - B}" stroke="#94a1b8" stroke-dasharray="3 4"/><text x="${X(i) + 6}" y="${T + 8}">${t}</text>`;
  const fins = series.map((q) => ({ q, y: Y(q.v.at(-1)) })).sort((a, b) => a.y - b.y); fins.forEach((f, i) => { if (i && f.y - fins[i - 1].y < 17) f.y = fins[i - 1].y + 17; });
  for (const q of series) s += `<path d="M${[...q.v].map((v, i) => X((q.de || 0) + i).toFixed(1) + ',' + Y(v).toFixed(1)).join('L')}" fill="none" stroke="${q.cor}" stroke-width="2.4" stroke-linejoin="round" ${q.traco ? 'stroke-dasharray="6 5"' : ''}/>`;
  for (const { q, y } of fins) if (q.nome) s += `<text class="f" x="${X((q.de || 0) + q.v.length - 1) + 8}" y="${y + 4}">${esc(q.nome.length > 15 ? q.nome.slice(0, 14) + '…' : q.nome)}</text>`;
  const b = el('div', { class: 'quad', html: `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(alvo || 'Gráfico de linhas')}">${s}<g data-m></g></svg><div class="dica" hidden></div>` }), svg = $('svg', b), d = $('.dica', b);
  svg.addEventListener('pointermove', (ev) => {
    const r = svg.getBoundingClientRect(), i = Math.max(0, Math.min(n - 1, Math.round((((ev.clientX - r.left) * W) / r.width - E) / ((W - E - D) / (n - 1))))), L = series.filter((q) => i >= (q.de || 0) && i < (q.de || 0) + q.v.length);
    $('[data-m]', svg).innerHTML = `<line x1="${X(i)}" x2="${X(i)}" y1="${T}" y2="${H - B}" stroke="#475573" stroke-opacity=".5"/>` + L.map((q) => `<circle cx="${X(i)}" cy="${Y(q.v[i - (q.de || 0)])}" r="4.5" fill="${q.cor}" stroke="#fff" stroke-width="2"/>`).join('');
    const f = faixa && i >= faixa.de ? `<br>Faixa: ${fmt(faixa.baixo[i - faixa.de])} a ${fmt(faixa.alto[i - faixa.de])}` : ''; mostraDica(d, b, ev, `<b>${nomeMes(i + ini)}</b>` + L.map((q) => `${esc(q.dica || q.nome)}: ${fmt(q.v[i - (q.de || 0)])}`).join('<br>') + f);
  });
  svg.addEventListener('pointerleave', () => { d.hidden = true; $('[data-m]', svg).innerHTML = ''; });
  return b;
}
/** Barras horizontais: [nome, valor, texto, ao tocar, apagada] */
export function barras(L, max = Math.max(...L.map((l) => l[1]), 1e-9)) {
  const b = el('div', { class: 'barras' });
  for (const [n, v, t, f, ap] of L) b.append(f ? el('button', { type: 'button', onclick: f }, n) : el('b', { style: 'font-weight:600' }, n), el('i', { class: ap ? 'ap' : '', style: `width:${Math.max(.6, (100 * v) / max)}%` }), el('span', {}, t));
  return b;
}
