"""Cria 90 dias de atividade de um banco inventado, com hábitos normais, exceções honestas e ataques em etapas.

Cada linha é uma identidade em uma hora: um funcionário, um administrador, um sistema, um fornecedor ou uma origem de acesso ao app.
Nada aqui vem de um banco de verdade.
"""
import numpy as np

DIAS, TREINO, VALIDA = 90, 50, 60  # dias 0 a 49 treinam, 50 a 59 escolhem o corte, 60 a 89 medem
TIPOS = ["funcionario", "admin", "sistema", "fornecedor", "app"]
SINAIS = ["falhas", "mfa_negado", "pais_novo", "aparelho_novo", "maquinas", "consultas", "mb_saida", "comandos_admin", "pix_mil",
          "destinos_novos", "chave_fora", "programa_raro", "arquivos", "pedidos_api", "ids_em_sequencia", "texto_suspeito"]
I = {s: i for i, s in enumerate(SINAIS)}
# média por hora de cada sinal, para cada tipo de identidade
MEDIA = {
    "funcionario": dict(falhas=.12, mfa_negado=.01, maquinas=1.4, consultas=22, mb_saida=6, comandos_admin=.02, arquivos=9, programa_raro=.012),
    "admin": dict(falhas=.15, mfa_negado=.015, maquinas=5, consultas=15, mb_saida=12, comandos_admin=5, arquivos=22, programa_raro=.05),
    "sistema": dict(falhas=.02, maquinas=2.2, consultas=260, mb_saida=45, comandos_admin=.15, pix_mil=900, destinos_novos=1.2, arquivos=35, pedidos_api=420),
    "fornecedor": dict(falhas=.2, mfa_negado=.012, maquinas=2, consultas=30, mb_saida=10, comandos_admin=.6, arquivos=6, programa_raro=.02),
    "app": dict(falhas=6, maquinas=1, consultas=90, mb_saida=9, pix_mil=60, destinos_novos=3, pedidos_api=800, ids_em_sequencia=.02),
}
QTD = {"funcionario": 220, "admin": 10, "sistema": 24, "fornecedor": 18, "app": 45}
# cada ataque: etapas (técnica do MITRE ATT&CK v20, tática, quem aparece no registro, sinais que sobem)
ATAQUES = {
    "fornecedor_pix": ("Fornecedor invadido desvia Pix", [
        ("T1199", "Initial Access", "fornecedor", dict(aparelho_novo=1, falhas=2, pais_novo=.5)),
        ("T1046", "Discovery", "fornecedor", dict(maquinas=14)),
        ("T1552.004", "Credential Access", "fornecedor", dict(chave_fora=2, comandos_admin=4)),
        ("T1098", "Persistence", "fornecedor", dict(comandos_admin=7, chave_fora=1)),
        ("T1657", "Impact", "sistema", dict(pix_mil=5200, destinos_novos=30, chave_fora=2))]),
    "ransomware": ("Sequestro de dados", [
        ("T1566", "Initial Access", "funcionario", dict(programa_raro=1, aparelho_novo=.3)),
        ("T1059", "Execution", "funcionario", dict(programa_raro=2, comandos_admin=2)),
        ("T1003", "Credential Access", "funcionario", dict(comandos_admin=5, programa_raro=1)),
        ("T1021", "Lateral Movement", "admin", dict(maquinas=22, comandos_admin=6)),
        ("T1685", "Defense Impairment", "admin", dict(comandos_admin=12, programa_raro=1)),
        ("T1486", "Impact", "admin", dict(arquivos=4200, maquinas=18))]),
    "vazamento_api": ("Vazamento pela API", [
        ("T1190", "Initial Access", "app", dict(ids_em_sequencia=.45, pedidos_api=500)),
        ("T1213", "Collection", "app", dict(ids_em_sequencia=.7, consultas=1300, pedidos_api=1400)),
        ("T1567", "Exfiltration", "app", dict(mb_saida=260, consultas=900, ids_em_sequencia=.6))]),
    "interno": ("Funcionário vende dados", [
        ("T1078", "Initial Access", "funcionario", dict(consultas=25)),
        ("T1213", "Collection", "funcionario", dict(consultas=95)),
        ("T1567", "Exfiltration", "funcionario", dict(mb_saida=70, consultas=40))]),
    "senhas_vazadas": ("Senhas vazadas testadas no app", [
        ("T1110.004", "Credential Access", "app", dict(falhas=190, pedidos_api=900)),
        ("T1078", "Initial Access", "app", dict(falhas=60, aparelho_novo=1, consultas=120)),
        ("T1657", "Impact", "app", dict(pix_mil=420, destinos_novos=26, aparelho_novo=1))]),
    "cansaco_mfa": ("Pedidos de MFA até a pessoa aceitar", [
        ("T1621", "Credential Access", "funcionario", dict(mfa_negado=9, falhas=2)),
        ("T1098", "Persistence", "funcionario", dict(aparelho_novo=1, comandos_admin=2)),
        ("T1530", "Collection", "funcionario", dict(consultas=160, maquinas=4)),
        ("T1567", "Exfiltration", "funcionario", dict(mb_saida=190))]),
    "injecao_ia": ("Ordem escondida no assistente de IA", [
        ("T1699", "Execution", "app", dict(texto_suspeito=3)),
        ("T1213", "Collection", "sistema", dict(consultas=900, texto_suspeito=1)),
        ("T1567", "Exfiltration", "sistema", dict(mb_saida=160, texto_suspeito=1))]),
    "ddos": ("Avalanche de acessos", [
        ("T1498", "Impact", "app", dict(pedidos_api=26000, falhas=20)),
        ("T1498", "Impact", "app", dict(pedidos_api=34000, falhas=30))]),
}
EXCECOES = ["", "viagem", "troca de aparelho", "fechamento do mês", "manutenção programada", "campanha de vendas", "dia de pagamento"]
NOMES_ATAQUE = {k: v[0] for k, v in ATAQUES.items()}


