"""Cria o banco simulado, procura ataques e mostra o que o agente fez. Leva cerca de um minuto."""
import sys

import numpy as np

from bancosec import agentes, avalia, risco
from bancosec.cenario import VALIDA

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print("Criando 90 dias de um banco simulado e treinando os modelos…")
    p = avalia.prepara(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
    d = p["d"]
    v = np.array(p["verdade"])
    print(f"\n{len(d['X']):,} horas de atividade, {len(d['ataques'])} ataques em 90 dias.".replace(",", "."))
    print(f"Teste: 30 dias que os modelos nunca viram. {len(p['inc'])} incidentes, {(v >= 0).sum()} com ataque de verdade.\n")
    m = avalia.mede_agente(p)
    print(f"O agente confirmou {m['confirmados_certos']} dos {m['com_ataque']} incidentes com ataque, com o tipo certo em {m['tipo_certo']}.")
    print(f"Também mandou {m['confirmados_a_toa']} alarmes falsos para uma pessoa: {m['confirmados_a_toa'] / (90 - VALIDA):.1f} por dia.\n")
    i = next(i for i, x in enumerate(v) if x >= 0 and d["ataques"][x]["tipo"] == "fornecedor_pix")
    r = agentes.investiga(p["evidencias"][i])
    print("Um incidente, passo a passo:")
    for nome, txt in r["rastro"]:
        print(f"  {nome:<13} {txt}")
    print("\nAções:")
    for a, s in r["acoes"]:
        print(f"  {s:<32} {agentes.ACOES[a][0]}")
    print("\nResumo:\n ", r["relatorio"])
    total = sum(risco.media_anual(k) for k in risco.DADOS["cenarios"])
    print(f"\nPerda média por ano, sem controles: R$ {total:.1f} milhões (premissas de exemplo).")
