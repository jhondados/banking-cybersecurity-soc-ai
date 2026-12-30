"""Três jeitos de achar um ataque: regras fixas, um modelo que só conhece o normal e um modelo que aprendeu com ataques passados."""
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest
from sklearn.metrics import average_precision_score

from .cenario import I, SINAIS, TREINO, VALIDA

DESVIO = ["maquinas", "consultas", "mb_saida", "comandos_admin", "pix_mil", "destinos_novos", "arquivos", "pedidos_api", "falhas"]
COLUNAS = SINAIS + ["desvio_" + s for s in DESVIO] + ["fora_do_horario", "fim_de_semana", "tipo"]


def atributos(d):
    """Sinais da hora, mais quanto cada um foge do costume daquela identidade nos dias de treino."""
    X, tr = d["X"], d["dia"] < TREINO
    L = np.log1p(X[:, [I[s] for s in DESVIO]])
    n = d["ent"].max() + 1
    soma, qt = np.zeros((n, L.shape[1])), np.bincount(d["ent"][tr], minlength=n)[:, None]
    np.add.at(soma, d["ent"][tr], L[tr])
    media = soma / np.maximum(qt, 1)
    fora = ((d["hora"] < 7) | (d["hora"] > 20)).astype(float)
    return np.column_stack([X, L - media[d["ent"]], fora, (d["dia"] % 7 >= 5).astype(float), d["tipo"]]), media


# (nome, técnica, condição). As mesmas regras estão em regras/ no formato Sigma.
REGRAS = [
    ("Muitas senhas erradas", "T1110.004", lambda x: x[:, I["falhas"]] >= 60),
    ("MFA negado várias vezes", "T1621", lambda x: x[:, I["mfa_negado"]] >= 4),
    ("Chave do Pix fora do cofre", "T1552.004", lambda x: x[:, I["chave_fora"]] >= 1),
    ("País novo com aparelho novo", "T1078", lambda x: (x[:, I["pais_novo"]] >= 1) & (x[:, I["aparelho_novo"]] >= 1)),
    ("Muitos arquivos alterados", "T1486", lambda x: x[:, I["arquivos"]] >= 1000),
    ("Números de conta em sequência", "T1190", lambda x: x[:, I["ids_em_sequencia"]] >= .3),
    ("Pix alto para destinos novos", "T1657", lambda x: (x[:, I["pix_mil"]] >= 4000) & (x[:, I["destinos_novos"]] >= 15)),
    ("Avalanche de pedidos", "T1498", lambda x: x[:, I["pedidos_api"]] >= 12000),
    ("Ordem suspeita ao assistente", "T1699", lambda x: x[:, I["texto_suspeito"]] >= 2),
    ("Saída grande de dados", "T1567", lambda x: x[:, I["mb_saida"]] >= 250),
]


def regras(X):
    return np.column_stack([c(X) for _, _, c in REGRAS])


def arvores(seed=0, **k):
    return HistGradientBoostingClassifier(max_iter=90, learning_rate=.08, max_leaf_nodes=12, min_samples_leaf=12, l2_regularization=1, class_weight="balanced",
                                          early_stopping=False, random_state=seed, **k)


def treina(F, y, dia, fora=None):
    """fora = linhas que o treino não pode ver (um tipo de ataque escondido)."""
    tr = dia < TREINO
    if fora is not None:
        tr &= ~fora
    gb = arvores().fit(F[tr], y[tr])
    return gb


def isolamento(F, y, dia, seed=0):
    """Aprende só o comportamento comum. Não recebe nenhum rótulo de ataque."""
    r = np.random.default_rng(seed)
    k = np.where(dia < TREINO)[0]
    k = r.choice(k, min(60000, len(k)), replace=False)
    m = IsolationForest(n_estimators=200, max_samples=512, random_state=seed, n_jobs=-1).fit(F[k])
    return m


def corte_por_dia(s, dia, por_dia, a=TREINO, b=VALIDA):
    """Escolhe a nota que geraria, na validação, a quantidade de avisos por dia que a equipe consegue ler."""
    v = np.sort(s[(dia >= a) & (dia < b)])[::-1]
    return float(v[min(len(v) - 1, int(por_dia * (b - a)))])


def mede(aviso, d, ini=VALIDA):
    """O que importa para o banco: ataques pegos, em que etapa e quantos avisos à toa por dia."""
    te = d["dia"] >= ini
    y = d["camp"] >= 0
    dias = d["dia"].max() + 1 - ini
    pegos, antes, etapas = 0, 0, []
    alvo = [i for i, a in enumerate(d["ataques"]) if a["parte"] == "teste"]
    for c in alvo:
        k = np.where((d["camp"] == c) & aviso & te)[0]
        if len(k):
            pegos += 1
            e = int(d["etapa"][k].min()); u = len(d["ataques"][c]["etapas"]) - 1
            etapas.append(e); antes += e < u
    return dict(avisos_dia=round(float((aviso & te).sum() / dias), 1), falsos_dia=round(float((aviso & te & ~y).sum() / dias), 1),
                recall=round(float((aviso & te & y).sum() / (te & y).sum()), 4), precisao=round(float((aviso & te & y).sum() / max(1, (aviso & te).sum())), 4),
                ataques=len(alvo), pegos=pegos, antes_do_fim=antes)


def ap(s, d, ini=VALIDA):
    te = d["dia"] >= ini
    return round(float(average_precision_score(d["camp"][te] >= 0, s[te])), 4)
