"""Escreve as dez regras no formato aberto Sigma, com os mesmos limites de bancosec/deteccao.py."""
import uuid
from pathlib import Path

# arquivo, título, técnica, tática, condição, nível, enganos comuns
R = [
    ("muitas-senhas-erradas", "Muitas senhas erradas", "T1110.004", "credential-access", {"falhas|gte": 60}, "medium", ["Integração com senha vencida"]),
    ("mfa-negado", "MFA negado várias vezes", "T1621", "credential-access", {"mfa_negado|gte": 4}, "high", ["Pessoa com celular novo"]),
    ("chave-pix-fora-do-cofre", "Chave do Pix usada fora do cofre", "T1552.004", "credential-access", {"chave_fora|gte": 1}, "critical", ["Nenhum conhecido. Trate como incidente."]),
    ("pais-e-aparelho-novos", "País novo com aparelho novo", "T1078", "initial-access", {"pais_novo|gte": 1, "aparelho_novo|gte": 1}, "medium", ["Viagem com celular novo"]),
    ("muitos-arquivos-alterados", "Muitos arquivos alterados", "T1486", "impact", {"arquivos|gte": 1000}, "critical", ["Cópia de segurança", "Migração programada"]),
    ("contas-em-sequencia", "Números de conta em sequência", "T1190", "initial-access", {"ids_em_sequencia|gte": 0.3}, "high", ["Teste interno da API"]),
    ("pix-alto-destinos-novos", "Pix alto para destinos novos", "T1657", "impact", {"pix_mil|gte": 4000, "destinos_novos|gte": 15}, "critical", ["Folha de pagamento de empresa nova"]),
    ("avalanche-de-pedidos", "Avalanche de pedidos", "T1498", "impact", {"pedidos_api|gte": 12000}, "high", ["Campanha de vendas", "Dia de pagamento"]),
    ("ordem-suspeita-ao-assistente", "Ordem suspeita ao assistente de IA", "T1699", "execution", {"texto_suspeito|gte": 2}, "high", ["Cliente curioso testando o assistente"]),
    ("saida-grande-de-dados", "Saída grande de dados", "T1567", "exfiltration", {"mb_saida|gte": 250}, "high", ["Fechamento do mês", "Envio a auditoria"]),
]


def texto(titulo, tec, tat, cond, nivel, enganos):
    campos = "\n".join(f"        {k}: {v}" for k, v in cond.items())
    return f"""title: {titulo}
id: {uuid.uuid5(uuid.NAMESPACE_URL, "banking-cybersecurity-soc-ai/" + tec)}
status: experimental
description: Regra do projeto banking-cybersecurity-soc-ai. Os campos são somas por identidade e por hora. Ajuste os nomes e os limites ao seu banco.
references:
    - https://attack.mitre.org/techniques/{tec.replace(".", "/")}/
author: Jhon Martinez
date: 2026-12-30
tags:
    - attack.{tat}
    - attack.{tec.lower()}
logsource:
    product: banco-simulado
    service: resumo-por-hora
detection:
    selecao:
{campos}
    condition: selecao
falsepositives:
""" + "\n".join(f"    - {e}" for e in enganos) + f"\nlevel: {nivel}\n"


if __name__ == "__main__":
    pasta = Path(__file__).parent / "regras"
    for arq, *x in R:
        (pasta / f"{arq}.yml").write_text(texto(*x), encoding="utf-8", newline="\n")
    print(len(R), "regras")
