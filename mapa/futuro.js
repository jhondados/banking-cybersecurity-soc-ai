import * as D from './dados.js';
import { S, V, vai } from './app.js';
import { $, el, esc, num, curto, reais, pct, sinal, cal, mesCurto, linhas, barras } from './base.js';

const som = (v) => v.reduce((a, b) => a + b, 0), MIN = 20;
/** Quando há poucos casos, usa o ritmo do estado e só ajusta o tamanho. */
function ritmo(l, g) {
  const s = D.porMes(D.tent, l, g), u26 = som(s.slice(24)); if (u26 / 12 >= MIN) return { s, p: D.projeta(s), nivel: '' };
  const base = S.uf && V.lista.length < D.UF.get(S.uf).mun.length ? D.UF.get(S.uf) : D.BR; let x = D.porMes(D.tent, base.mun, g), nome = base.nome; if (som(x.slice(24)) / 12 < MIN) { x = D.porMes(D.tent, D.BR.mun, g); nome = 'Brasil'; }
  const f = u26 / som(x.slice(24)), p = D.projeta(x); return { s, p: { ...p, media: p.media.map((v) => v * f), baixo: p.baixo.map((v) => v * f), alto: p.alto.map((v) => v * f) }, nivel: nome };
}
export function projecao() {
  const l = V.lista, cx = $('#gp'); if (!l.length) return cx.replaceChildren('Nenhum município passa nos filtros.');
  const { s, p, nivel } = ritmo(l, S.g), a26 = som(s.slice(24)), a27 = som(p.media), b27 = som(p.baixo), c27 = som(p.alto), v = 100 * som(D.porMes(D.perda, l, S.g).slice(24)) / (a26 || 1);
  if (!a26) return cx.replaceChildren(el('p', {}, `Não houve tentativas em ${cal.ano + 2} neste recorte. Suba para o estado ou para o Brasil.`));
  cx.replaceChildren(...[el('div', { class: 'tri' }, el('p', {}, curto(a27), el('small', {}, `tentativas em ${cal.ano + 3}, contra ${curto(a26)} em ${cal.ano + 2} (${sinal(a27 / a26 - 1)})`)), el('p', {}, `${curto(b27)} a ${curto(c27)}`, el('small', {}, 'é a faixa se todos os meses ficarem no limite de baixo ou no de cima')), el('p', {}, reais(a27 * v), el('small', {}, `de perda em ${cal.ano + 3}, se cada tentativa custar o mesmo que em ${cal.ano + 2}. Em ${cal.ano + 2} foram ${reais(a26 * v)}`))),
    nivel ? el('p', { class: 'nota', style: 'margin:0 0 16px' }, `São poucos casos aqui, menos de ${MIN} por mês. A projeção usa o ritmo de ${nivel} e só ajusta o tamanho. Leia como ordem de grandeza.`) : null,
    linhas({ alvo: `Tentativas por mês e projeção para ${cal.ano + 3} em ${V.nome}`, alt: 400, larg: 1100, n: 48, rot: [0, 6, 12, 18, 24, 30, 36, 42, 47].map((i) => [i, mesCurto(i)]), marcos: [[35.5, 'daqui em diante, projeção']], faixa: { de: 36, baixo: p.baixo, alto: p.alto }, series: [{ nome: '', dica: D.origem === 'banco' ? 'Registrado' : 'Simulado', cor: '#1d5fe6', v: [...s] }, { nome: 'Projeção', cor: '#f47230', de: 35, v: [s[35], ...p.media], traco: true }] }),
    el('p', { class: 'cores' }, ...[['#1d5fe6', D.origem === 'banco' ? 'Tentativas registradas' : 'Tentativas simuladas'], ['#f47230', 'Projeção'], ['#fbd9c8', 'Faixa de 80%']].map(([c, t]) => el('span', {}, el('i', { style: `background:${c}` }), t))),
    el('div', { class: 'sub', style: 'margin-top:30px' }, el('h3', {}, 'Dá para confiar?'), el('p', { html: nivel ? 'Com tão poucos casos, não. Suba para o estado para ver o erro medido.' : `Eu escondi meses que já tinham acontecido e pedi a projeção deles. Neste recorte, o erro foi de <b>${pct(p.erro, 0)}</b>. Repetir o ano anterior erraria <b>${pct(p.erroIngenuo, 0)}</b>.${p.erro > p.erroIngenuo ? ' <b>Aqui a projeção perdeu.</b> Prefira repetir o ano anterior.' : ''}` }), el('p', {}, 'No teste com os 27 estados, a faixa feita para acertar 80% dos meses acertou 72%. Ela é um pouco otimista, então deixe folga no planejamento. O método segue o nível e a tendência da série, reduz a tendência aos poucos e soma o costume de cada mês.'))].filter(Boolean));
}
// quanto cada proteção reduz os golpes que dão certo, por tipo. São premissas de exemplo, e não medidas.
const PROT = [['Confirmar no app quando o banco liga', [.45, 0, 0, 0, 0, .30], 30], ['Chave de acesso que não pode ser copiada', [0, .70, .85, 0, .30, 0], 30], ['Limite menor à noite e em aparelho novo', [.10, .10, .20, .50, .45, .20], 30], ['Campanha de aviso para os clientes', [.15, .10, .05, .05, .05, .15], 30]];
const E = { uso: PROT.map((p) => p[2]), forca: 100, custo: 2 };
export function ese() {
  const l = V.lista, cx = $('#ge'); if (!l.length) return cx.replaceChildren('Nenhum município passa nos filtros.');
  const G = D.GOLPES.map((g, j) => { const { s, p } = ritmo(l, j), t = som(s.slice(24)), v = t ? (100 * som(D.porMes(D.perda, l, j).slice(24))) / t : 0; return { n: g.nome, m: som(p.media) * v || 0, b: som(p.baixo) * v || 0, a: som(p.alto) * v || 0 }; }), cli = D.soma(D.cli, l), sai = el('div', {});
  const mostra = () => {
    const f = G.map((_, j) => PROT.reduce((r, p, i) => r * (1 - (E.uso[i] / 100) * p[1][j] * (E.forca / 100)), 1)), antes = som(G.map((g) => g.m)), depois = som(G.map((g, j) => g.m * f[j])), ev = antes - depois, ev0 = som(G.map((g, j) => g.b * (1 - f[j]))), ev1 = som(G.map((g, j) => g.a * (1 - f[j]))), custo = E.custo * cli, saldo = ev - custo, lim = ev / cli, L = G.map((g, j) => ({ ...g, d: g.m * f[j] })).sort((x, y) => y.m - x.m), mx = Math.max(...L.map((x) => x.m), 1);
    sai.replaceChildren(el('div', { class: 'tri' }, el('p', {}, reais(ev), el('small', {}, `de perda evitada em ${cal.ano + 3}, ${pct(ev / (antes || 1), 0)} do total projetado. Faixa: ${reais(ev0)} a ${reais(ev1)}`)), el('p', {}, reais(custo), el('small', {}, `de custo no ano, com ${curto(cli)} clientes`)), el('p', { style: `color:${saldo < 0 ? 'var(--larT)' : 'var(--verde)'}` }, (saldo < 0 ? '−' : '+') + reais(Math.abs(saldo)), el('small', {}, saldo < 0 ? 'A proteção custa mais do que evita, só olhando a perda direta.' : 'A proteção se paga, só olhando a perda direta.'))),
      el('p', { class: 'nota', style: 'margin:0 0 18px' }, `Neste cenário, vale gastar até R$ ${num(lim, 2)} por cliente ao ano. Confiança, multa e atendimento ficam fora da conta.`),
      el('h3', { style: 'font-size:1.05rem;margin-bottom:10px' }, 'Perda projetada por golpe, com proteção'), barras(L.map((x) => [x.n, x.d, `${reais(x.d)} (era ${reais(x.m)})`]), mx));
  };
  const reg = (t, v, mx, st, f, fmt) => { const o = el('output', {}, fmt(v)); return el('label', { class: 'regua' }, el('span', {}, t + ': ', o), el('input', { type: 'range', min: 0, max: mx, step: st, value: v, oninput: (e) => { f(+e.target.value); o.textContent = fmt(+e.target.value); mostra(); } })); };
  mostra();
  cx.replaceChildren(el('div', { class: 'duas' }, el('div', { class: 'reguas' }, PROT.map((p, i) => reg(p[0], E.uso[i], 100, 5, (v) => (E.uso[i] = v), (v) => v + '% dos clientes')), reg('Efeito real, comparado à premissa', E.forca, 100, 5, (v) => (E.forca = v), (v) => v + '%'), reg('Custo por cliente ao ano', E.custo, 20, .5, (v) => (E.custo = v), (v) => 'R$ ' + num(v, 2))), sai));
}
