// Carrega os dados e faz as contas. Este arquivo não mexe na tela, então o teste em Node usa as mesmas funções.
export const NG = 6, NM = 36;
export let M = [], UF = new Map(), BR = {}, GOLPES = [], origem = 'simulado', cli, tent, suc, perda;

export function monta(mun, golpes, bin) {
  const i = Object.fromEntries(mun.campos.map((c, k) => [c, k]));
  M = mun.linhas.map((l, k) => ({ k, cod: l[i.cod], nome: l[i.nome], uf: l[i.uf], regiaoImediata: l[i.regiao_imediata], pop: l[i.pop2026], pop22: l[i.pop2022], pib: l[i.pib_pessoa], idosos: l[i.idosos], idhm: l[i.idhm], idhmE: l[i.idhm_e], idhmR: l[i.idhm_r], idhmL: l[i.idhm_l] }));
  const n = new DataView(bin).getInt32(0, true), t = n * NG * NM;
  if (n !== M.length) throw Error('Os arquivos de dados não combinam.');
  cli = new Int32Array(bin.slice(12, 12 + 4 * n));
  const u = new Uint32Array(bin.slice(12 + 4 * n));
  tent = u.subarray(0, t); suc = u.subarray(t, 2 * t); perda = u.subarray(2 * t, 3 * t);
  GOLPES = golpes.golpes; origem = golpes.origem || 'simulado';
  UF = new Map(mun.estados.map(([id, sigla, nome, regiao, h, e, r, l]) => {
    const f = M.filter((m) => m.uf === id);
    return [id, { id, sigla, nome, regiao, mun: f.map((m) => m.k), idhm: h, idhmE: e, idhmR: r, idhmL: l, ...junta(f) }];
  }));
  const [h, e, r, l] = mun.brasil;
  BR = { nome: 'Brasil', mun: M.map((m) => m.k), idhm: h, idhmE: e, idhmR: r, idhmL: l, ...junta(M) };
}
// Pix real do Banco Central: quanto as pessoas de cada município pagaram, em milhares de reais por mês
export let PIX = null, pixV, pixP;
export function montaPix(j, bin) {
  const [n, nm] = new Int32Array(bin.slice(0, 8)); if (n !== M.length || nm !== NM) throw Error('O arquivo do Pix não combina com os municípios.');
  pixP = new Int32Array(bin.slice(8, 8 + 4 * n)); pixV = new Uint32Array(bin.slice(8 + 4 * n)); PIX = j;
  for (const m of M) { const s = pixV.subarray(m.k * NM, m.k * NM + NM), a = s.subarray(24).reduce((x, y) => x + y, 0), b = s.subarray(12, 24).reduce((x, y) => x + y, 0); m.pix = s.includes(0) && !a ? null : (1000 * a) / 12 / m.pop; m.pixCresce = s.subarray(12, 24).includes(0) ? null : a / b - 1; m.pixPes = (100 * pixP[m.k]) / m.pop; }
}
export function pixMes(lista) { const o = new Float64Array(NM); for (const k of lista) for (let i = 0; i < NM; i++) o[i] += pixV[k * NM + i]; return o; }
/** Pix de um grupo: soma primeiro e divide depois. */
export function pixGrupo(lista) {
  const s = pixMes(lista), a = s.slice(24).reduce((x, y) => x + y, 0), b = s.slice(12, 24).reduce((x, y) => x + y, 0), pop = lista.reduce((x, k) => x + M[k].pop, 0);
  return { ano: 1000 * a, pix: (1000 * a) / 12 / pop, pixCresce: a / b - 1, pixPes: (100 * soma(pixP, lista)) / pop };
}
// renda e idade de um grupo são médias pesadas pela população, e não a média das cidades
function junta(f) {
  const com = f.filter((m) => m.pop22 && m.pib != null), p = com.reduce((s, m) => s + m.pop22, 0);
  return { pop: f.reduce((s, m) => s + m.pop, 0), pib: Math.round(com.reduce((s, m) => s + m.pib * m.pop22, 0) / p), idosos: com.reduce((s, m) => s + m.idosos * m.pop22, 0) / p };
}

