// node mapa/teste.mjs : confere os dados do mapa e mede a projeção em meses que ela não viu
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import assert from 'node:assert/strict';
import * as D from './dados.js';
const p = new URL('./dados/', import.meta.url), le = (n) => JSON.parse(readFileSync(new URL(n, p)));
const b = gunzipSync(readFileSync(new URL('golpes.bin.gz', p)));
D.monta(le('municipios.json'), le('golpes.json'), b.buffer.slice(b.byteOffset, b.byteOffset + b.length));
const med = le('medidas.json').brasil;
assert.equal(D.M.length, 5571); assert.equal(D.UF.size, 27);
assert.equal(D.M.reduce((s, m) => s + (m.pop22 || 0), 0), 203080756, 'total oficial do Censo 2022');
assert.equal(D.tent.reduce((a, v) => a + v, 0), med.tentativas, 'o mapa soma o mesmo que o Spark');
assert.equal(D.suc.reduce((a, v) => a + v, 0), med.sucessos);
const t = D.porMunicipio(D.tent, -1, 0, 35), mes = D.porMes(D.tent, D.BR.mun);
assert.equal(t.reduce((a, v) => a + v, 0), mes.reduce((a, v) => a + v, 0));
let g = 0; for (let j = 0; j < 6; j++) g += D.porMunicipio(D.tent, j, 5, 9).reduce((a, v) => a + v, 0);
assert.equal(g, D.porMunicipio(D.tent, -1, 5, 9).reduce((a, v) => a + v, 0));
const tx = D.taxaAjustada(t, 36); assert.ok(tx.every((v) => v > 0 && Number.isFinite(v)));
// a regra declarada: a taxa não depende do IDH, da renda nem da idade
const r = Object.fromEntries(['idhm', 'pib', 'idosos'].map((c) => { const f = D.M.filter((m) => m[c] != null); return [c, +D.correlacao(f.map((m) => m[c]), f.map((m) => tx[m.k])).toFixed(3)]; }));
console.log('correlação com a taxa', r); assert.ok(Math.abs(r.idhm) < .1);
// projeção: esconde os últimos 6 meses de cada estado e golpe
let dentro = 0, n = 0, e = 0, ei = 0, tot = 0;
for (const u of [...D.UF.values(), D.BR]) for (let j = -1; j < 6; j++) {
  const s = [...D.porMes(D.tent, u.mun, j)]; if (s.slice(0, 30).reduce((a, v) => a + v, 0) / 30 < 20) continue;
  const q = D.projeta(s.slice(0, 30), 6);
  for (let k = 0; k < 6; k++) { const v = s[30 + k]; n++; dentro += v >= q.baixo[k] && v <= q.alto[k]; e += Math.abs(v - q.media[k]) / Math.max(v, 1); ei += Math.abs(v - s[18 + k]) / Math.max(v, 1); }
}
console.log(`projeção: ${n} meses escondidos | dentro da faixa de 80%: ${(100 * dentro / n).toFixed(1)}% | erro médio ${(100 * e / n).toFixed(1)}% | repetir o ano anterior ${(100 * ei / n).toFixed(1)}%`);
assert.ok(dentro / n > .7 && dentro / n < .95); assert.ok(e < ei, 'a projeção precisa ganhar de repetir o ano anterior');
// Pix real do Banco Central
const c = gunzipSync(readFileSync(new URL('pix.bin.gz', p))), pj = le('pix.json');
D.montaPix(pj, c.buffer.slice(c.byteOffset, c.byteOffset + c.length));
assert.equal(D.pixV.reduce((a, v) => a + v, 0), pj.total_mil); assert.equal(pj.fraudes.valor.length, pj.fraudes.devolvido.length);
assert.ok(pj.fraudes.devolvido.every((v, i) => v <= pj.fraudes.valor[i]));
let nd = 0, nt = 0, er = 0, ea = 0;
for (const u of [...D.UF.values(), D.BR]) { const s = [...D.pixMes(u.mun)], q = D.projeta(s.slice(0, 30), 6); for (let k = 0; k < 6; k++) { const v = s[30 + k]; nt++; nd += v >= q.baixo[k] && v <= q.alto[k]; er += Math.abs(v - q.media[k]) / v; ea += Math.abs(v - s[18 + k]) / v; } }
console.log(`Pix real, estados e Brasil: dentro da faixa ${(100 * nd / nt).toFixed(1)}% | erro médio ${(100 * er / nt).toFixed(1)}% | repetir o ano anterior ${(100 * ea / nt).toFixed(1)}%`);
assert.equal((100 * er / nt).toFixed(1) + ' ' + (100 * ea / nt).toFixed(1), '1.9 12.8', 'o painel cita estes números');
console.log('ok');
