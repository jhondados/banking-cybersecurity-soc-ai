import * as D from './dados.js';
import { abreContornos, criaMapa } from './mapa.js';
import { $, el, esc, num, curto, reais, pct, sinal, cal, nomeMes, mostraDica } from './base.js';
import { analises } from './analises.js';
import { projecao, ese } from './futuro.js';
import { real } from './real.js';
import { caminho, fontes, plugar } from './caminho.js';

const AZUL = ['#1a3a78', '#1d4f9e', '#2467bd', '#2f86dc', '#53a9f0', '#8fccfa', '#dcf2ff'], VERDE = ['#15474b', '#175f5e', '#1a7672', '#239488', '#45b39f', '#84d0ba', '#d6f3e6'], DUAS = ['#2f86dc', '#4b7fc0', '#4f6fa0', '#4a5a7d', '#96674f', '#d0693a', '#ff8145'], FORA = '#0e2453';
export const MED = {
  pix: { nome: 'Pix pago por morador, por mês, em reais', curto: 'Pix por morador', f: (v) => 'R$ ' + num(v), real: true },
  pixCresce: { nome: 'Mudança do Pix em 12 meses', curto: 'Mudança do Pix', f: (v) => sinal(v), real: true, duas: true, q: [-.05, 0, .05, .1, .15, .25] },
  pixPes: { nome: 'Pessoas que pagaram com Pix, a cada 100 moradores', curto: 'Pessoas com Pix', f: (v) => num(v), real: true },
  taxa: { nome: 'Golpes por mil clientes, por mês', curto: 'Golpes por mil', f: (v) => num(v, 1), nota: 'Cidade pequena é puxada para a média do estado.' },
  perda: { nome: 'Perda por cliente no período, em reais', curto: 'Perda por cliente', f: (v) => 'R$ ' + num(v, 2) },
  total: { nome: 'Tentativas de golpe no período', curto: 'Tentativas', f: curto },
  cresce: { nome: 'Mudança dos golpes no último ano', curto: 'Mudança', f: (v) => sinal(v), duas: true, q: [-.3, -.15, -.03, .03, .15, .3] },
  prior: { nome: 'Prioridade de proteção, de 0 a 100', curto: 'Prioridade', f: (v) => num(v) },
  idhm: { nome: 'IDH municipal (2010)', curto: 'IDH', f: (v) => num(v, 3), real: true }, idhmE: { nome: 'IDH, só educação (2010)', curto: 'IDH educação', f: (v) => num(v, 3), real: true },
  pib: { nome: 'PIB por morador, em reais (2023)', curto: 'PIB por morador', f: (v) => 'R$ ' + curto(v), real: true }, idosos: { nome: 'População com 60 anos ou mais (2022)', curto: '60 anos ou mais', f: (v) => num(v, 1) + '%', real: true }, pop: { nome: 'População (2026)', curto: 'População', f: curto, real: true },
};
export const FAIXAS = [['Muito baixo', 0, .5], ['Baixo', .5, .6], ['Médio', .6, .7], ['Alto', .7, .8], ['Muito alto', .8, 2]];
const PORTE = { p: ['Até 20 mil', 0, 2e4], m: ['20 mil a 100 mil', 2e4, 1e5], g: ['100 mil a 500 mil', 1e5, 5e5], x: ['Mais de 500 mil', 5e5, 1e12] };
const RENDA = { a: ['Até R$ 15 mil', 0, 15e3], b: ['R$ 15 mil a 30 mil', 15e3, 3e4], c: ['R$ 30 mil a 60 mil', 3e4, 6e4], d: ['Mais de R$ 60 mil', 6e4, 1e12] };
const IDADE = { a: ['Menos de 12%', 0, 12], b: ['12% a 18%', 12, 18], c: ['18% ou mais', 18, 101] };
export const S = { uf: 0, k: -1, g: -1, ano: '2026', medida: 'pix', regiao: '', porte: '', idh: '', renda: '', idade: '', mes: null, pesos: { taxa: 40, cresce: 20, idosos: 20, educ: 20 }, fixos: [] };
export const V = {}; // tudo o que foi calculado para o estado atual
let mapa, tocando = 0;

