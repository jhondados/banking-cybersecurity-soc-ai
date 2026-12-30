// Só dados reais: Pix por município e fraudes do Pix no país, publicados pelo Banco Central
import * as D from './dados.js';
import { S, V, vai } from './app.js';
import { $, el, num, curto, reais, pct, sinal, cal, mesCurto, linhas, barras } from './base.js';
import { bloco, cruza } from './analises.js';

const som = (v) => v.reduce((a, b) => a + b, 0), VERDE = '#0b7d63', LAR = '#f47230', acum = (v, a, b) => som(v.slice(a, b));
const desloca = (am) => (Math.floor(am / 100) - cal.ano) * 12 + (am % 100) - 1; // posição do mês em relação ao calendário da página
const rotulos = (n, ini) => [...Array(n).keys()].filter((i) => (i + ini) % 6 === 0).map((i) => [i, mesCurto(i + ini)]);
const nota = (...c) => el('p', { class: 'cores' }, c.map(([cor, t]) => el('span', {}, el('i', { style: `background:${cor}` }), t)));

export function real() {
  const l = V.lista, cx = $('#gr'); document.querySelectorAll('[data-escopo-real]').forEach((e) => (e.textContent = `Fonte: Banco Central, IBGE e Ipea. O Pix segue o lugar e os filtros do mapa: ${V.nome}. As fraudes são do país inteiro, porque o Banco Central não publica por cidade.`));
  if (!l.length) { cx.replaceChildren(bloco('t', 'Nada para mostrar', 'Nenhum município passa nos filtros escolhidos.'), fraudes()); return; }
  cx.replaceChildren(pix(l), cruza(V.escopo, true), cresce(V.escopo), fraudes());
}
function pix(l) {
  const s = [...D.pixMes(l)], ini = desloca(D.PIX.inicio), g = D.pixGrupo(l), a = bloco('t', 'Quanto as pessoas pagam por Pix');
  if (s.some((v) => v <= 0)) { a.append(el('p', {}, 'Este município não tem todos os 36 meses publicados, então não faço projeção para ele.')); return a; }
  const p = D.projeta(s), prox = som(p.media), ult = som(s.slice(24));
  a.append(el('div', { class: 'tri' }, el('p', {}, reais(g.ano), el('small', {}, `pagos em 12 meses, até novembro de 2026 (${sinal(g.pixCresce)} contra os 12 anteriores)`)), el('p', {}, reais(1000 * prox), el('small', {}, `é a projeção para os próximos 12 meses (${sinal(prox / ult - 1)}). Faixa: ${reais(1000 * som(p.baixo))} a ${reais(1000 * som(p.alto))}`)), el('p', {}, pct(p.erro), el('small', {}, `foi o erro ao prever meses escondidos deste recorte. Repetir o ano anterior erraria ${pct(p.erroIngenuo)}.${p.erro > p.erroIngenuo ? ' Aqui, a projeção perdeu.' : ''}`))),
    linhas({ alvo: `Pix pago por mês em ${V.nome}, com projeção`, alt: 400, larg: 1100, n: 48, ini, fmt: (v) => reais(1000 * v), rot: rotulos(48, ini), marcos: [[35.5, 'daqui em diante, projeção']], faixa: { de: 36, baixo: p.baixo, alto: p.alto }, series: [{ nome: '', dica: 'Pix real', cor: VERDE, v: s }, { nome: 'Projeção', cor: LAR, de: 35, v: [s[35], ...p.media], traco: true }] }),
    nota([VERDE, 'Pix pago por pessoas, dado real'], [LAR, 'Projeção'], ['#fbd9c8', 'Faixa de 80%']), el('p', { style: 'margin-top:12px' }, 'Os valores não descontam a inflação. Nos 27 estados e no Brasil, escondi seis meses: a projeção errou 1,9%, e repetir o ano anterior errou 12,8%.'));
  return a;
}
function cresce(l) {
  const uf = !S.uf, L = (uf ? [...D.UF.values()].map((u) => { const q = u.mun.filter((k) => V.passa[k]); return q.length ? [u.nome, D.pixGrupo(q).pixCresce, () => vai(u.id)] : null; }) : l.filter((k) => D.M[k].pop >= 20000).map((k) => [D.M[k].nome, D.M[k].pixCresce, () => vai(S.uf, k)])).filter((x) => x && Number.isFinite(x[1])).sort((a, b) => b[1] - a[1]).slice(0, 12);
  return bloco('c', 'Onde o Pix mais cresceu', uf ? 'Estados, comparando os últimos 12 meses com os 12 anteriores.' : 'Municípios com 20 mil moradores ou mais, comparando os últimos 12 meses com os 12 anteriores.', L.length ? (() => { const b = barras(L.map(([n, v, f]) => [n, Math.max(0, v), sinal(v), f])); b.classList.add('vd'); return b; })() : el('p', {}, 'Nenhum município deste tamanho aqui.'));
}
function fraudes() {
  const f = D.PIX.fraudes, n = f.valor.length, ini = desloca(f.inicio), v = acum(f.valor, -12), d = acum(f.devolvido, -12), v0 = acum(f.valor, -24, -12), d0 = acum(f.devolvido, -24, -12), pico = f.por_100_mil.indexOf(Math.max(...f.por_100_mil)), p = D.projeta(f.valor), um = f.por_100_mil.at(-1);
  return bloco('t', `De cada R$ 100 contestados e aceitos, R$ ${num((100 * d) / v)} voltaram`, `Aqui estão as fraudes do Pix no <b>Brasil inteiro</b>, segundo o mecanismo de devolução do Banco Central. Os casos aceitos ficaram mais raros: eram ${num(f.por_100_mil[pico], 1)} por 100 mil transações em ${mesCurto(ini + pico)} e foram ${num(um, 1)} em ${mesCurto(ini + n - 1)}. Mesmo assim, o valor contestado não caiu.`,
    el('div', { class: 'tri' }, el('p', {}, reais(v), el('small', {}, `contestados e aceitos em 12 meses (${sinal(v / v0 - 1)} contra os 12 anteriores)`)), el('p', {}, reais(d), el('small', {}, `devolvidos, ${pct(d / v)} do total. No ano anterior foram ${pct(d0 / v0)}`)), el('p', {}, reais(som(p.media)), el('small', {}, `é a projeção para os próximos 12 meses. Ela errou ${pct(p.erro, 0)} ao prever meses escondidos, e repetir o ano anterior errou ${pct(p.erroIngenuo, 0)}`))),
    linhas({ alvo: 'Valor das fraudes do Pix aceitas e devolvido, por mês, no Brasil', alt: 360, larg: 1100, n, ini, fmt: reais, rot: rotulos(n, ini), series: [{ nome: 'Contestado', dica: 'Contestado e aceito', cor: LAR, v: f.valor }, { nome: 'Devolvido', cor: VERDE, v: f.devolvido }] }), nota([LAR, 'Valor contestado e aceito'], [VERDE, 'Valor devolvido']));
}