/** Soma por município, para um golpe (ou -1 para todos), do mês a até o mês b, incluindo os dois. */
export function porMunicipio(arr, g, a, b) {
  const out = new Float64Array(M.length), g0 = g < 0 ? 0 : g, g1 = g < 0 ? NG : g + 1;
  for (let k = 0; k < M.length; k++) for (let j = g0; j < g1; j++) { const o = (k * NG + j) * NM; let s = 0; for (let m = a; m <= b; m++) s += arr[o + m]; out[k] += s; }
  return out;
}
/** Soma por mês de uma lista de municípios. */
export function porMes(arr, lista, g = -1) {
  const out = new Float64Array(NM), g0 = g < 0 ? 0 : g, g1 = g < 0 ? NG : g + 1;
  for (const k of lista) for (let j = g0; j < g1; j++) { const o = (k * NG + j) * NM; for (let m = 0; m < NM; m++) out[m] += arr[o + m]; }
  return out;
}
export const soma = (v, lista) => { let s = 0; for (const k of lista) s += v[k]; return s; };

/** Taxa por mil clientes ao mês. Cidade pequena é puxada para a média do estado, porque um caso a mais mudaria tudo. */
export const PESO = 400;
export function taxaAjustada(t, meses) {
  const out = new Float64Array(M.length);
  for (const u of UF.values()) { const base = soma(t, u.mun) / Math.max(1, soma(cli, u.mun)); for (const k of u.mun) out[k] = (1000 / meses) * (t[k] + PESO * base) / (cli[k] + PESO); }
  return out;
}
export function correlacao(x, y) {
  const n = x.length; if (n < 3) return NaN;
  const mx = x.reduce((a, b) => a + b) / n, my = y.reduce((a, b) => a + b) / n; let a = 0, b = 0, c = 0;
  for (let i = 0; i < n; i++) { const p = x[i] - mx, q = y[i] - my; a += p * q; b += p * p; c += q * q; }
  return a / Math.sqrt(b * c);
}

/* Projeção: nível e tendência que perde força, multiplicados pelo costume de cada mês do ano. */
const AMORTECE = .92;
function ajusta(y, h) {
  const n = y.length, L = y.map((v) => Math.log(Math.max(v, .5)));
  // costume do mês: desvio em relação à reta, encolhido porque há só dois ou três anos
  const mt = (n - 1) / 2, ml = L.reduce((a, b) => a + b) / n; let sxy = 0, sxx = 0;
  L.forEach((v, t) => { sxy += (t - mt) * (v - ml); sxx += (t - mt) ** 2; });
  const inc = sxy / sxx, est = Array(12).fill(0), q = Array(12).fill(0);
  L.forEach((v, t) => { est[t % 12] += v - ml - inc * (t - mt); q[t % 12]++; });
  for (let m = 0; m < 12; m++) est[m] = q[m] ? est[m] / (q[m] + 1) : 0;
  let melhor = null;
  for (const a of [.1, .2, .35, .5]) for (const b of [.02, .06, .12]) {
    let niv = L[0] - est[0], ten = inc, e = 0;
    for (let t = 1; t < n; t++) { const p = niv + AMORTECE * ten, v = L[t] - est[t % 12]; if (t > 5) e += (v - p) ** 2; const novo = p + a * (v - p); ten = AMORTECE * ten + b * (novo - niv - AMORTECE * ten); niv = novo; }
    if (!melhor || e < melhor.e) melhor = { e, niv, ten };
  }
  const out = []; let f = 0;
  for (let k = 1; k <= h; k++) { f += AMORTECE ** k; out.push(melhor.niv + melhor.ten * f + est[(n + k - 1) % 12]); }
  return { log: out, dp: Math.sqrt(melhor.e / Math.max(1, n - 8)) };
}
/** Projeta h meses com faixa de 80%. A largura vem dos erros medidos no passado, escondendo o fim da série. */
export function projeta(serie, h = 12) {
  const y = [...serie], erros = [], ing = [], real = [], prev = [];
  for (let c = 24; c <= y.length - 1; c++) {
    const H = Math.min(6, y.length - c), p = ajusta(y.slice(0, c), H).log;
    for (let k = 0; k < H; k++) { const v = y[c + k]; erros.push([k + 1, Math.log(Math.max(v, .5)) - p[k]]); real.push(v); prev.push(Math.exp(p[k])); ing.push(y[c + k - 12]); }
  }
  const { log, dp } = ajusta(y, h), s1 = Math.max(dp, Math.sqrt(erros.reduce((s, [k, e]) => s + e * e / (1 + .12 * (k - 1)), 0) / erros.length));
  const wape = (p) => p.reduce((s, v, i) => s + Math.abs(v - real[i]), 0) / Math.max(1, real.reduce((a, b) => a + b, 0));
  return { media: log.map(Math.exp), baixo: log.map((v, k) => Math.exp(v - 1.2816 * s1 * Math.sqrt(1 + .12 * k))), alto: log.map((v, k) => Math.exp(v + 1.2816 * s1 * Math.sqrt(1 + .12 * k))), erro: wape(prev), erroIngenuo: wape(ing) };
}