export const intervalo = () => (S.mes != null ? [S.mes, S.mes] : S.ano === 'tudo' ? [0, 35] : [(S.ano - cal.ano) * 12, (S.ano - cal.ano) * 12 + 11]);
export const nomePeriodo = () => (S.mes != null ? nomeMes(S.mes) : S.ano === 'tudo' ? `${cal.ano} a ${cal.ano + 2}` : S.ano);
const cabe = (t, k, v) => !k || (v != null && v >= t[k][1] && v < t[k][2]);
const posicao = (v) => { const o = [...v.keys()].filter((i) => v[i] != null && Number.isFinite(v[i])).sort((a, b) => v[a] - v[b]), r = new Float64Array(v.length).fill(50); o.forEach((i, p) => (r[i] = (100 * p) / (o.length - 1))); return r; };
export function quebras(v) { const o = [...v].filter(Number.isFinite).sort((a, b) => a - b); return [1, 2, 3, 4, 5, 6].map((i) => o[Math.floor((o.length * i) / 7)]); }

function conta() {
  const [a, b] = intervalo(), M = D.M;
  V.passa = M.map((m) => (!S.regiao || D.UF.get(m.uf).regiao === S.regiao) && cabe(PORTE, S.porte, m.pop) && cabe(RENDA, S.renda, m.pib) && cabe(IDADE, S.idade, m.idosos) && (S.idh === '' || (m.idhm != null && m.idhm >= FAIXAS[S.idh][1] && m.idhm < FAIXAS[S.idh][2])));
  V.t = D.porMunicipio(D.tent, S.g, a, b); V.s = D.porMunicipio(D.suc, S.g, a, b); V.p = D.porMunicipio(D.perda, S.g, a, b).map((v) => v * 100);
  V.taxa = D.taxaAjustada(V.t, b - a + 1);
  if (V.chaveAno !== S.g) { const x = D.taxaAjustada(D.porMunicipio(D.tent, S.g, 12, 23), 12), y = D.taxaAjustada(D.porMunicipio(D.tent, S.g, 24, 35), 12); V.cresce = y.map((v, i) => v / x[i] - 1); V.taxa26 = y; V.chaveAno = S.g; V.base = null; }
  const p = S.pesos, tot = p.taxa + p.cresce + p.idosos + p.educ || 1;
  V.base ||= { taxa: posicao(V.taxa26), cresce: posicao(V.cresce), idosos: posicao(M.map((m) => m.idosos)), educ: posicao(M.map((m) => (m.idhmE == null ? null : -m.idhmE))) };
  V.prior = Float64Array.from(M, (_, i) => (p.taxa * V.base.taxa[i] + p.cresce * V.base.cresce[i] + p.idosos * V.base.idosos[i] + p.educ * V.base.educ[i]) / tot);
  V.escopo = (S.uf ? D.UF.get(S.uf).mun : D.BR.mun).filter((k) => V.passa[k]);
  V.lista = S.k >= 0 ? [S.k] : V.escopo;
  V.filtrado = ['regiao', 'porte', 'idh', 'renda', 'idade'].some((c) => S[c] !== '');
  V.nome = S.k >= 0 ? `${M[S.k].nome} (${D.UF.get(S.uf).sigla})` : (S.uf ? D.UF.get(S.uf).nome : 'Brasil') + (V.filtrado ? ', com filtros' : '');
}
export function valor(med, k) { const m = D.M[k]; if (!MED[med].real && !D.cli[k]) return null; return med === 'taxa' ? V.taxa[k] : med === 'perda' ? V.p[k] / D.cli[k] : med === 'total' ? V.t[k] : med === 'cresce' ? V.cresce[k] : med === 'prior' ? V.prior[k] : m[med]; }
/** Valor de um grupo. Taxa e perda são somadas antes de dividir. IDH e prioridade usam a média pesada pela população. */
export function grupo(med, l) {
  if (!l.length) return NaN; if (med.startsWith('pix')) return D.pixGrupo(l)[med]; const [a, b] = intervalo(), c = D.soma(D.cli, l);
  if (med === 'taxa') return (1000 * D.soma(V.t, l)) / c / (b - a + 1); if (med === 'perda') return D.soma(V.p, l) / c; if (med === 'total') return D.soma(V.t, l); if (med === 'pop') return l.reduce((s, k) => s + D.M[k].pop, 0);
  if (med === 'cresce') { const m = D.porMes(D.tent, l, S.g); let x = 0, y = 0; for (let i = 12; i < 24; i++) { x += m[i]; y += m[i + 12]; } return y / x - 1; }
  let s = 0, p = 0; for (const k of l) { const v = valor(med, k); if (v != null) { s += v * D.M[k].pop; p += D.M[k].pop; } } return s / p;
}
const cortes = new Map();
function pintaMapa() {
  const med = MED[S.medida], P = med.duas ? DUAS : med.real ? VERDE : AZUL, vals = D.M.map((m, k) => valor(S.medida, k)); let q;
  if (med.duas) q = med.q;
  else { const ch = [S.medida, S.g, S.mes != null ? 'mes' : S.ano].join(); if (!cortes.has(ch) || S.medida === 'prior') { let base = vals; if (S.mes != null && !med.real && S.medida !== 'prior') { base = []; for (let m = 2; m < 36; m += 6) { const t = D.porMunicipio(S.medida === 'perda' ? D.perda : D.tent, S.g, m, m); base.push(...(S.medida === 'taxa' ? D.taxaAjustada(t, 1) : S.medida === 'perda' ? t.map((v, k) => (v * 100) / D.cli[k]) : t)); } } cortes.set(ch, quebras(base.filter((v) => v != null))); } q = cortes.get(ch); }
  mapa.cores(vals.map((v, k) => (!V.passa[k] ? FORA : v == null || !Number.isFinite(v) ? '#3b4a6b' : P[q.findIndex((c) => v < c) < 0 ? 6 : q.findIndex((c) => v < c)])));
  const usa = q.map((c, i) => (i ? c === q[i - 1] : c === 0));
  $('#legenda').replaceChildren(el('b', {}, `${med.nome}${med.real || med.duas || S.medida === 'prior' ? '' : ', ' + nomePeriodo()}`), el('ol', {}, P.map((c, i) => (i < 6 && usa[i] ? null : el('li', {}, el('i', { style: `background:${c}` }), i === 0 ? 'até ' + med.f(q[0]).replace('R$ ', '') : med.f(q[i - 1]).replace('R$ ', ''))))));
}
function dicaMapa(k, ev) {
  if (k < 0) return mostraDica($('#dica')); const m = D.M[k], u = D.UF.get(m.uf), med = MED[S.medida];
  if (!S.uf) { const l = u.mun.filter((i) => V.passa[i]); return mostraDica($('#dica'), $('#quadro'), ev, `<b>${esc(u.nome)}</b>${med.curto}: ${l.length ? med.f(S.medida === 'idhm' ? u.idhm : S.medida === 'idhmE' ? u.idhmE : grupo(S.medida, l)) : 'fora dos filtros'}<br>${l.length} municípios. Clique para entrar.`); }
  if (m.uf !== S.uf) return mostraDica($('#dica'), $('#quadro'), ev, `<b>${esc(u.nome)}</b>Clique para ir a este estado.`);
  const v = valor(S.medida, k); mostraDica($('#dica'), $('#quadro'), ev, `<b>${esc(m.nome)}</b>${V.passa[k] ? `${med.curto}: ${v == null || !Number.isFinite(v) ? 'sem dado' : med.f(v)}` : 'Fora dos filtros'}<br>${num(m.pop)} moradores`);
}
const dl = (L) => el('dl', { class: 'par' }, L.map(([t, d]) => el('div', {}, el('dt', {}, t), el('dd', {}, d))));
function painel() {
  const m = S.k >= 0 ? D.M[S.k] : null, u = S.uf ? D.UF.get(S.uf) : null, l = V.lista, t = D.soma(V.t, l), s = D.soma(V.s, l), r = m || u || D.BR, cheio = m || !V.filtrado;
  const tx = grupo('taxa', l), br = grupo('taxa', D.BR.mun), real = cheio ? r : { pop: grupo('pop', l), pib: grupo('pib', l), idosos: grupo('idosos', l), idhm: grupo('idhm', l) };
  const px = l.length ? D.pixGrupo(l) : {};
  const filhos = m ? [] : (u ? l.map((k) => [D.M[k].nome, valor(S.medida, k), () => vai(S.uf, k)]) : [...D.UF.values()].map((x) => { const q = x.mun.filter((k) => V.passa[k]); return [x.nome, q.length ? grupo(S.medida, q) : null, () => vai(x.id)]; })).filter((x) => x[1] != null && Number.isFinite(x[1])).sort((a, b) => b[1] - a[1]).slice(0, 6), mx = Math.max(...filhos.map((f) => Math.abs(f[1])), 1e-9);
  const sub = m ? `${u.nome}. Região imediata de ${m.regiaoImediata}.` : u ? `${num(l.length)} de ${num(u.mun.length)} municípios. Região ${u.regiao}.` : `${num(l.length)} de ${num(D.M.length)} municípios.`;
  $('#lugar').replaceChildren(...[el('div', {}, el('h2', {}, m ? m.nome : u ? u.nome : 'Brasil'), el('p', {}, sub)),
    !l.length ? el('p', {}, 'Nenhum município passa nesses filtros. Tire um deles para continuar.') : el('div', { class: 'grande' }, reais(px.ano), el('small', {}, 'de Pix pagos por pessoas em 12 meses, até novembro de 2026. Dado real do Banco Central.')),
    ...(!l.length ? [] : [el('h3', { class: 'r' }, 'Real'), dl([['População, 2026', num(real.pop)], ['PIB por morador, 2023', real.pib == null ? 'sem dado' : 'R$ ' + num(real.pib)], ['60 anos ou mais, 2022', real.idosos == null ? 'sem dado' : num(real.idosos, 1) + '%'], ['IDH, 2010', num(real.idhm, 3)], ['Pix pago por morador, por mês', px.pix ? 'R$ ' + num(px.pix) : 'sem dado'], ['Mudança do Pix em 12 meses', sinal(px.pixCresce)]]),
      el('h3', { class: 's' }, D.origem === 'banco' ? 'Do banco' : 'Simulado'), dl([['Tentativas em ' + nomePeriodo(), num(t)], ['Barradas pelo banco', t ? pct(1 - s / t) : 'sem casos'], ['Clientes', curto(D.soma(D.cli, l))], ['Perda', reais(D.soma(V.p, l))], ['Golpes por mil, por mês', num(tx, 1)], ['Diferença do Brasil', sinal(tx / br - 1)]])]),
    m ? el('div', { class: 'linha', style: 'margin:0' }, el('button', { type: 'button', class: 'bt', onclick: () => fixa(S.k) }, S.fixos.includes(S.k) ? 'Já está na comparação' : 'Comparar este município'), el('button', { type: 'button', class: 'bt', onclick: () => vai(S.uf) }, `Voltar para ${u.sigla}`)) :
      filhos.length ? el('div', {}, el('h3', {}, `Maiores: ${MED[S.medida].curto.toLowerCase()}`), el('ol', { class: 'lista' }, filhos.map(([n, v, f]) => el('li', {}, el('button', { type: 'button', onclick: f }, el('b', {}, n), el('span', {}, MED[S.medida].f(v)), el('i', { style: `width:${(100 * Math.abs(v)) / mx}%${MED[S.medida].real ? ';background:#45b39f' : ''}` })))))) : null].filter(Boolean));
  const mg = [el(S.uf ? 'button' : 'span', S.uf ? { type: 'button', onclick: () => vai(0) } : {}, 'Brasil')];
  if (u) mg.push('›', el(m ? 'button' : 'span', m ? { type: 'button', onclick: () => vai(S.uf) } : {}, u.nome)); if (m) mg.push('›', el('span', {}, m.nome)); $('#migalha').replaceChildren(...mg);
}
export function fixa(k) { if (!S.fixos.includes(k)) S.fixos = [...S.fixos, k].slice(-3); tudo(); $('#comparar')?.scrollIntoView({ block: 'center' }); }
export function vai(uf, k = -1) {
  S.uf = uf; S.k = k; mapa.vaiPara(uf, k); $('#f-uf').value = uf || ''; const h = uf ? `#/${D.UF.get(uf).sigla}${k >= 0 ? '/' + D.M[k].cod : ''}` : '#mapa'; history.replaceState(null, '', h); tudo();
}
let espera = 0;
export function tudo(soMapa) {
  conta(); pintaMapa(); painel(); if (soMapa) return;
  clearTimeout(espera); espera = setTimeout(() => { // as análises vêm logo depois, para o mapa responder na hora
    const f = S.g < 0 ? 'todos os golpes' : D.GOLPES[S.g].nome.toLowerCase(); document.querySelectorAll('[data-escopo]').forEach((e) => (e.textContent = `Você está vendo ${V.nome}, ${nomePeriodo()}, ${f}. Os filtros e o lugar escolhidos no mapa valem aqui também.`)); real(); analises(); projecao(); ese();
  }, 60);
}
function filtros() {
  const sel = (id, rot, ops, chave, f) => { const s = el('select', { id, onchange: (e) => { S[chave] = e.target.value; f?.(e.target.value); tudo(); } }, ops.map(([v, t]) => (Array.isArray(t) ? el('optgroup', { label: v }, t.map(([a, b]) => el('option', { value: a }, b))) : el('option', { value: v }, t)))); s.value = S[chave]; return el('label', {}, rot, s); };
  const de = (o, t) => [['', t], ...Object.entries(o).map(([k, v]) => [k, v[0]])], m = Object.entries(MED);
  const uf = el('select', { id: 'f-uf', onchange: (e) => vai(+e.target.value || 0) }, el('option', { value: '' }, 'Todos'), [...D.UF.values()].sort((a, b) => a.nome.localeCompare(b.nome)).map((u) => el('option', { value: u.id }, u.nome)));
  const tira = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(), nomes = D.M.map((x) => tira(x.nome)), cx = el('div', { class: 'acha', hidden: true });
  const busca = el('input', { type: 'search', placeholder: 'Nome da cidade', autocomplete: 'off', oninput: () => { const q = tira(busca.value.trim()); if (q.length < 2) { cx.hidden = true; return; } const l = nomes.map((n, k) => [n.startsWith(q) ? 0 : n.includes(q) ? 1 : 9, -D.M[k].pop, k]).filter((x) => x[0] < 9).sort((a, b) => a[0] - b[0] || a[1] - b[1]).slice(0, 8); cx.replaceChildren(...(l.length ? l.map(([, , k]) => el('button', { type: 'button', onclick: () => { cx.hidden = true; busca.value = ''; vai(D.M[k].uf, k); } }, `${D.M[k].nome}, ${D.UF.get(D.M[k].uf).sigla}`)) : [el('span', { style: 'padding:9px 10px' }, 'Nenhuma cidade com esse nome.')])); cx.hidden = false; }, onkeydown: (e) => { if (e.key === 'Enter') $('button', cx)?.click(); if (e.key === 'Escape') cx.hidden = true; } });
  const campo = el('div', { class: 'campo' }, el('label', { style: 'display:contents' }, 'Buscar município', busca), cx); addEventListener('click', (e) => { if (!campo.contains(e.target)) cx.hidden = true; });
  $('#filtros').replaceChildren(sel('f-med', 'O que pintar no mapa', [['Real', m.filter((x) => x[1].real).map(([k, v]) => [k, v.nome])], [D.origem === 'banco' ? 'Do banco' : 'Simulado', m.filter((x) => !x[1].real).map(([k, v]) => [k, v.nome])]], 'medida'), sel('f-g', 'Tipo de golpe', [[-1, 'Todos'], ...D.GOLPES.map((g, i) => [i, g.nome])], 'g', (v) => (S.g = +v)),
    sel('f-ano', 'Período dos golpes', [...[2, 1, 0].map((i) => [String(cal.ano + i), String(cal.ano + i)]), ['tudo', 'Os três anos']], 'ano', () => { para(); S.mes = null; rotTempo(); }), sel('f-reg', 'Região', [['', 'Todas'], ...['Norte', 'Nordeste', 'Centro-Oeste', 'Sudeste', 'Sul'].map((r) => [r, r])], 'regiao'), el('label', { class: 'um' }, 'Estado', uf), campo,
    el('button', { type: 'button', class: 'bt mais', 'aria-expanded': String($('#filtros').classList.contains('todos')), onclick: (e) => { const a = $('#filtros').classList.toggle('todos'); e.target.setAttribute('aria-expanded', a); e.target.textContent = a ? 'Menos filtros' : 'Mais filtros'; } }, $('#filtros').classList.contains('todos') ? 'Menos filtros' : 'Mais filtros'), sel('f-porte', 'Moradores', de(PORTE, 'Qualquer tamanho'), 'porte'), sel('f-idh', 'Faixa do IDH', [['', 'Todas'], ...FAIXAS.map((f, i) => [i, f[0]])], 'idh'), sel('f-renda', 'PIB por morador', de(RENDA, 'Qualquer valor'), 'renda'), sel('f-idade', '60 anos ou mais', de(IDADE, 'Qualquer parte'), 'idade'),
    el('button', { type: 'button', class: 'bt', onclick: () => { para(); Object.assign(S, { g: -1, ano: String(cal.ano + 2), medida: 'pix', regiao: '', porte: '', idh: '', renda: '', idade: '', mes: null }); filtros(); rotTempo(); vai(0); } }, 'Limpar tudo'));
  uf.value = S.uf || '';
}
let rotTempo = () => {}, botao;
function para() { clearInterval(tocando); tocando = 0; if (botao) botao.textContent = 'Assistir aos golpes, mês a mês'; }
function tempo() {
  const r = el('input', { type: 'range', min: 0, max: 35, value: 35, 'aria-label': 'Mês do mapa', oninput: () => { para(); S.mes = +r.value; rotTempo(); tudo(true); }, onchange: () => tudo() }), o = el('output', {}), tira = el('button', { type: 'button', class: 'bt', style: 'background:transparent;color:inherit;border:1px solid var(--nl)', onclick: () => { para(); S.mes = null; rotTempo(); tudo(); } }, 'Voltar ao ano');
  rotTempo = () => { o.textContent = S.mes == null ? nomePeriodo() : nomeMes(S.mes); if (S.mes != null) r.value = S.mes; tira.hidden = S.mes == null; };
  botao = el('button', { type: 'button', class: 'bt', onclick: () => {
    if (tocando) { para(); return tudo(); } if (S.mes == null || S.mes >= 35) S.mes = -1; if (MED[S.medida].real || S.medida === 'prior') { S.medida = 'taxa'; $('#f-med').value = 'taxa'; } botao.textContent = 'Parar';
    const anda = () => { if (++S.mes > 35) { S.mes = 35; para(); return tudo(); } rotTempo(); tudo(true); solta(); }; anda(); tocando = setInterval(anda, 650);
  } }, 'Assistir aos golpes, mês a mês'); $('#tempo').replaceChildren(botao, r, o, tira); rotTempo();
}
/** Pontos que acendem no mapa: sorteio de cidades com chance igual ao número de tentativas daquele mês. */
function solta() {
  const l = V.escopo, tot = D.soma(V.t, l); if (!tot) return; const n = Math.min(70, tot), xs = Array.from({ length: n }, () => Math.random() * tot).sort((a, b) => a - b), p = []; let i = 0, ac = 0;
  for (const k of l) { ac += V.t[k]; while (i < n && xs[i] < ac) { p.push({ k, deu: Math.random() < V.s[k] / V.t[k] }); i++; } } mapa.solta(p);
}
async function solto(n) { const r = await fetch('dados/' + n); if (!r.ok) throw Error(n); const b = await r.arrayBuffer(), v = new Uint8Array(b, 0, 2); return v[0] === 31 && v[1] === 139 ? new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : b; }
try {
  const j = (n) => fetch('dados/' + n).then((r) => r.json()), [mun, gol, med, ex, bin, geo, est, pj, pb] = await Promise.all([j('municipios.json'), j('golpes.json'), j('medidas.json'), j('exemplo.json'), solto('golpes.bin.gz'), solto('municipios.geo.gz'), solto('estados.geo.gz'), j('pix.json'), solto('pix.bin.gz')]);
  D.monta(mun, gol, bin); D.montaPix(pj, pb); cal.ano = +gol.inicio.slice(0, 4); S.ano = String(cal.ano + 2); document.querySelectorAll('[data-prox]').forEach((e) => (e.textContent = cal.ano + 3)); if (D.origem === 'banco') document.querySelectorAll('[data-banco]').forEach((e) => (e.textContent = e.dataset.banco)); mapa = criaMapa({ cv: $('#cv'), cp: $('#cp'), mun: D.M, geo: abreContornos(geo), geoUF: abreContornos(est), aoPassar: dicaMapa, aoTocar: (k) => { mostraDica($('#dica')); const u = D.M[k].uf; u !== S.uf ? vai(u) : vai(u, k); } });
  S.fixos = [3550308, 2927408].map((c) => D.M.findIndex((m) => m.cod === c)); filtros(); tempo(); $('#mais').onclick = () => mapa.aproxima(1.7); $('#menos').onclick = () => mapa.aproxima(1 / 1.7);
  $('#espera').hidden = true; const h = location.hash.match(/^#\/([A-Z]{2})(?:\/(\d+))?$/), u = h && [...D.UF.values()].find((x) => x.sigla === h[1]);
  if (u) vai(u.id, h[2] ? D.M.findIndex((m) => m.cod === +h[2] && m.uf === u.id) : -1); else tudo();
  plugar(); caminho(med, ex); fontes(med);
} catch (e) { console.error(e); $('#espera').hidden = false; $('#espera').textContent = 'O mapa não carregou. Atualize a página ou tente outro navegador.'; }