def cria(seed=7, por_tipo=(6, 1, 4)):
    """Devolve um dicionário de colunas. por_tipo = ataques de cada tipo no treino, na validação e no teste."""
    r = np.random.default_rng(seed)
    ent, tipo, dia, hora, X = [], [], [], [], []
    ids, eid = {t: [] for t in TIPOS}, 0
    fator = {}
    for t in TIPOS:
        for _ in range(QTD[t]):
            ids[t].append(eid)
            f = r.lognormal(0, .45, len(SINAIS))
            fator[eid] = f
            if t in ("sistema", "app"):
                d, h = np.meshgrid(np.arange(DIAS), np.arange(24), indexing="ij")
                d, h = d.ravel(), h.ravel()
                forma = .25 + np.exp(-(((h - 14.5) / 5.5) ** 2))
            else:
                fim = np.arange(DIAS) % 7 >= 5
                d, h = np.where(r.random((DIAS, 24)) < np.where(fim[:, None], .015, 1) * np.where((np.arange(24) >= 8) & (np.arange(24) < 18), .55, .02 if t != "admin" else .06))
                forma = np.ones(len(d))
            m = np.array([MEDIA[t].get(s, 0) for s in SINAIS]) * f
            lam = np.outer(forma, m) * r.gamma(6, 1 / 6, (len(d), len(SINAIS)))
            x = r.poisson(lam).astype(float)
            x[:, I["ids_em_sequencia"]] = np.clip(r.normal(MEDIA[t].get("ids_em_sequencia", 0), .015, len(d)), 0, 1)
            ent.append(np.full(len(d), eid)); tipo.append(np.full(len(d), TIPOS.index(t))); dia.append(d); hora.append(h); X.append(x)
            eid += 1
    ent, tipo, dia, hora, X = (np.concatenate(v) for v in (ent, tipo, dia, hora, X))
    n = len(ent)
    # exceções honestas: parecem ataque e não são
    humano = tipo != 2
    exc = np.zeros(n, int)
    pessoa = np.isin(tipo, (0, 1, 3))

    def marca(quem, prob, cod, muda):
        k = np.where(quem & (r.random(n) < prob) & (exc == 0))[0]
        exc[k] = cod
        for s, (a, b) in muda.items():
            X[k, I[s]] += r.uniform(a, b, len(k))
    marca(pessoa, .0016, 1, dict(pais_novo=(1, 1), aparelho_novo=(0, 1)))                       # viagem
    marca(humano & (tipo != 4), .0022, 2, dict(aparelho_novo=(1, 1), falhas=(0, 5), mfa_negado=(0, 3)))  # aparelho novo
    marca((tipo == 0) & (dia % 30 >= 27), .02, 3, dict(consultas=(60, 260), mb_saida=(20, 160)))   # fechamento do mês
    marca((tipo == 1) & ((hora < 6) | (hora > 21)), .22, 4, dict(comandos_admin=(6, 26), maquinas=(6, 26), programa_raro=(0, 2)))  # manutenção
    marca((tipo == 4) & (hora > 8), .0035, 5, dict(pedidos_api=(3000, 16000), falhas=(10, 80)))      # campanha de vendas
    marca((tipo == 2) & (dia % 30 == 4), .05, 6, dict(pix_mil=(1500, 6500), destinos_novos=(5, 40)))   # dia de pagamento
    for s in ("pais_novo", "aparelho_novo"):
        X[:, I[s]] = np.round(np.clip(X[:, I[s]], 0, 1))
    # ataques
    camp, etapa, lista = np.full(n, -1), np.full(n, -1), []
    # veio_de = identidade que abriu a conexão, quando o registro mostra (elo entre etapas do ataque)
    veio = np.full(n, -1)
    k = np.where((tipo == 2) & (r.random(n) < .03))[0]
    veio[k] = r.choice(ids['admin'] + ids['funcionario'], len(k))
    ordem = np.lexsort((hora, dia, ent))
    ent, tipo, dia, hora, X, exc = ent[ordem], tipo[ordem], dia[ordem], hora[ordem], X[ordem], exc[ordem]
    novas = []
    # três em cada quatro exceções honestas foram avisadas antes e estão na agenda de mudanças
    agenda = (exc > 0) & (r.random(n) < .75)
    faixas = [(1, TREINO - 5), (TREINO, VALIDA - 3), (VALIDA, DIAS - 5)]
    for nome, (_, etapas) in ATAQUES.items():
        for f, q in enumerate(por_tipo):
            for _ in range(q):
                t0 = r.integers(faixas[f][0] * 24, faixas[f][1] * 24) + 0.0
                forca = float(np.clip(r.lognormal(-.25, .5), .25, 1.7))
                quem, c, passos, antes = {}, len(lista), [], -1
                for j, (tec, tat, tp, efeito) in enumerate(etapas):
                    if tp not in quem:
                        quem[tp] = int(r.choice(ids[tp]))
                    e = quem[tp]
                    if j:
                        t0 += r.uniform(1, 14) if nome != "ddos" else 1
                    for rep in range(int(r.integers(1, 4))):
                        t = int(t0) + rep
                        if t >= DIAS * 24:
                            break
                        base = r.poisson(np.array([MEDIA[tp].get(s, 0) for s in SINAIS]) * fator[e] * .5).astype(float)
                        base[I["ids_em_sequencia"]] = .02 if tp == "app" else 0
                        for s, v in efeito.items():
                            if s in ("pais_novo", "aparelho_novo"):
                                base[I[s]] = max(base[I[s]], float(r.random() < v * min(1, .5 + forca / 2)))
                            elif s == "ids_em_sequencia":
                                base[I[s]] = min(1, v * min(1.3, .4 + forca * .6) * r.uniform(.7, 1.2))
                            else:
                                base[I[s]] += r.poisson(v * forca * r.uniform(.6, 1.4))
                        novas.append((e, TIPOS.index(tp), t // 24, t % 24, base, c, j, antes if antes != e and r.random() < .8 else -1))
                    antes = e
                    passos.append(dict(tecnica=tec, tatica=tat, entidade=e, hora=int(t0)))
                lista.append(dict(tipo=nome, forca=round(forca, 2), parte=["treino", "validacao", "teste"][f], etapas=passos))
    # quando o ataque cai em uma hora que já tinha registro, os sinais somam na mesma linha
    chave = {(e, d, h): i for i, (e, d, h) in enumerate(zip(ent.tolist(), dia.tolist(), hora.tolist()))}
    extra = []
    for e, tp, d, h, base, c, j, v in novas:
        i = chave.get((e, d, h))
        if i is None:
            chave[(e, d, h)] = n + len(extra)
            extra.append([e, tp, d, h, base, c, j, v])
        elif i < n:
            X[i] += base
            camp[i], etapa[i], veio[i] = c, j, v
        else:
            extra[i - n][4] = extra[i - n][4] + base
    if extra:
        ent = np.r_[ent, [v[0] for v in extra]]; tipo = np.r_[tipo, [v[1] for v in extra]]
        dia = np.r_[dia, [v[2] for v in extra]]; hora = np.r_[hora, [v[3] for v in extra]]
        X = np.vstack([X, [v[4] for v in extra]]); exc = np.r_[exc, np.zeros(len(extra), int)]; agenda = np.r_[agenda, np.zeros(len(extra), bool)]
        camp = np.r_[camp, [v[5] for v in extra]]; etapa = np.r_[etapa, [v[6] for v in extra]]; veio = np.r_[veio, [v[7] for v in extra]]
    for s in ("pais_novo", "aparelho_novo", "ids_em_sequencia"):
        X[:, I[s]] = np.clip(X[:, I[s]], 0, 1)
    k = np.lexsort((ent, hora, dia))
    return dict(ent=ent[k], tipo=tipo[k], dia=dia[k], hora=hora[k], X=X[k], exc=exc[k], agenda=agenda[k], camp=camp[k], etapa=etapa[k], veio=veio[k], ataques=lista)


def nome(e):
    """Nome curto e inventado de uma identidade."""
    for t in TIPOS:
        if e < QTD[t]:
            return dict(funcionario="func", admin="adm", sistema="sis", fornecedor="forn", app="app")[t] + f"-{e + 1:03d}"
        e -= QTD[t]
