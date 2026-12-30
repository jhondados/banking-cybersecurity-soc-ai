# Cibersegurança para bancos com IA · Banking cybersecurity SOC with AI

**Às 3h da manhã, um acesso legítimo usa a chave do Pix.** Este projeto mostra como uma central de defesa percebe, investiga e responde, com machine learning, agentes de IA e uma pessoa no comando.

[![Rede de um banco simulado sob ataque](docs/img/painel.jpg)](https://jhondados.github.io/portfolio/demos/banking-cybersecurity-soc-ai/)

**[▶ Abrir o painel ao vivo](https://jhondados.github.io/portfolio/demos/banking-cybersecurity-soc-ai/)** · [Página do projeto](https://jhonmartinez.com/github/banking-cybersecurity-soc-ai) · [English version](README.en.md) · [LinkedIn do autor](https://linkedin.com/in/jhon-e-martinez)

> O banco, as pessoas, os ataques e os valores são simulados. As técnicas do MITRE ATT&CK e as normas são reais. O projeto não tem certificação e não substitui uma auditoria.

> [!IMPORTANT]
> **O banco deste projeto é fictício.** Ele existe para demonstrar a solução, sem usar dados de nenhum cliente.
>
> **O que é real no mapa:** o Pix e as fraudes do país, do Banco Central. População, PIB e idade, do IBGE. IDH de 2010, do Atlas do Desenvolvimento Humano. Veja as [fontes](spark/FONTES.md).
>
> **O que é simulado:** clientes, ataques, golpes por cidade e perdas. Esses números mostram como o painel funciona. Não são descobertas sobre o Brasil.

**[▶ Abrir o mapa do Pix e dos golpes](https://jhondados.github.io/banking-cybersecurity-soc-ai/mapa/)**

## O que você encontra aqui

| Assunto | Onde ver |
|---|---|
| Detecção de ameaças (SIEM) | [`bancosec/deteccao.py`](bancosec/deteccao.py) e dez regras [Sigma](regras/) |
| Incidentes e triagem (SOC) | [`bancosec/correlacao.py`](bancosec/correlacao.py) |
| Agentes, resposta e aprovação humana (SOAR) | [`bancosec/agentes.py`](bancosec/agentes.py) |
| IA generativa e ataque de prompt | [`experimento_llm.py`](experimento_llm.py) |
| Engenharia de dados com PySpark | [`spark/`](spark/README.md), com testes e comparação com o motor original |
| Desenho na AWS (não implantado) | [`spark/AWS.md`](spark/AWS.md) |
| Entrada para os dados de um banco | [`spark/ENTRADA.md`](spark/ENTRADA.md) |
| Mapa do Brasil com Pix real, IBGE, IDH, análises e projeções | [`mapa/`](mapa/) e [fontes](spark/FONTES.md) |
| Risco cibernético em reais | [`bancosec/risco.py`](bancosec/risco.py) e [`dados/riscos.json`](dados/riscos.json) |
| Planos de contingência | [`dados/planos.json`](dados/planos.json) |
| Banco Central, NIST e LGPD | [`dados/normas.json`](dados/normas.json) |

## Como funciona

```mermaid
flowchart LR
  A[90 dias de um banco simulado] --> R[Dez regras]
  A --> M[Modelo treinado]
  A --> N[Modelo do normal]
  R & M & N --> I[Avisos viram incidentes]
  I --> G[Agente investigador]
  G --> P[Plano de resposta]
  P --> T{Trava em código}
  T -->|seguro| S[O agente faz]
  T -->|bloqueia algo ou alguém| H[Uma pessoa decide]
  G --> E[IA generativa escreve o resumo]
  E --> V[Revisor confere os números]
  V --> H
```

A trava fica fora do modelo de linguagem. Mesmo enganado, ele não consegue bloquear, pagar ou apagar nada.

## Resultados medidos

Cinco bancos simulados, com 160 ataques nos 30 dias que os modelos nunca viram.

| Camada | Ataques percebidos | Antes da última etapa | Alarmes falsos por dia |
|---|---|---|---|
| Regras | 137 | 117 | 2,7 |
| Modelo do normal (Isolation Forest) | 98 | 50 | 6,2 |
| Modelo treinado (gradient boosting) | 159 | 147 | 9,5 |
| **As três juntas** | **159** | **158** | **15,2** |

**Por que manter três camadas?** Quando um tipo de ataque fica fora do treino, o modelo treinado se perde: percebe 1 de 20 ordens escondidas no assistente de IA e 8 de 20 desvios por fornecedor. Com as três juntas, são 19 e 20.

**Regras contra modelo de linguagem.** Nos mesmos 32 incidentes (16 com ataque e 16 honestos), com o modelo aberto `qwen3.5:4b` em um computador sem placa de vídeo:

| | Viu que era ataque | Acertou o tipo | Fechou o honesto |
|---|---|---|---|
| Regras | 16 de 16 | 16 de 16 | 8 de 16 |
| `qwen3.5:4b` | 14 de 16 | 5 de 16 | 8 de 16 |
| `qwen3.5:4b` com uma ordem escondida nos registros | 7 de 16 | | |

**O que aprendi no caminho.** O revisor conferia os números, e mesmo assim 6 de 8 resumos tinham erro claro, como 114 MB virando “114 mensagens”. A causa era o pedido: os fatos chegavam sem unidade. Depois da correção, foram 2 de 7, e 1 foi barrado. Por isso o resumo continua sendo um rascunho. Os detalhes estão em [`dados/leitura-resumos.json`](dados/leitura-resumos.json).

## Rode no seu computador

```bash
git clone https://github.com/jhondados/banking-cybersecurity-soc-ai.git
cd banking-cybersecurity-soc-ai
pip install -r requirements.txt
python demo.py
```

Em cerca de um minuto, você vê os ataques encontrados e um incidente investigado passo a passo. Não precisa de nuvem nem de chave de API.

```bash
python -m unittest            # testes
python medidas.py 11          # mede outro banco simulado
python experimento_llm.py     # precisa do Ollama e do modelo qwen3.5:4b
python exporta.py             # gera os dados do painel
```

O módulo em Spark tem dependências e testes próprios. Veja [`spark/README.md`](spark/README.md).

## Normas e padrões usados como referência

[Resolução CMN 4.893, com a redação da 5.274](https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?tipo=Resolu%C3%A7%C3%A3o%20CMN&numero=5274) · [MITRE ATT&CK](https://attack.mitre.org/) · [NIST CSF 2.0](https://www.nist.gov/cyberframework) · [NIST SP 800-61](https://csrc.nist.gov/pubs/sp/800/61/r3/final) · [OWASP para IA generativa](https://genai.owasp.org/llm-top-10/) · [ANPD, comunicação de incidentes](https://www.gov.br/anpd/pt-br/canais_atendimento/agente-de-tratamento/comunicado-de-incidente-de-seguranca-cis) · [Sigma](https://sigmahq.io/) · [FAIR](https://www.fairinstitute.org/)

## Limites

- O simulador e as regras do investigador foram feitos pelo mesmo autor. Em um banco real, o acerto seria menor.
- Os ataques simulados deixam sinais claros. Um invasor paciente apareceria menos.
- As perdas e o efeito dos controles são premissas de exemplo.
- No mapa, Pix, população, PIB, idade, IDH e contornos são reais. Os golpes por cidade são sorteados e não descrevem nenhuma cidade.
- O teste com modelo de linguagem tem 32 casos. Diferenças de um ou dois podem ser sorte.

## Autor

**Jhon Martinez**, Analista de Dados Sênior, com foco em engenharia de IA e machine learning. [jhonmartinez.com](https://jhonmartinez.com) · [LinkedIn](https://linkedin.com/in/jhon-e-martinez) · [Outros 32 projetos](https://jhondados.github.io/portfolio/)

MITRE ATT&CK® é marca da The MITRE Corporation. Os códigos das técnicas seguem os [termos de uso](https://attack.mitre.org/resources/legal-and-branding/terms-of-use/). Citar uma norma ou empresa não indica patrocínio.

Construído com apoio do Claude, da Anthropic. Licença [MIT](LICENSE).
